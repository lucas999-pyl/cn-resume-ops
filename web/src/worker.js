import { calibrateReportScore, verifyBundle } from "../lib/gate.js";

/**
 * CN-Resume-Ops Cloudflare Worker (Static Assets + KV Daily/Monthly Quota + Bailian qwen3.8-flash)
 *
 * - Single KV key per Beijing month (`cnro:m:YYYY-MM`) stores both monthly total & today's IP/global counts!
 * - Keeps writes strictly <= 1 per successful call (500 calls/day = 500 KV writes/day, well under 1,000 free/day).
 * - Enforces 3 hard limits atomically:
 *     1) PER_IP_DAILY_LIMIT   (default 5 / Beijing day)
 *     2) GLOBAL_DAILY_LIMIT   (default 500 / Beijing day)
 *     3) MONTHLY_GLOBAL_LIMIT (default 5000 / Beijing month -> ~35 RMB/month hard cost cap!)
 */

const memMonths = new Map();

const PACK_RULES = {
  internet_tech: {
    name: "互联网研发 / AI / 算法 / 测试 / 产品",
    theme: "tech",
    rules:
      "重点突出技术架构选型、并发/延迟/准确率等工程指标与业务闭环；严禁将“了解/熟悉”拔高为“精通”，严禁将平均耗时偷改为 P50/P99；排雷重点检查一人三岗、高绩效压底薪、大小周/隐性996。",
  },
  ops_design_media: {
    name: "运营 / 新媒体 / 市场 / 设计 / 跨境电商",
    theme: "minimal",
    rules:
      "重点突出爆文率、CTR/ROI/转化率与可复用 SOP；作品集放链接或 custom_sections；严禁把团队整体 GMV 吹成个人业绩；排雷重点检查无底薪纯提成、随时响应热点不调休。",
  },
  sales_bd: {
    name: "销售 / 政企大客户 KA / BD / 客户成功",
    theme: "classic",
    rules:
      "重点突出年度回款额、目标完成率、客单价、续费率与招投标控标；允许基于原简历同量纲数字做合法完成率换算；排雷重点检查提成阶梯不透明、画饼期权与无保底压力。",
  },
  finance_legal_eng: {
    name: "财务 / 审计 / 法务 / 制造 / 供应链 / 工程",
    theme: "classic",
    rules:
      "将 CPA/法考/中级会计师/一级建造师等硬资质放显眼位置或 custom_sections；重点突出合规零差错、账期/降本/良率/交付周期改善；严禁虚构未持有的执业证书。",
  },
  soe_bank_academic: {
    name: "国企 / 银行 / 医疗 / 科研学术 / 教师",
    theme: "formal",
    rules:
      "国企/银行校招默认 formal 表格式 + 教育置顶 + 政治面貌；医疗/科研学术可开启 2 页模式并在 custom_sections 单独列代表性论文（一作/共一/IF）、基金课题编号、发明专利与执业医师证；话术优先给邮件自荐/网申开放题。",
  },
};

function getBeijingClock(now = new Date()) {
  const bj = new Date(now.getTime() + 8 * 3600000);
  const y = bj.getUTCFullYear();
  const m = String(bj.getUTCMonth() + 1).padStart(2, "0");
  const d = String(bj.getUTCDate()).padStart(2, "0");
  return { monthStr: `${y}-${m}`, dateStr: `${y}-${m}-${d}` };
}

function getLimits(env) {
  const ipLimit = Math.max(1, parseInt(env?.PER_IP_DAILY_LIMIT || "5", 10) || 5);
  const globalLimit = Math.max(1, parseInt(env?.GLOBAL_DAILY_LIMIT || "500", 10) || 500);
  const monthlyLimit = Math.max(1, parseInt(env?.MONTHLY_GLOBAL_LIMIT || "5000", 10) || 5000);
  return { ipLimit, globalLimit, monthlyLimit };
}

function extractClientIp(request) {
  return (
    request.headers.get("CF-Connecting-IP") ||
    (request.headers.get("X-Forwarded-For") || "").split(",")[0].trim() ||
    "127.0.0.1"
  );
}

async function hashIp(ip, salt) {
  const data = new TextEncoder().encode(`${salt || "cn-resume-ops-cf"}:${ip}`);
  const buf = await crypto.subtle.digest("SHA-256", data);
  return Array.from(new Uint8Array(buf))
    .slice(0, 8)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

async function readMonthState(env, monthStr, dateStr) {
  const key = `cnro:m:${monthStr}`;
  let raw = null;
  if (env?.QUOTA_KV) {
    raw = await env.QUOTA_KV.get(key, "json");
  } else {
    raw = memMonths.get(key) || null;
  }
  const base = raw && typeof raw === "object"
    ? { total: Number(raw.total) || 0, day: String(raw.day || ""), g: Number(raw.g) || 0, ips: raw.ips && typeof raw.ips === "object" ? { ...raw.ips } : {} }
    : { total: 0, day: dateStr, g: 0, ips: {} };

  // Roll daily bucket cleanly when Beijing date changes while keeping monthly total
  if (base.day !== dateStr) {
    base.day = dateStr;
    base.g = 0;
    base.ips = {};
  }
  return base;
}

async function writeMonthState(env, monthStr, state) {
  const key = `cnro:m:${monthStr}`;
  if (env?.QUOTA_KV) {
    await env.QUOTA_KV.put(key, JSON.stringify(state), { expirationTtl: 3456000 }); // 40 days
  } else {
    memMonths.set(key, state);
  }
}

function formatQuota(dateStr, monthStr, backend, ipUsed, globalUsed, monthlyUsed, ipLimit, globalLimit, monthlyLimit) {
  return {
    date: dateStr,
    month: monthStr,
    backend,
    ip_limit: ipLimit,
    ip_used: ipUsed,
    ip_remaining: Math.max(0, ipLimit - ipUsed),
    global_limit: globalLimit,
    global_used: globalUsed,
    global_remaining: Math.max(0, globalLimit - globalUsed),
    monthly_limit: monthlyLimit,
    monthly_used: monthlyUsed,
    monthly_remaining: Math.max(0, monthlyLimit - monthlyUsed),
    reset_at: "明日 00:00（北京时间）",
  };
}

function buildSystemPrompt(packKey, candidateType, maxPages) {
  const pack = PACK_RULES[packKey] || PACK_RULES.internet_tech;
  const theme = packKey === "soe_bank_academic" && maxPages >= 2 ? "classic" : pack.theme;
  return `你是 CN-Resume-Ops v2.0 中国本土化求职靶向简历与 JD 排雷专家。
当前加载行业规则包：【${pack.name}】
${pack.rules}

【绝对不可违背的铁律】
1. 零编造：严禁虚构原简历不存在的公司名、职位、学校、学历、起止年份、技术栈、证书或量化数据（允许基于原简历同量纲数字做合法换算，如 180人/120人=150%）。
2. 防隐性拔高：原简历没写时，严禁出现“精通 / 主导 / 全栈 / 架构师 / 技术专家 / 从0到1搭建 / 百万级 / 千万级 / 亿级 / P50 / P95 / P99”。
3. 正式简历零草稿占位符：resume 正文绝不出现“[待补充] / TODO / XX%”；缺数据的建议放进 report.gaps_and_placeholders。
4. JD 暗坑防脑补：report.red_flags[].quote 必须逐字摘自目标 JD 原文（无明显暗坑可返回空数组 []）；ask_stage 只能填 "业务/技术面" 或 "HR面/谈薪环节"（绝不建议技术一面问薪资或加班）。
5. 话术规范：boss_messages 每条严格 ≤120 字且严禁出现“定制简历”“针对贵司定制”等穿帮词及 XX/待补充占位符。
6. 严格输出单个合法 JSON 对象，顶层键严格为 "resume" 和 "report"：
{
  "resume": {
    "theme": "${theme}",
    "candidate_type": "${candidateType}",
    "max_pages": ${maxPages},
    "basic": {"name":"","target_role":"","years_of_exp":"","education_brief":"","city":"","status":"","political_status":"","phone":"","email":"","links":[]},
    "summary": "限2行，核心定位+最硬真实数据，支持**加粗**",
    "experience": [{"company":"","role":"","period":"","location":"","bullets":["每条<=2行，突出职责与结果"]}],
    "projects": [{"name":"","role":"","period":"","tech_stack":"","bullets":[""]}],
    "skills": [{"category":"","items":""}],
    "education": [{"school":"","degree":"","major":"","period":"","honors":""}],
    "custom_sections": [{"title":"","items":[""]}]
  },
  "report": {
    "meta": {"candidate_name":"","target_company":"","target_role":"","generated_at":"YYYY-MM-DD"},
    "overall_score": 4.0,
    "verdict": "强烈建议投递 / 谨慎投递 / 建议跳过",
    "verdict_reason": "一句话直给决策结论",
    "dimensions": [
      {"name":"核心技能命中率","weight":"30%","score":4.0,"comment":""},
      {"name":"业务场景契合度","weight":"25%","score":4.0,"comment":""},
      {"name":"职级年限匹配","weight":"20%","score":4.0,"comment":""},
      {"name":"量化成果稀缺度","weight":"15%","score":4.0,"comment":""},
      {"name":"硬性门槛合规度","weight":"10%","score":4.0,"comment":""}
    ],
    "jd_keyword_map": {"matched":["原简历已硬命中的JD核心词"],"highlighted":["原简历有基础、本次已帮你显性化前置的词"],"missing_unfabricated":["JD要求但原简历真没有、严守零编造未写入的词"]},
    "red_flags": [{"level":"high|medium|info","ask_stage":"业务/技术面|HR面/谈薪环节","quote":"逐字摘自JD原文","risk":"","verify_question":""}],
    "gaps_and_placeholders": [{"gap":"","action":""}],
    "diff_highlights": [{"section":"","before":"","after":"","why":""}],
    "boss_messages": [{"style":"发给 HR（≤80字）","message":""},{"style":"发给业务/技术 Leader（≤100字）","message":""},{"style":"极简破冰（≤60字）","message":""}],
    "outreach_messages": [{"channel":"邮件自荐 / 网申开放题","style":"","message":""}],
    "extra_scripts": [{"scene":"24小时已读不回体面捞人","message":""},{"scene":"防压薪期望薪资应答","message":""}],
    "interview_qa": [{"question":"","trap":"","star_outline":"","follow_up":"","red_line":""}]
  }
}
interview_qa 请给出 5 道针对该候选人短板的真实拷打题。`;
}

function parseJsonResponse(content) {
  let s = String(content || "").trim();
  const fenced = s.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fenced) s = fenced[1].trim();
  const first = s.indexOf("{");
  const last = s.lastIndexOf("}");
  if (first >= 0 && last > first) s = s.slice(first, last + 1);
  return JSON.parse(s);
}

async function callBailian({ apiKey, baseUrl, model, messages, fetchImpl = fetch }) {
  const url = `${baseUrl.replace(/\/+$/, "")}/chat/completions`;
  const resp = await fetchImpl(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      model,
      temperature: 0.25,
      max_tokens: 6144,
      enable_thinking: false,
      response_format: { type: "json_object" },
      messages,
    }),
  });
  const text = await resp.text();
  if (!resp.ok) {
    throw new Error(`百炼模型返回 HTTP ${resp.status}: ${text.slice(0, 240)}`);
  }
  const data = JSON.parse(text);
  const content = data?.choices?.[0]?.message?.content;
  if (!content) throw new Error("模型未返回有效文本内容");
  return content;
}

function jsonResp(payload, status = 200) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
    },
  });
}

export async function handleQuota(request, env) {
  const { monthStr, dateStr } = getBeijingClock();
  const { ipLimit, globalLimit, monthlyLimit } = getLimits(env);
  const ipHash = await hashIp(extractClientIp(request), env?.QUOTA_SALT);
  const state = await readMonthState(env, monthStr, dateStr);
  const quota = formatQuota(
    dateStr,
    monthStr,
    env?.QUOTA_KV ? "cloudflare-kv" : "memory",
    state.ips[ipHash] || 0,
    state.g || 0,
    state.total || 0,
    ipLimit,
    globalLimit,
    monthlyLimit
  );
  return jsonResp({
    ok: true,
    configured: Boolean(env?.BAILIAN_API_KEY),
    model: env?.BAILIAN_MODEL || "qwen3.8-flash",
    quota,
  });
}

export async function handleAnalyze(request, env, fetchImpl = fetch) {
  let body;
  try {
    body = await request.json();
  } catch {
    return jsonResp({ ok: false, error: "请求体不是合法 JSON" }, 400);
  }

  const rawResume = String(body?.raw_resume || "").trim();
  const targetJd = String(body?.target_jd || "").trim();
  const pack = PACK_RULES[body?.pack] ? body.pack : "internet_tech";
  const candidateType = body?.candidate_type === "campus" ? "campus" : "experienced";
  const maxPages = Number(body?.max_pages) >= 2 ? 2 : 1;

  if (rawResume.length < 30) {
    return jsonResp({ ok: false, error: "原始简历内容过短（至少 30 字），请上传文件或粘贴完整简历。" }, 400);
  }
  if (targetJd.length < 20) {
    return jsonResp({ ok: false, error: "目标岗位 JD 内容过短（至少 20 字），请粘贴完整职位描述。" }, 400);
  }
  if (rawResume.length > 12000 || targetJd.length > 8000) {
    return jsonResp({ ok: false, error: "输入内容过长（简历限 12000 字、JD 限 8000 字），请精简后重试。" }, 400);
  }

  const userKey = String(body?.user_api_key || "").trim();
  const useByok = Boolean(userKey);
  const apiKey = useByok ? userKey : env?.BAILIAN_API_KEY || "";
  const baseUrl =
    (useByok && body?.user_base_url) ||
    env?.BAILIAN_BASE_URL ||
    "https://dashscope.aliyuncs.com/compatible-mode/v1";
  const model = (useByok && body?.user_model) || env?.BAILIAN_MODEL || "qwen3.8-flash";

  if (!apiKey) {
    return jsonResp(
      { ok: false, error: "服务端尚未配置 BAILIAN_API_KEY Secret，请先在 Cloudflare 后台配置。" },
      503
    );
  }

  const { monthStr, dateStr } = getBeijingClock();
  const { ipLimit, globalLimit, monthlyLimit } = getLimits(env);
  const ipHash = await hashIp(extractClientIp(request), env?.QUOTA_SALT);
  const backend = env?.QUOTA_KV ? "cloudflare-kv" : "memory";
  const state = await readMonthState(env, monthStr, dateStr);
  const curIp = state.ips[ipHash] || 0;
  const curGlobal = state.g || 0;
  const curMonthly = state.total || 0;

  if (!useByok) {
    if (curMonthly >= monthlyLimit) {
      const q = formatQuota(dateStr, monthStr, backend, curIp, curGlobal, curMonthly, ipLimit, globalLimit, monthlyLimit);
      return jsonResp(
        {
          ok: false,
          code: "MONTHLY_LIMIT",
          error: `本月全站 ${monthlyLimit} 次作者自费免费额度已全部领完（下月 1 号 00:00 重置），可安装开源 Skill 本地无限免费用或填入自有 Key 继续。`,
          quota: q,
        },
        429
      );
    }
    if (curGlobal >= globalLimit) {
      const q = formatQuota(dateStr, monthStr, backend, curIp, curGlobal, curMonthly, ipLimit, globalLimit, monthlyLimit);
      return jsonResp(
        {
          ok: false,
          code: "GLOBAL_LIMIT",
          error: `今日全站 ${globalLimit} 次作者自费免费额度已全部领完（${q.reset_at}重置）。`,
          quota: q,
        },
        429
      );
    }
    if (curIp >= ipLimit) {
      const q = formatQuota(dateStr, monthStr, backend, curIp, curGlobal, curMonthly, ipLimit, globalLimit, monthlyLimit);
      return jsonResp(
        {
          ok: false,
          code: "IP_LIMIT",
          error: `你今天的 ${ipLimit} 次免费体验额度已用完（${q.reset_at}重置）。`,
          quota: q,
        },
        429
      );
    }
  }

  const sysPrompt = buildSystemPrompt(pack, candidateType, maxPages);
  const userPrompt = `=== 原始简历 ===\n${rawResume}\n\n=== 目标岗位 JD ===\n${targetJd}`;

  try {
    const firstRaw = await callBailian({
      apiKey,
      baseUrl,
      model,
      fetchImpl,
      messages: [
        { role: "system", content: sysPrompt },
        { role: "user", content: userPrompt },
      ],
    });
    let parsed = parseJsonResponse(firstRaw);
    let resume = parsed.resume || {};
    let report = parsed.report || {};
    calibrateReportScore(report);
    let gate = verifyBundle(resume, report, rawResume, targetJd);
    let healed = false;

    // 1-shot automatic self-healing if any anti-hallucination gate failed
    if (!gate.passed) {
      const fixPrompt = `你上一版输出的 JSON 触发了以下【代码级零编造与防脑补质检拦截】，请逐条严格修正并重新输出完整合法的 {"resume": ..., "report": ...} JSON（不得新增其他错误）：\n- ${gate.errors.join("\n- ")}`;
      try {
        const secondRaw = await callBailian({
          apiKey,
          baseUrl,
          model,
          fetchImpl,
          messages: [
            { role: "system", content: sysPrompt },
            { role: "user", content: userPrompt },
            { role: "assistant", content: firstRaw },
            { role: "user", content: fixPrompt },
          ],
        });
        const parsed2 = parseJsonResponse(secondRaw);
        const resume2 = parsed2.resume || resume;
        const report2 = parsed2.report || report;
        calibrateReportScore(report2);
        const gate2 = verifyBundle(resume2, report2, rawResume, targetJd);
        if (gate2.errors.length <= gate.errors.length) {
          resume = resume2;
          report = report2;
          gate = gate2;
          healed = true;
        }
      } catch {}
    }

    if (report && report.meta && !report.meta.generated_at) {
      report.meta.generated_at = dateStr;
    }

    // Consume daily + monthly quota in 1 single KV write ONLY after success!
    let nextIp = curIp;
    let nextGlobal = curGlobal;
    let nextMonthly = curMonthly;
    if (!useByok) {
      const latest = await readMonthState(env, monthStr, dateStr);
      nextIp = (latest.ips[ipHash] || 0) + 1;
      nextGlobal = (latest.g || 0) + 1;
      nextMonthly = (latest.total || 0) + 1;
      latest.ips[ipHash] = nextIp;
      latest.g = nextGlobal;
      latest.total = nextMonthly;
      await writeMonthState(env, monthStr, latest);
    }

    const quota = formatQuota(dateStr, monthStr, backend, nextIp, nextGlobal, nextMonthly, ipLimit, globalLimit, monthlyLimit);
    return jsonResp({ ok: true, model, byok: useByok, healed, gate, quota, resume, report }, 200);
  } catch (err) {
    const quota = formatQuota(dateStr, monthStr, backend, curIp, curGlobal, curMonthly, ipLimit, globalLimit, monthlyLimit);
    return jsonResp(
      { ok: false, error: `分析服务调用异常（未扣除本次免费额度）：${err?.message || "请稍后重试"}`, quota },
      502
    );
  }
}

export function _resetWorkerMemoryForTests() {
  memMonths.clear();
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/quota") {
      if (request.method !== "GET") return jsonResp({ ok: false, error: "Method Not Allowed" }, 405);
      return handleQuota(request, env);
    }
    if (url.pathname === "/api/analyze") {
      if (request.method !== "POST") return jsonResp({ ok: false, error: "Method Not Allowed" }, 405);
      return handleAnalyze(request, env);
    }
    if (env?.ASSETS) {
      return env.ASSETS.fetch(request);
    }
    return new Response("CN-Resume-Ops Worker is running.", { status: 200 });
  },
};
