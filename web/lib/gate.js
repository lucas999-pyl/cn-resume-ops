/**
 * Server-side 7-Point Anti-Hallucination & JD Quote Gate
 * Exact JS mirror of scripts/verify_resume.py (including same-dimension derived-ratio allowance).
 */

const CN_INFLATION = [
  ["精通", null, null],
  ["主导", null, /(?:主导|牵头|独立负责|全面负责|全权负责|项目负责人|技术负责人|核心负责人)/],
  ["全栈", "安全栈", null],
  ["架构师", null, null],
  ["技术专家", null, null],
  ["从0到1搭建", null, /(?:从0到1|从零到一)/],
  ["百万级", null, null],
  ["千万级", null, null],
  ["亿级", null, null],
];

const DEGREE_GROUPS = [
  ["博士", "phd", "ph.d", "doctorate", "dphil", "m.d"],
  ["硕士", "研究生", "mba", "mpa", "master", "m.s", "m.sc", "msc", "m.eng", "meng", "m.a"],
  ["本科", "学士", "bachelor", "b.s", "b.sc", "bsc", "b.eng", "beng", "b.a"],
  ["大专", "专科", "高职", "associate"],
];
const SHORT_DEG_RE = {
  0: /(^|[^a-z])(ph\.?d|m\.?d)([^a-z]|$)/i,
  1: /(^|[^a-z])(m\.?s\.?c?|m\.?a|m\.?eng|mba|mpa)([^a-z]|$)/i,
  2: /(^|[^a-z])(b\.?s\.?c?|b\.?a|b\.?eng)([^a-z]|$)/i,
};

function hasCjk(s) {
  return /[\u4e00-\u9fff]/.test(String(s || ""));
}

function degreeMatchesRaw(deg, rawN, rawLower = "") {
  const dn = normText(deg);
  if (!dn || rawN.includes(dn)) return true;
  const degLow = String(deg || "").normalize("NFKC").toLowerCase();
  for (let idx = 0; idx < DEGREE_GROUPS.length; idx++) {
    const aliases = DEGREE_GROUPS[idx];
    const re = SHORT_DEG_RE[idx];
    const degHit = aliases.some((a) => dn.includes(a)) || (re && re.test(degLow));
    if (degHit) {
      return aliases.some((a) => rawN.includes(a)) || (re && re.test(rawLower));
    }
  }
  return false;
}

function companyMatchesRaw(comp, rawN) {
  const cn = normText(comp);
  if (!cn || rawN.includes(cn)) return true;
  const core = comp
    .replace(/[（(][^）)]+[）)]|科技有限公司|信息技术有限公司|股份有限公司|网络科技有限公司|有限公司|集团/g, "")
    .trim();
  const coreN = normText(core);
  return coreN.length >= 3 && rawN.includes(coreN);
}

const EN_INFLATION = [
  ["P50", /(^|[^a-z0-9])p50([^a-z0-9]|$)/i],
  ["P95", /(^|[^a-z0-9])p95([^a-z0-9]|$)/i],
  ["P99", /(^|[^a-z0-9])p99([^a-z0-9]|$)/i],
];

const UNIT_MAP = { 秒: "s", 毫秒: "ms", 小时: "h", 分钟: "min", 万: "w", 千: "k" };
const UNIT_DIM = {
  亿: ["scale", 1e8],
  万: ["scale", 1e4],
  w: ["scale", 1e4],
  千: ["scale", 1e3],
  k: ["scale", 1e3],
  百: ["scale", 1e2],
  小时: ["time", 3600],
  h: ["time", 3600],
  分钟: ["time", 60],
  min: ["time", 60],
  秒: ["time", 1],
  s: ["time", 1],
  毫秒: ["time", 1e-3],
  ms: ["time", 1e-3],
  天: ["day", 1],
  个: ["item", 1],
  次: ["times", 1],
  条: ["entry", 1],
  题: ["entry", 1],
  份: ["copy", 1],
  套: ["set", 1],
  家: ["org", 1],
  人: ["person", 1],
  "%": ["pct", 1],
};

function safeStr(v) {
  if (v == null) return "";
  if (Array.isArray(v)) return v.map((x) => String(x ?? "").trim()).filter(Boolean).join(" ");
  return String(v).trim();
}

function normText(s) {
  return String(s || "").normalize("NFKC").toLowerCase().replace(/\s+/g, "");
}

function normJd(s) {
  return String(s || "")
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[\s，,。\.；;：:！!？?（）()【】\[\]「」"'、·\-—/]+/g, "");
}

function extractYears(s) {
  const c = String(s || "").normalize("NFKC").replace(/1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}/g, "");
  const matches = c.match(/(?:^|[^\d])((?:19|20)\d{2})(?=[^\d]|$)/g) || [];
  return new Set(matches.map((x) => x.replace(/\D/g, "")));
}

function normUnitTok(tok) {
  const t = tok.normalize("NFKC").replace(/\s+/g, "").toLowerCase();
  for (const [zh, en] of Object.entries(UNIT_MAP)) {
    if (t.endsWith(zh)) return t.slice(0, -zh.length) + en;
  }
  return t.endsWith("题") ? t.slice(0, -1) + "条" : t;
}

function extractQuantTokens(s) {
  const c = String(s || "")
    .normalize("NFKC")
    .replace(/(\d),(\d{3})\b/g, "$1$2")
    .replace(/\[待补充[:：][^\]]+\]/g, "")
    .replace(/1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}/g, "")
    .replace(/(?:19|20)\d{2}(?:[.\-/年]\d{1,2})?/g, "");
  const out = new Set();
  const suf = c.match(/(?<![A-Za-z0-9])\d+(?:\.\d+)?\s*(?:%|倍|万|亿|千|百|小时|分钟|毫秒|秒|ms|min|s|h|天|个|次|条|题|份|套|家|人|k|K|w|W)(?![A-Za-z])/g) || [];
  for (const m of suf) out.add(normUnitTok(m));
  const pre = c.match(/(?:qps|tps|dau|mau|rt|sla|并发)\s*[:：]?\s*\d+(?:\.\d+)?%?/gi) || [];
  for (const m of pre) out.add(m.replace(/\s+/g, "").toLowerCase());
  return out;
}

function isPlainNumberEquiv(tok, rawPlainNums) {
  const m = tok.match(/^(\d+(?:\.\d+)?)(k|w|千|万|亿)$/);
  if (!m) return false;
  const mult = UNIT_DIM[m[2]] ? UNIT_DIM[m[2]][1] : 0;
  if (!mult) return false;
  const target = parseFloat(m[1]) * mult;
  return rawPlainNums.some((n) => Math.abs(n - target) <= Math.max(1, target * 0.01));
}

function extractDimVals(s) {
  const c = String(s || "")
    .normalize("NFKC")
    .replace(/\[待补充[:：][^\]]+\]/g, "")
    .replace(/1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}/g, "")
    .replace(/(?:19|20)\d{2}(?:[.\-/年]\d{1,2})?/g, "");
  const byDim = {};
  const re = /(\d+(?:\.\d+)?)\s*(%|亿|万|千|百|小时|分钟|毫秒|秒|ms|min|s|h|天|个|次|条|题|份|套|家|人|k|K|w|W)/g;
  let m;
  while ((m = re.exec(c)) !== null) {
    const num = parseFloat(m[1]);
    const u = m[2].toLowerCase();
    if (UNIT_DIM[u] && num > 0) {
      const [dim, mult] = UNIT_DIM[u];
      (byDim[dim] = byDim[dim] || []).push(num * mult);
    }
  }
  return byDim;
}

function isDerivedQuant(tok, rawDimVals) {
  const m = tok.match(/^(\d+(?:\.\d+)?)(%|倍|亿|万|w|千|k|小时|h|分钟|min|秒|s|毫秒|ms)$/);
  if (!m) return false;
  const val = parseFloat(m[1]);
  const kind = m[2];
  if (kind === "%" || kind === "倍") {
    for (const [dim, vals] of Object.entries(rawDimVals)) {
      const uniq = Array.from(new Set(vals));
      if (uniq.length < 2) continue;
      for (let i = 0; i < uniq.length; i++) {
        for (let j = 0; j < uniq.length; j++) {
          if (i === j || uniq[i] <= 0) continue;
          const a = uniq[i];
          const b = uniq[j];
          const cands = kind === "%" ? [(b / a) * 100, (Math.abs(b - a) / a) * 100] : [b / a];
          if (kind === "%" && dim === "pct") cands.push(Math.abs(b - a));
          const tol = kind === "%" ? Math.max(1.0, Math.abs(val) * 0.015) : Math.max(0.08, Math.abs(val) * 0.02);
          if (cands.some((c) => Math.abs(c - val) <= tol)) return true;
        }
      }
    }
    return false;
  }
  if (UNIT_DIM[kind]) {
    const [targetDim, mult] = UNIT_DIM[kind];
    const targetVal = val * mult;
    const uniq = Array.from(new Set(rawDimVals[targetDim] || [])).sort((x, y) => x - y);
    if (uniq.length >= 2) {
      const tol = Math.max(0.05 * mult, Math.abs(targetVal) * 0.015);
      for (let i = 0; i < uniq.length; i++) {
        for (let j = i + 1; j < uniq.length; j++) {
          if (Math.abs(uniq[j] - uniq[i] - targetVal) <= tol) return true;
        }
      }
    }
  }
  return false;
}

function flattenResumeText(r) {
  if (!r) return "";
  const parts = [];
  const walk = (x) => {
    if (typeof x === "string") parts.push(x);
    else if (Array.isArray(x)) x.forEach(walk);
    else if (x && typeof x === "object") {
      for (const [k, v] of Object.entries(x)) {
        if (k !== "photo") walk(v);
      }
    }
  };
  walk(r);
  return parts.join("\n");
}

export function calibrateReportScore(report) {
  if (!report || !Array.isArray(report.dimensions)) return;
  let wSum = 0;
  let scSum = 0;
  for (const d of report.dimensions) {
    const wm = String(d?.weight || "").match(/\d+(?:\.\d+)?/);
    const sm = String(d?.score ?? "").match(/\d+(?:\.\d+)?/);
    if (wm && sm) {
      const w = parseFloat(wm[0]);
      wSum += w;
      scSum += w * Math.max(0, Math.min(5, parseFloat(sm[0])));
    }
  }
  if (wSum > 0) {
    report.overall_score = Math.round((scSum / wSum) * 10) / 10;
  }
}

export function verifyBundle(resume, report, rawResume, targetJd) {
  const errors = [];
  const infos = [];
  const fullText = flattenResumeText(resume);

  // 1. Draft placeholder guard
  const todos = fullText.match(/(?:\[待补充[:：][^\]]+\]|待补充|TODO|XX%)/g);
  if (todos && todos.length) {
    errors.push(`正式简历正文残留占位符 ${JSON.stringify(todos)}，必须改为自然诚实的定性表述。`);
  }

  // 2. Zero-hallucination & anti-inflation vs raw resume
  const rawN = normText(rawResume);
  const rawLower = String(rawResume || "").normalize("NFKC").toLowerCase();
  const tailN = normText(fullText);
  const tailLower = fullText.normalize("NFKC").toLowerCase();
  const rawYears = extractYears(rawResume);
  const rawQuants = extractQuantTokens(rawResume);
  const rawDims = extractDimVals(rawResume);
  const rawPlainNums = (String(rawResume || "").normalize("NFKC").replace(/(\d),(\d{3})\b/g, "$1$2").match(/\d+(?:\.\d+)?/g) || []).map(Number).filter((n) => n >= 100);
  const isCrossLangEn = safeStr(resume?.lang).toLowerCase() === "en" && hasCjk(rawResume);
  let crossLangExempted = false;

  for (const e of resume?.experience || []) {
    const comp = safeStr(e?.company);
    if (comp && !companyMatchesRaw(comp, rawN)) {
      if (isCrossLangEn && !hasCjk(comp)) {
        crossLangExempted = true;
      } else {
        errors.push(`零编造拦截：公司名「${comp}」未出现在原始简历中。`);
      }
    }
    for (const y of extractYears(e?.period)) {
      if (!rawYears.has(y)) errors.push(`零编造拦截：工作年份「${y}」未出现在原始简历中。`);
    }
  }

  for (const e of resume?.education || []) {
    const sch = safeStr(e?.school);
    const deg = safeStr(e?.degree);
    if (sch && !rawN.includes(normText(sch))) {
      if (isCrossLangEn && !hasCjk(sch)) {
        crossLangExempted = true;
      } else {
        errors.push(`零编造拦截：学校名「${sch}」未出现在原始简历中。`);
      }
    }
    if (deg && !degreeMatchesRaw(deg, rawN, rawLower)) {
      errors.push(`零编造拦截：学历「${deg}」未出现在原始简历中。`);
    }
    for (const y of extractYears(e?.period)) {
      if (!rawYears.has(y)) errors.push(`零编造拦截：教育年份「${y}」未出现在原始简历中。`);
    }
  }
  if (crossLangExempted) {
    infos.push("跨语种翻译模式（中→英）：英文公司/学校译名已免字面比对，仍严格校验年份、学位与量化指标。");
  }

  for (const [w, excl, rawEv] of CN_INFLATION) {
    const wn = normText(w);
    const checkT = excl ? tailN.split(normText(excl)).join("") : tailN;
    const hasRawEv = rawN.includes(wn) || (Boolean(rawEv) && rawEv.test(rawN));
    if (checkT.includes(wn) && !hasRawEv) {
      errors.push(`防隐性拔高拦截：原简历未出现「${w}」，禁止擅自拔高。`);
    }
  }

  for (const [lbl, re] of EN_INFLATION) {
    if (re.test(tailLower) && !re.test(rawLower)) {
      errors.push(`防隐性拔高拦截：原简历未出现「${lbl}」，禁止偷改指标口径。`);
    }
  }

  const derivedOk = [];
  const trulyNew = [];
  for (const q of Array.from(extractQuantTokens(fullText)).sort()) {
    if (!rawQuants.has(q)) {
      if (isDerivedQuant(q, rawDims) || isPlainNumberEquiv(q, rawPlainNums)) derivedOk.push(q);
      else trulyNew.push(q);
    }
  }
  if (derivedOk.length) infos.push(`同量纲换算指标已放行：${derivedOk.join("、")}`);
  if (trulyNew.length) {
    errors.push(`量化数据一致性拦截：以下量化指标未在原简历中出现，严禁捏造：${JSON.stringify(trulyNew)}`);
  }

  // 3. Report & JD quote gate
  if (report) {
    const jdNorm = normJd(targetJd);
    for (const rf of report.red_flags || []) {
      const st = safeStr(rf?.ask_stage);
      if (st && st !== "业务/技术面" && st !== "HR面/谈薪环节") {
        errors.push(`暗坑 ask_stage="${st}" 不合法，只能填 "业务/技术面" 或 "HR面/谈薪环节"。`);
      }
      const q = safeStr(rf?.quote);
      const qn = normJd(q);
      if (qn && jdNorm && !jdNorm.includes(qn)) {
        const frags = qn.split(/\.{2,}|…+/).filter((x) => x.length >= 4);
        if (!frags.length || !frags.every((f) => jdNorm.includes(f))) {
          errors.push(`JD 暗坑防脑补拦截：引文「${q}」未出现在目标 JD 原文中，请直接逐字摘录或删除该条。`);
        }
      }
    }
    for (const bm of report.boss_messages || []) {
      const t = safeStr(bm?.message);
      if (t.length > 120) errors.push(`BOSS 话术「${bm.style}」达 ${t.length} 字，必须压缩至 ≤120 字。`);
      if (/定制简历|针对贵司定制/.test(t)) errors.push(`BOSS 话术包含穿帮词（定制简历），请删除。`);
      if (/XX|待补充/.test(t)) errors.push(`BOSS 话术包含未替换占位符（XX/待补充）。`);
    }
    for (const om of report.outreach_messages || []) {
      const t = safeStr(om?.message);
      const ch = safeStr(om?.channel);
      if (/boss/i.test(ch) && t.length > 120) errors.push(`多渠道话术(${ch})超 120 字红线。`);
      if (/定制简历|针对贵司定制/.test(t)) errors.push(`多渠道话术(${ch})包含穿帮词。`);
      if (/XX|待补充/.test(t)) errors.push(`多渠道话术(${ch})包含占位符。`);
    }
  }

  return { passed: errors.length === 0, errors, infos };
}
