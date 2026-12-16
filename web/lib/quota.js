import crypto from "node:crypto";

/**
 * Daily quota helper using Upstash Redis REST API (zero npm dependencies).
 * Enforces:
 *   - Per-IP daily limit (default: 5 / Beijing day)
 *   - Global daily hard circuit-breaker (default: 500 / Beijing day)
 * Falls back cleanly to in-memory Map when UPSTASH env vars are unset (local dev).
 */

const memStore = new Map();

export function getBeijingDateStr(now = new Date()) {
  const utcMs = now.getTime() + now.getTimezoneOffset() * 60000;
  const bj = new Date(utcMs + 8 * 3600000);
  const y = bj.getUTCFullYear();
  const m = String(bj.getUTCMonth() + 1).padStart(2, "0");
  const d = String(bj.getUTCDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function getLimits() {
  const ipLimit = Math.max(1, parseInt(process.env.PER_IP_DAILY_LIMIT || "5", 10) || 5);
  const globalLimit = Math.max(1, parseInt(process.env.GLOBAL_DAILY_LIMIT || "500", 10) || 500);
  return { ipLimit, globalLimit };
}

export function extractClientIp(req) {
  const xff = req.headers?.["x-forwarded-for"] || req.headers?.["X-Forwarded-For"];
  if (typeof xff === "string" && xff.trim()) {
    return xff.split(",")[0].trim();
  }
  const realIp = req.headers?.["x-real-ip"] || req.headers?.["X-Real-Ip"];
  if (typeof realIp === "string" && realIp.trim()) return realIp.trim();
  return req.socket?.remoteAddress || "127.0.0.1";
}

export function hashIp(ip) {
  const salt = process.env.QUOTA_SALT || "cn-resume-ops-v2";
  return crypto.createHash("sha256").update(`${salt}:${ip}`).digest("hex").slice(0, 20);
}

function getUpstashConfig() {
  const url = (process.env.UPSTASH_REDIS_REST_URL || "").replace(/\/+$/, "");
  const token = process.env.UPSTASH_REDIS_REST_TOKEN || "";
  return url && token ? { url, token } : null;
}

async function redisPipeline(commands) {
  const cfg = getUpstashConfig();
  if (!cfg) return null;
  const resp = await fetch(`${cfg.url}/pipeline`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${cfg.token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(commands),
  });
  if (!resp.ok) {
    throw new Error(`Upstash Redis error: HTTP ${resp.status}`);
  }
  return await resp.json();
}

export async function getQuotaStatus(ip) {
  const dateStr = getBeijingDateStr();
  const { ipLimit, globalLimit } = getLimits();
  const ipKey = `cnro:ip:${dateStr}:${hashIp(ip)}`;
  const globalKey = `cnro:global:${dateStr}`;

  let ipUsed = 0;
  let globalUsed = 0;
  let backend = "memory";

  if (getUpstashConfig()) {
    backend = "upstash";
    const res = await redisPipeline([
      ["GET", ipKey],
      ["GET", globalKey],
    ]);
    ipUsed = parseInt(res?.[0]?.result || "0", 10) || 0;
    globalUsed = parseInt(res?.[1]?.result || "0", 10) || 0;
  } else {
    ipUsed = memStore.get(ipKey) || 0;
    globalUsed = memStore.get(globalKey) || 0;
  }

  return {
    date: dateStr,
    backend,
    ip_limit: ipLimit,
    ip_used: ipUsed,
    ip_remaining: Math.max(0, ipLimit - ipUsed),
    global_limit: globalLimit,
    global_used: globalUsed,
    global_remaining: Math.max(0, globalLimit - globalUsed),
    reset_at: "明日 00:00（北京时间）",
  };
}

/**
 * Atomically check and consume 1 quota unit.
 * Rolls back increment if either limit is exceeded so failed attempts don't drift counters.
 */
export async function consumeQuota(ip) {
  const dateStr = getBeijingDateStr();
  const { ipLimit, globalLimit } = getLimits();
  const ipKey = `cnro:ip:${dateStr}:${hashIp(ip)}`;
  const globalKey = `cnro:global:${dateStr}`;
  const ttlSec = 172800; // 48 hours

  let ipAfter = 0;
  let globalAfter = 0;
  let backend = "memory";

  if (getUpstashConfig()) {
    backend = "upstash";
    const incRes = await redisPipeline([
      ["INCR", ipKey],
      ["EXPIRE", ipKey, ttlSec],
      ["INCR", globalKey],
      ["EXPIRE", globalKey, ttlSec],
    ]);
    ipAfter = parseInt(incRes?.[0]?.result || "0", 10);
    globalAfter = parseInt(incRes?.[2]?.result || "0", 10);

    if (globalAfter > globalLimit || ipAfter > ipLimit) {
      await redisPipeline([
        ["DECR", ipKey],
        ["DECR", globalKey],
      ]);
      const code = globalAfter > globalLimit ? "GLOBAL_LIMIT" : "IP_LIMIT";
      return {
        allowed: false,
        code,
        quota: {
          date: dateStr,
          backend,
          ip_limit: ipLimit,
          ip_used: Math.min(ipLimit, ipAfter - 1),
          ip_remaining: Math.max(0, ipLimit - (ipAfter - 1)),
          global_limit: globalLimit,
          global_used: Math.min(globalLimit, globalAfter - 1),
          global_remaining: Math.max(0, globalLimit - (globalAfter - 1)),
          reset_at: "明日 00:00（北京时间）",
        },
      };
    }
  } else {
    const curIp = memStore.get(ipKey) || 0;
    const curGlobal = memStore.get(globalKey) || 0;
    if (curGlobal >= globalLimit) {
      return {
        allowed: false,
        code: "GLOBAL_LIMIT",
        quota: {
          date: dateStr,
          backend,
          ip_limit: ipLimit,
          ip_used: curIp,
          ip_remaining: Math.max(0, ipLimit - curIp),
          global_limit: globalLimit,
          global_used: curGlobal,
          global_remaining: 0,
          reset_at: "明日 00:00（北京时间）",
        },
      };
    }
    if (curIp >= ipLimit) {
      return {
        allowed: false,
        code: "IP_LIMIT",
        quota: {
          date: dateStr,
          backend,
          ip_limit: ipLimit,
          ip_used: curIp,
          ip_remaining: 0,
          global_limit: globalLimit,
          global_used: curGlobal,
          global_remaining: Math.max(0, globalLimit - curGlobal),
          reset_at: "明日 00:00（北京时间）",
        },
      };
    }
    ipAfter = curIp + 1;
    globalAfter = curGlobal + 1;
    memStore.set(ipKey, ipAfter);
    memStore.set(globalKey, globalAfter);
  }

  return {
    allowed: true,
    code: "OK",
    quota: {
      date: dateStr,
      backend,
      ip_limit: ipLimit,
      ip_used: ipAfter,
      ip_remaining: Math.max(0, ipLimit - ipAfter),
      global_limit: globalLimit,
      global_used: globalAfter,
      global_remaining: Math.max(0, globalLimit - globalAfter),
      reset_at: "明日 00:00（北京时间）",
    },
  };
}

export async function refundQuota(ip) {
  const dateStr = getBeijingDateStr();
  const ipKey = `cnro:ip:${dateStr}:${hashIp(ip)}`;
  const globalKey = `cnro:global:${dateStr}`;
  if (getUpstashConfig()) {
    try {
      await redisPipeline([
        ["DECR", ipKey],
        ["DECR", globalKey],
      ]);
    } catch {}
  } else {
    memStore.set(ipKey, Math.max(0, (memStore.get(ipKey) || 1) - 1));
    memStore.set(globalKey, Math.max(0, (memStore.get(globalKey) || 1) - 1));
  }
}

export function _resetMemoryStoreForTests() {
  memStore.clear();
}
