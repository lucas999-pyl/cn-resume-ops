import argparse
import csv
import json
import math
import os
import re
import sys
from datetime import datetime

FIELDS = ["日期", "公司", "岗位", "匹配分", "建议结论", "高风险暗坑数", "定制简历PDF", "投递状态"]


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def safe_float(v, default=0.0) -> float:
    if v is None or isinstance(v, bool):
        return default
    if isinstance(v, (int, float)):
        val = float(v)
    else:
        m = re.search(r"-?\d+(?:\.\d+)?", str(v))
        val = float(m.group(0)) if m else default
    if not math.isfinite(val):
        return default
    return max(0.0, min(5.0, val))


def sanitize_csv_cell(val) -> str:
    """Prevent CSV formula injection (=, +, -, @) and strip embedded newlines."""
    s = re.sub(r"[\r\n]+", " ", str(val if val is not None else "")).strip()
    if s and s[0] in ("=", "+", "-", "@", "\t"):
        return "'" + s
    return s


def upsert_tracker(report_json: str, pdf_path: str, tracker_csv: str, status: str = "待投递"):
    with open(report_json, "r", encoding="utf-8") as f:
        rep = json.load(f)
    if not isinstance(rep, dict):
        raise ValueError("report_data.json 根节点必须是 JSON 对象")

    meta = rep.get("meta") if isinstance(rep.get("meta"), dict) else {}
    flags = rep.get("red_flags") if isinstance(rep.get("red_flags"), list) else []
    high_flags = sum(
        1 for x in flags if isinstance(x, dict) and str(x.get("level", "")).lower() == "high"
    )

    company = sanitize_csv_cell(meta.get("target_company") or "")
    role = sanitize_csv_cell(meta.get("target_role") or "")
    new_row = {
        "日期": sanitize_csv_cell(meta.get("generated_at") or datetime.now().strftime("%Y-%m-%d")),
        "公司": company,
        "岗位": role,
        "匹配分": f"{safe_float(rep.get('overall_score')):.1f}/5.0",
        "建议结论": sanitize_csv_cell(rep.get("verdict") or ""),
        "高风险暗坑数": str(high_flags),
        "定制简历PDF": sanitize_csv_cell(os.path.abspath(pdf_path)),
        "投递状态": sanitize_csv_cell(status),
    }

    rows = []
    if os.path.isfile(tracker_csv) and os.path.getsize(tracker_csv) > 0:
        with open(tracker_csv, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for r in reader:
                clean_r = {k: (r.get(k) or "").lstrip("\ufeff") for k in FIELDS}
                if any(clean_r.values()):
                    rows.append(clean_r)

    key_new = (company.lower(), role.lower())
    updated = False
    for idx, r in enumerate(rows):
        if (r["公司"].lower(), r["岗位"].lower()) == key_new:
            # Preserve manual status if user already changed it from default
            if r["投递状态"] and r["投递状态"] != "待投递" and status == "待投递":
                new_row["投递状态"] = r["投递状态"]
            rows[idx] = new_row
            updated = True
            break
    if not updated:
        rows.append(new_row)

    os.makedirs(os.path.dirname(os.path.abspath(tracker_csv)), exist_ok=True)
    tmp_path = tracker_csv + ".tmp"
    with open(tmp_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(tmp_path, tracker_csv)
    action = "updated" if updated else "added"
    print(f"OK: {action} application ({len(rows)} total) -> {tracker_csv}")


def main():
    setup_utf8_console()
    ap = argparse.ArgumentParser(description="将本次岗位匹配与定制简历记录原子更新至求职台账 tracker.csv（自动去重防乱码）")
    ap.add_argument("--report", required=True, help="report_data.json 路径")
    ap.add_argument("--pdf", required=True, help="生成的定制简历 PDF 路径")
    ap.add_argument("--tracker", required=True, help="台账 CSV 路径（如 output/tracker.csv）")
    ap.add_argument("--status", default="待投递", help="投递状态（默认：待投递）")
    args = ap.parse_args()
    upsert_tracker(args.report, args.pdf, args.tracker, args.status)


if __name__ == "__main__":
    main()
