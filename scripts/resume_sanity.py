import argparse
import json
import os
import re
import sys
from datetime import datetime


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _parse_ym(token: str):
    """Parse YYYY.MM / YYYY-MM / YYYY年MM月 / YYYY into integer month index (year*12 + month)."""
    s = str(token or "").strip()
    if not s:
        return None
    if any(k in s for k in ("至今", "现在", "Present", "present", "Current", "current")):
        now = datetime.now()
        return now.year * 12 + now.month
    m = re.search(r"((?:19|20)\d{2})\s*[.\-/年]\s*(\d{1,2})", s)
    if m:
        y, mo = int(m.group(1)), min(12, max(1, int(m.group(2))))
        return y * 12 + mo
    m2 = re.search(r"((?:19|20)\d{2})", s)
    if m2:
        return int(m2.group(1)) * 12 + 6
    return None


def _parse_period(period_str: str):
    parts = re.split(r"\s*(?:-|–|—|~|至|到)\s*", str(period_str or "").strip())
    if len(parts) < 2:
        return None, None
    return _parse_ym(parts[0]), _parse_ym(parts[1])


def audit_resume_sanity(data: dict) -> list:
    """Deterministic sanity & plausibility checks on a structured resume JSON:
    catches timeline gaps (>3 months), reversed/overlapping periods, vague anonymized company names,
    unquantified bullet lists, and missing contact/portfolio essentials."""
    findings = []
    if not isinstance(data, dict):
        return findings

    basic = data.get("basic") if isinstance(data.get("basic"), dict) else {}
    exps = [e for e in (data.get("experience") or []) if isinstance(e, dict)]
    edus = [e for e in (data.get("education") or []) if isinstance(e, dict)]
    is_campus = str(data.get("candidate_type") or "").lower() == "campus"

    # 1. Missing essential contact info
    if not str(basic.get("phone") or "").strip():
        findings.append({
            "level": "high",
            "category": "联系信息缺失",
            "issue": "未填写手机号",
            "fix": "正式投递前请补全常用手机号，否则 HR 无法直接电话约面。"
        })
    if not str(basic.get("email") or "").strip():
        findings.append({
            "level": "medium",
            "category": "联系信息缺失",
            "issue": "未填写电子邮箱",
            "fix": "大厂/国企/银行面试通知与笔试链接多发邮箱，建议补充专业邮箱。"
        })

    # 2. Vague / placeholder / non-standard company names (e.g. 某公司 / 某银行)
    vague_re = re.compile(r"(?:某[^\s，,。]{1,8}(?:公司|银行|企业|机构|平台|大厂|互联网)|XX公司|xxx)", re.IGNORECASE)
    for e in exps:
        comp = str(e.get("company") or "").strip()
        if comp and vague_re.search(comp):
            findings.append({
                "level": "high",
                "category": "机构名称不规范",
                "issue": f"经历中的机构名「{comp}」疑似模糊简称或占位词",
                "fix": "正式投递前请替换为工商注册规范全称（如总行/省分行准确层级），避免背调或面试显得不严谨。"
            })

    # 3. Timeline sanity: reversed dates, long career gaps (>3 months for experienced), severe overlaps
    intervals = []
    for e in exps:
        comp = str(e.get("company") or "某段经历").strip()
        per = str(e.get("period") or "").strip()
        s_m, e_m = _parse_period(per)
        if s_m and e_m:
            if e_m < s_m:
                findings.append({
                    "level": "high",
                    "category": "时间线倒挂",
                    "issue": f"「{comp}」起止时间「{per}」结束早于开始",
                    "fix": "请核对并修正年份月份，时间笔误是 HR 初筛最易直接淘汰的低级硬伤。"
                })
            else:
                intervals.append((s_m, e_m, comp, per))

    intervals.sort(key=lambda x: x[0])
    for i in range(1, len(intervals)):
        prev_s, prev_e, prev_c, _ = intervals[i - 1]
        cur_s, cur_e, cur_c, _ = intervals[i]
        gap = cur_s - prev_e
        if not is_campus and gap > 3:
            findings.append({
                "level": "medium",
                "category": "空窗期预警",
                "issue": f"「{prev_c}」与「{cur_c}」之间存在约 {gap} 个月经历空窗",
                "fix": "建议提前准备好简洁正向的空窗期解释口径（如备考/全职进修/家庭事务/个人项目），面试几乎必问。"
            })
        elif gap < -2:
            findings.append({
                "level": "medium",
                "category": "时间重叠核查",
                "issue": f"「{prev_c}」与「{cur_c}」时间重叠约 {-gap} 个月",
                "fix": "若是兼职/实习并行请显性标注；若是笔误请修正，避免背调起疑。"
            })

    # 4. Unquantified experience bullets check (pure duty log without metrics)
    num_re = re.compile(r"\d+(?:\.\d+)?\s*(?:%|倍|万|亿|千|百|小时|分钟|秒|ms|s|天|个|次|条|份|套|家|人|元|k|K|w|W)")
    for e in exps:
        comp = str(e.get("company") or "工作经历").strip()
        bullets = [str(b or "").strip() for b in (e.get("bullets") or []) if str(b or "").strip()]
        if bullets and not any(num_re.search(b) for b in bullets):
            findings.append({
                "level": "medium",
                "category": "缺少量化支撑",
                "issue": f"「{comp}」全部 {len(bullets)} 条描述均无任何量化数字",
                "fix": "严禁编造数字，但建议回忆真实业务规模（服务人数、接口量、处理份数、耗时或成本变化）补充进底本后再增量重算。"
            })

    # 5. Education date sanity
    for ed in edus:
        sch = str(ed.get("school") or "教育经历").strip()
        per = str(ed.get("period") or "").strip()
        s_m, e_m = _parse_period(per)
        if s_m and e_m and e_m < s_m:
            findings.append({
                "level": "high",
                "category": "学历时间倒挂",
                "issue": f"「{sch}」学历起止时间「{per}」异常",
                "fix": "请核对入学与毕业年月。"
            })

    return findings


def main():
    setup_utf8_console()
    ap = argparse.ArgumentParser(description="对 tailored_resume.json 执行确定性逻辑自洽与常识硬伤体检")
    ap.add_argument("json_path", help="tailored_resume.json 路径")
    ap.add_argument("--out", default=None, help="可选：输出 JSON 路径")
    args = ap.parse_args()
    with open(args.json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    res = audit_resume_sanity(data)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    print(f"[SANITY CHECK] Found {len(res)} item(s) in {os.path.basename(args.json_path)}")
    for item in res:
        print(f"  - [{item['level'].upper()}] {item['category']}: {item['issue']} -> {item['fix']}")


if __name__ == "__main__":
    main()
