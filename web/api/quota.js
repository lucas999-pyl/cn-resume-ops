import { extractClientIp, getQuotaStatus } from "../lib/quota.js";

export default async function handler(req, res) {
  res.setHeader("Cache-Control", "no-store");
  if (req.method !== "GET") {
    return res.status(405).json({ ok: false, error: "Method Not Allowed" });
  }
  try {
    const ip = extractClientIp(req);
    const quota = await getQuotaStatus(ip);
    const model = process.env.BAILIAN_MODEL || "qwen-plus";
    const configured = Boolean(process.env.BAILIAN_API_KEY);
    return res.status(200).json({ ok: true, configured, model, quota });
  } catch (err) {
    return res.status(500).json({ ok: false, error: err?.message || "Quota check failed" });
  }
}
