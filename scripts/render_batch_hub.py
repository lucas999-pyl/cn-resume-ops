import argparse
import glob
import html
import json
import os
import sys


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def safe_str(v) -> str:
    return "" if v is None else str(v).strip()


def collect_jobs(root_dir: str) -> list:
    """Recursively discover all report_data.json bundles under root_dir and pair with local artifacts."""
    pattern = os.path.join(root_dir, "**", "report_data.json")
    found = sorted(glob.glob(pattern, recursive=True))
    jobs = []
    out_base = os.path.abspath(root_dir)
    for rep_path in found:
        try:
            with open(rep_path, "r", encoding="utf-8") as f:
                rep = json.load(f)
            if not isinstance(rep, dict):
                continue
        except Exception:
            continue
        folder = os.path.dirname(os.path.abspath(rep_path))
        meta = rep.get("meta") if isinstance(rep.get("meta"), dict) else {}
        score = float(rep.get("overall_score") or 0)
        flags = rep.get("red_flags") if isinstance(rep.get("red_flags"), list) else []
        high_flags = sum(1 for x in flags if isinstance(x, dict) and safe_str(x.get("level")).lower() == "high")
        med_flags = sum(1 for x in flags if isinstance(x, dict) and safe_str(x.get("level")).lower() == "medium")
        dims = rep.get("dimensions") if isinstance(rep.get("dimensions"), list) else []
        kw_map = rep.get("jd_keyword_map") if isinstance(rep.get("jd_keyword_map"), dict) else {}
        intel = rep.get("company_intel") if isinstance(rep.get("company_intel"), dict) else None

        # Discover sibling deliverables (relative to root_dir for portable HTML links)
        pdfs = [p for p in glob.glob(os.path.join(folder, "*.pdf")) if not os.path.basename(p).startswith("anon_")]
        docxs = glob.glob(os.path.join(folder, "*.docx"))
        html_rep = os.path.join(folder, "job_fit_report.html")

        def rel(p):
            return os.path.relpath(p, out_base).replace("\\", "/") if p and os.path.isfile(p) else ""

        tier = "skip" if score < 3.5 else ("priority" if (score >= 4.0 and high_flags <= 1) else "caution")
        jobs.append(
            {
                "company": safe_str(meta.get("target_company")) or os.path.basename(folder),
                "role": safe_str(meta.get("target_role")) or "目标岗位",
                "candidate": safe_str(meta.get("candidate_name")) or "候选人",
                "date": safe_str(meta.get("generated_at")),
                "score": round(score, 1),
                "verdict": safe_str(rep.get("verdict")),
                "reason": safe_str(rep.get("verdict_reason")),
                "tier": tier,
                "high_flags": high_flags,
                "med_flags": med_flags,
                "total_flags": len(flags),
                "top_flag": safe_str(flags[0].get("risk"))[:80] if flags and isinstance(flags[0], dict) else "未发现明显暗坑",
                "dimensions": [
                    {"name": safe_str(d.get("name")), "score": float(d.get("score") or 0)}
                    for d in dims
                    if isinstance(d, dict)
                ],
                "matched_cnt": len(kw_map.get("matched") or []),
                "missing_cnt": len(kw_map.get("missing_unfabricated") or []),
                "intel_summary": safe_str(intel.get("summary")) if intel else "",
                "pdf_rel": rel(pdfs[0]) if pdfs else "",
                "docx_rel": rel(docxs[0]) if docxs else "",
                "report_rel": rel(html_rep),
            }
        )

    # Sort: highest score first, then fewest high-risk traps
    jobs.sort(key=lambda j: (-j["score"], j["high_flags"], j["total_flags"]))
    return jobs


def render_batch_hub_html(jobs: list, title: str = "多岗位批量横向 PK 决策总览看板") -> str:
    n_total = len(jobs)
    n_pri = sum(1 for j in jobs if j["tier"] == "priority")
    n_cau = sum(1 for j in jobs if j["tier"] == "caution")
    n_skp = sum(1 for j in jobs if j["tier"] == "skip")
    cand = jobs[0]["candidate"] if jobs else "候选人"
    jobs_json = json.dumps(jobs, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{html.escape(title)} · CN-Resume-Ops</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", -apple-system, sans-serif; background: #F1F5F9; color: #0F172A; line-height: 1.55; padding: 24px 18px 60px; }}
  .wrap {{ max-width: 1200px; margin: 0 auto; }}
  .hero {{ background: linear-gradient(135deg, #0F172A 0%, #1E3A5F 100%); color: #F8FAFC; border-radius: 18px; padding: 24px 28px; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: center; gap: 18px; flex-wrap: wrap; }}
  .hero h1 {{ font-size: 24px; font-weight: 900; }}
  .hero p {{ color: #CBD5E1; font-size: 13.5px; margin-top: 5px; }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 18px; }}
  @media (max-width: 760px) {{ .kpi-row {{ grid-template-columns: repeat(2, 1fr); }} }}
  .kpi {{ background: #FFF; border: 1px solid #CBD5E1; border-radius: 14px; padding: 14px 18px; }}
  .kpi .kl {{ font-size: 12px; font-weight: 700; color: #64748B; }}
  .kpi .kv {{ font-size: 28px; font-weight: 900; margin-top: 3px; }}
  .kpi.pri .kv {{ color: #059669; }} .kpi.cau .kv {{ color: #D97706; }} .kpi.skp .kv {{ color: #DC2626; }}
  .toolbar {{ display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }}
  .tabs {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .tab {{ border: 1.5px solid #CBD5E1; background: #FFF; color: #334155; padding: 7px 14px; border-radius: 999px; font-size: 13px; font-weight: 800; cursor: pointer; }}
  .tab.active {{ background: #0F172A; color: #FFF; border-color: #0F172A; }}
  .btn {{ border: 1px solid #CBD5E1; background: #FFF; color: #0F172A; padding: 7px 14px; border-radius: 9px; font-size: 12.8px; font-weight: 800; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: 5px; }}
  .btn:hover {{ background: #F8FAFC; border-color: #94A3B8; }}
  .btn.blue {{ background: #1D4ED8; border-color: #1D4ED8; color: #FFF; }}
  .btn.green {{ background: #059669; border-color: #059669; color: #FFF; }}
  .card {{ background: #FFF; border: 1px solid #CBD5E1; border-radius: 16px; overflow: hidden; box-shadow: 0 10px 28px rgba(15,23,42,0.05); margin-bottom: 18px; }}
  table.pk {{ width: 100%; border-collapse: collapse; }}
  table.pk th {{ background: #F8FAFC; color: #475569; font-size: 12px; font-weight: 800; text-align: left; padding: 11px 14px; border-bottom: 1px solid #E2E8F0; white-space: nowrap; }}
  table.pk td {{ padding: 13px 14px; border-bottom: 1px solid #F1F5F9; vertical-align: top; font-size: 13px; }}
  table.pk tr:last-child td {{ border-bottom: none; }}
  table.pk tr:hover td {{ background: #F8FAFC; }}
  .rank {{ width: 32px; height: 32px; border-radius: 10px; display: inline-flex; align-items: center; justify-content: center; font-weight: 900; font-size: 14px; background: #E2E8F0; color: #334155; }}
  .rank.r1 {{ background: #FEF3C7; color: #B45309; }}
  .score-big {{ font-size: 22px; font-weight: 900; line-height: 1; }}
  .sc-priority {{ color: #059669; }} .sc-caution {{ color: #D97706; }} .sc-skip {{ color: #DC2626; }}
  .pill {{ display: inline-block; font-size: 11.5px; font-weight: 800; padding: 2px 9px; border-radius: 999px; margin-top: 4px; }}
  .p-priority {{ background: #ECFDF5; color: #047857; }} .p-caution {{ background: #FFFBEB; color: #B45309; }} .p-skip {{ background: #FEF2F2; color: #B91C1C; }}
  .dim-bars {{ display: flex; flex-direction: column; gap: 4px; min-width: 170px; }}
  .drow {{ display: flex; align-items: center; gap: 6px; font-size: 11.5px; }}
  .dname {{ width: 52px; color: #64748B; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .dtrack {{ flex: 1; height: 6px; background: #E2E8F0; border-radius: 999px; overflow: hidden; }}
  .dfill {{ height: 100%; background: #2563EB; }}
  .dval {{ width: 24px; text-align: right; font-weight: 700; color: #334155; }}
  .flag-chip {{ display: inline-block; font-size: 11.5px; font-weight: 800; padding: 2px 7px; border-radius: 6px; margin-right: 4px; }}
  .fh {{ background: #FEE2E2; color: #991B1B; }} .fm {{ background: #FEF3C7; color: #92400E; }} .fok {{ background: #ECFDF5; color: #047857; }}
  .reason {{ color: #475569; font-size: 12.2px; margin-top: 5px; line-height: 1.5; }}
  .intel {{ margin-top: 5px; font-size: 11.8px; color: #1E40AF; background: #EFF6FF; padding: 4px 8px; border-radius: 6px; }}
  .links {{ display: flex; gap: 6px; flex-wrap: wrap; }}
  .links a {{ font-size: 11.8px; font-weight: 800; padding: 4px 9px; border-radius: 7px; text-decoration: none; border: 1px solid #CBD5E1; color: #0F172A; background: #FFF; }}
  .links a.primary {{ background: #0F172A; color: #FFF; border-color: #0F172A; }}
  .links a:hover {{ filter: brightness(0.95); }}
</style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div>
        <h1>{html.escape(title)}</h1>
        <p>候选人：<strong>{html.escape(cand)}</strong> ｜ 已用统一五维评分与 7 项零编造门禁自动横向评估 <strong>{n_total} 个目标岗位</strong>，直给投递优先级与避坑决策</p>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <button class="btn green" onclick="exportCsv()">导出横向对比 CSV</button>
        <button class="btn blue" onclick="window.print()">打印决策清单</button>
      </div>
    </div>

    <div class="kpi-row">
      <div class="kpi"><div class="kl">本轮批量评估岗位总数</div><div class="kv">{n_total}</div></div>
      <div class="kpi pri"><div class="kl">🟢 优先死磕榜（≥4.0分·低雷）</div><div class="kv">{n_pri}</div></div>
      <div class="kpi cau"><div class="kl">🟡 摸底面聊榜（3.5–3.9分/含暗坑）</div><div class="kv">{n_cau}</div></div>
      <div class="kpi skp"><div class="kl">🔴 止损淘汰榜（<3.5分·劝退）</div><div class="kv">{n_skp}</div></div>
    </div>

    <div class="toolbar">
      <div class="tabs">
        <button class="tab active" onclick="setFilter('all', this)">全部岗位 ({n_total})</button>
        <button class="tab" onclick="setFilter('priority', this)">🟢 优先死磕 ({n_pri})</button>
        <button class="tab" onclick="setFilter('caution', this)">🟡 谨慎摸底 ({n_cau})</button>
        <button class="tab" onclick="setFilter('skip', this)">🔴 止损劝退 ({n_skp})</button>
      </div>
      <div style="font-size:12.5px;color:#64748B;font-weight:700;">排序：匹配总分降序 → 高危暗坑升序</div>
    </div>

    <div class="card">
      <table class="pk">
        <thead>
          <tr>
            <th>排名</th>
            <th>目标公司与岗位</th>
            <th>综合分 / 决策</th>
            <th>五维匹配拆解</th>
            <th>JD 暗坑与外部背调</th>
            <th>直达专属交付件</th>
          </tr>
        </thead>
        <tbody id="pkBody"></tbody>
      </table>
    </div>
  </div>
<script>
const JOBS = {jobs_json};
let FILTER = 'all';

function esc(s) {{ return String(s == null ? '' : s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }}

function setFilter(f, btn) {{
  FILTER = f;
  document.querySelectorAll('.tab').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  renderTable();
}}

function renderTable() {{
  const tbody = document.getElementById('pkBody');
  const list = FILTER === 'all' ? JOBS : JOBS.filter(j => j.tier === FILTER);
  tbody.innerHTML = list.map((j, idx) => {{
    const dims = (j.dimensions || []).map(d =>
      `<div class="drow"><span class="dname">${{esc(d.name.slice(0,4))}}</span><div class="dtrack"><div class="dfill" style="width:${{Math.min(100, d.score/5*100).toFixed(0)}}%"></div></div><span class="dval">${{d.score.toFixed(1)}}</span></div>`
    ).join('');
    const flagChips = (j.high_flags ? `<span class="flag-chip fh">高危 ${{j.high_flags}}</span>` : '') +
      (j.med_flags ? `<span class="flag-chip fm">需核实 ${{j.med_flags}}</span>` : '') +
      (!j.high_flags && !j.med_flags ? `<span class="flag-chip fok">低雷区</span>` : '');
    const links = [
      j.report_rel ? `<a class="primary" href="${{esc(j.report_rel)}}" target="_blank">作战看板</a>` : '',
      j.pdf_rel ? `<a href="${{esc(j.pdf_rel)}}" target="_blank">定制 PDF</a>` : '',
      j.docx_rel ? `<a href="${{esc(j.docx_rel)}}" target="_blank">Word</a>` : ''
    ].filter(Boolean).join('');
    return `<tr>
      <td><span class="rank ${{idx === 0 ? 'r1' : ''}}">#${{idx + 1}}</span></td>
      <td>
        <div style="font-weight:900;font-size:14px;">${{esc(j.company)}}</div>
        <div style="color:#1D4ED8;font-weight:700;font-size:12.8px;">${{esc(j.role)}}</div>
        <div class="reason">${{esc(j.reason)}}</div>
      </td>
      <td style="white-space:nowrap;">
        <div class="score-big sc-${{j.tier}}">${{j.score.toFixed(1)}}<span style="font-size:12px;color:#94A3B8;"> / 5.0</span></div>
        <span class="pill p-${{j.tier}}">${{esc(j.verdict)}}</span>
      </td>
      <td><div class="dim-bars">${{dims}}</div></td>
      <td style="max-width:260px;">
        <div>${{flagChips}}</div>
        <div class="reason">${{esc(j.top_flag)}}</div>
        ${{j.intel_summary ? `<div class="intel">🏢 背调：${{esc(j.intel_summary)}}</div>` : ''}}
      </td>
      <td><div class="links">${{links || '<span style="color:#94A3B8;">仅分析</span>'}}</div></td>
    </tr>`;
  }}).join('') || '<tr><td colspan="6" style="text-align:center;color:#64748B;padding:28px;">当前分组暂无岗位</td></tr>';
}}

function exportCsv() {{
  const hdr = ['排名','公司','岗位','总分','决策','高危暗坑','需核实暗坑','核心结论','外部背调'];
  const rows = JOBS.map((j, i) => [i+1, j.company, j.role, j.score, j.verdict, j.high_flags, j.med_flags, j.reason, j.intel_summary]);
  const escCsv = v => '"' + String(v ?? '').replace(/"/g, '""') + '"';
  const csv = '\\ufeff' + [hdr, ...rows].map(r => r.map(escCsv).join(',')).join('\\r\\n');
  const blob = new Blob([csv], {{ type: 'text/csv;charset=utf-8' }});
  const u = URL.createObjectURL(blob), a = document.createElement('a');
  a.href = u; a.download = 'batch_pk_ranking.csv'; document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(u);
}}

renderTable();
</script>
</body>
</html>"""


def main():
    setup_utf8_console()
    ap = argparse.ArgumentParser(description="扫描 output/ 下所有岗位分析报告，一键生成《多岗位横向 PK 决策总览看板》")
    ap.add_argument("root_dir", help="包含各岗位归档目录的根目录（如 output/）")
    ap.add_argument("--out", default=None, help="输出 HTML 路径（默认 <root_dir>/batch_pk_dashboard.html）")
    ap.add_argument("--title", default="多岗位批量横向 PK 决策总览看板", help="看板标题")
    args = ap.parse_args()

    jobs = collect_jobs(args.root_dir)
    if not jobs:
        print(f"[FAIL] 在 {args.root_dir} 下未找到任何 report_data.json", file=sys.stderr)
        sys.exit(1)

    out_html = args.out or os.path.join(args.root_dir, "batch_pk_dashboard.html")
    os.makedirs(os.path.dirname(os.path.abspath(out_html)), exist_ok=True)
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(render_batch_hub_html(jobs, title=args.title))
    print(f"[OK] 已汇总 {len(jobs)} 个岗位 -> {out_html}")


if __name__ == "__main__":
    main()
