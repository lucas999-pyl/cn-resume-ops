import argparse
import html
import json
import math
import os
import re
import sys


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""))


def safe_dict(v) -> dict:
    return v if isinstance(v, dict) else {}


def safe_list(v) -> list:
    return v if isinstance(v, list) else []


def safe_float(v, default=0.0, lo=0.0, hi=5.0) -> float:
    if v is None or isinstance(v, bool):
        return default
    if isinstance(v, (int, float)):
        val = float(v)
    else:
        m = re.search(r"-?\d+(?:\.\d+)?", str(v))
        val = float(m.group(0)) if m else default
    if not math.isfinite(val):
        return default
    return max(lo, min(hi, val))


def compute_weighted_score(dims: list, fallback: float) -> float:
    w_sum, sc_sum = 0.0, 0.0
    for d in dims:
        d = safe_dict(d)
        wm = re.search(r"\d+(?:\.\d+)?", str(d.get("weight") or ""))
        if wm:
            w = float(wm.group(0))
            w_sum += w
            sc_sum += w * safe_float(d.get("score"), 0.0)
    if w_sum > 0:
        return round(sc_sum / w_sum, 1)
    return round(fallback, 1)


def build_radar_svg(dims: list) -> str:
    """Build a crisp, zero-dependency inline SVG 5-dimension radar chart."""
    items = [safe_dict(d) for d in dims][:6]
    n = len(items)
    if n < 3:
        return ""
    cx, cy, r_max = 155, 145, 92
    rings = []
    for lv in (0.2, 0.4, 0.6, 0.8, 1.0):
        pts = []
        for i in range(n):
            ang = -math.pi / 2 + 2 * math.pi * i / n
            pts.append(f"{cx + r_max * lv * math.cos(ang):.1f},{cy + r_max * lv * math.sin(ang):.1f}")
        rings.append(f'<polygon points="{" ".join(pts)}" fill="none" stroke="#E2E8F0" stroke-width="1" />')

    axes = []
    data_pts = []
    dots = []
    labels = []
    for i, d in enumerate(items):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        ax = cx + r_max * math.cos(ang)
        ay = cy + r_max * math.sin(ang)
        axes.append(f'<line x1="{cx}" y1="{cy}" x2="{ax:.1f}" y2="{ay:.1f}" stroke="#E2E8F0" stroke-width="1" />')

        sc = safe_float(d.get("score"), 0.0)
        ratio = sc / 5.0
        px = cx + r_max * ratio * math.cos(ang)
        py = cy + r_max * ratio * math.sin(ang)
        data_pts.append(f"{px:.1f},{py:.1f}")
        dots.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="#1D4ED8" stroke="#FFFFFF" stroke-width="1.5" />')

        lx = cx + (r_max + 24) * math.cos(ang)
        ly = cy + (r_max + 20) * math.sin(ang)
        anchor = "middle"
        if math.cos(ang) > 0.25:
            anchor = "start"
        elif math.cos(ang) < -0.25:
            anchor = "end"
        short_name = re.sub(r"[/·\s]", "", str(d.get("name") or ""))[:4]
        labels.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" dominant-baseline="middle" '
            f'font-size="11.5" font-weight="700" fill="#334155">{esc(short_name)}</text>'
        )

    return (
        f'<svg viewBox="0 0 310 290" width="310" height="290" class="radar-svg" role="img" aria-label="五维匹配雷达图">'
        f'{"".join(rings)}{"".join(axes)}'
        f'<polygon points="{" ".join(data_pts)}" fill="rgba(37, 99, 235, 0.18)" stroke="#1D4ED8" stroke-width="2.2" />'
        f'{"".join(dots)}{"".join(labels)}'
        f'</svg>'
    )


def render_html(data: dict) -> str:
    meta = safe_dict(data.get("meta"))
    dims = safe_list(data.get("dimensions"))
    score = compute_weighted_score(dims, safe_float(data.get("overall_score"), 0.0))
    verdict = str(data.get("verdict") or "")
    verdict_cls = "good" if score >= 4.0 else ("warn" if score >= 3.5 else "bad")
    storage_key = f"cn_resume_ops_{meta.get('target_company', 'co')}_{meta.get('target_role', 'role')}"

    # 1. Dimensions + Radar SVG
    radar_svg = build_radar_svg(dims)
    dims_html = []
    for d in dims:
        d = safe_dict(d)
        sc = safe_float(d.get("score"), 0.0)
        pct = min(100.0, max(0.0, sc / 5.0 * 100.0))
        dims_html.append(f"""
        <div class="dim-row">
          <div class="dim-head">
            <span class="dim-name">{esc(d.get('name'))} <small>({esc(d.get('weight'))})</small></span>
            <span class="dim-score">{sc:.1f} / 5.0</span>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:{pct:.1f}%"></div></div>
          <div class="dim-comment">{esc(d.get('comment'))}</div>
        </div>""")

    # 1.5 Optional JD Keyword Coverage Map (3-second ATS alignment transparency)
    kw_map = safe_dict(data.get("jd_keyword_map"))
    kw_matched = [str(x).strip() for x in safe_list(kw_map.get("matched")) if str(x or "").strip()]
    kw_high = [str(x).strip() for x in safe_list(kw_map.get("highlighted")) if str(x or "").strip()]
    kw_miss = [str(x).strip() for x in safe_list(kw_map.get("missing_unfabricated")) if str(x or "").strip()]
    kw_block = ""
    if kw_matched or kw_high or kw_miss:
        def _chips(items, cls):
            return "".join(f'<span class="kw-chip {cls}">{esc(x)}</span>' for x in items) or '<span class="kw-none">无</span>'
        kw_block = f"""
  <div class="card">
    <h2>JD 核心要求命中对照表（ATS 关键词与零编造边界）</h2>
    <div class="kw-grid">
      <div class="kw-row"><span class="kw-lbl kw-ok">✓ 原简历已硬命中</span><div class="kw-list">{_chips(kw_matched, 'kw-ok')}</div></div>
      <div class="kw-row"><span class="kw-lbl kw-hi">↑ 已帮你显性化前置</span><div class="kw-list">{_chips(kw_high, 'kw-hi')}</div></div>
      <div class="kw-row"><span class="kw-lbl kw-no">✕ 真实缺失（未编造）</span><div class="kw-list">{_chips(kw_miss, 'kw-no')}</div></div>
    </div>
  </div>"""

    # 2. Red flags (with ask_stage + checkable prep checkbox)
    flags = safe_list(data.get("red_flags"))
    if flags:
        flags_html = []
        for idx, f in enumerate(flags):
            f = safe_dict(f)
            lvl = str(f.get("level") or "medium").lower()
            if lvl not in ("high", "medium", "info"):
                lvl = "medium"
            lvl_label = {"high": "高风险", "medium": "需核实", "info": "提示"}[lvl]
            stage = esc(f.get("ask_stage") or "HR面/谈薪环节")
            flags_html.append(f"""
            <div class="flag-card flag-{lvl}">
              <div class="flag-top">
                <label class="prep-chk no-print"><input type="checkbox" data-chk="flag-{idx}" /><span>已备反问</span></label>
                <span class="flag-badge">{lvl_label}</span>
                <span class="stage-badge">建议提问轮次：{stage}</span>
                <span class="flag-quote">原文：「{esc(f.get('quote'))}」</span>
              </div>
              <div class="flag-risk"><strong>潜台词 / 风险：</strong>{esc(f.get('risk'))}</div>
              <div class="flag-q"><strong>高情商反问话术：</strong>{esc(f.get('verify_question'))}</div>
            </div>""")
        flags_block = "".join(flags_html)
    else:
        flags_block = '<div class="empty-ok">✓ 未在 JD 原文中发现明显的 996、外包壳或薪资陷阱隐语。</div>'

    # 2.5 External Company Intel (optional, populated by local Agent web search)
    intel = safe_dict(data.get("company_intel"))
    intel_block = ""
    if intel and (intel.get("summary") or safe_list(intel.get("signals"))):
        sig_rows = []
        for s in safe_list(intel.get("signals")):
            s = safe_dict(s)
            st = str(s.get("type") or "warning").lower()
            if st not in ("positive", "warning", "risk"):
                st = "warning"
            st_lbl = {"positive": "正面信号", "warning": "需核实", "risk": "外部风险"}[st]
            src_txt = esc(s.get("source") or "公开信息")
            det_txt = esc(s.get("detail") or "")
            url_raw = str(s.get("url") or "").strip()
            url_html = (
                f' <a href="{esc(url_raw)}" target="_blank" rel="noopener" style="color:#1D4ED8;font-size:12px;">[来源]</a>'
                if url_raw.startswith(("http://", "https://"))
                else ""
            )
            sig_rows.append(
                f'<div class="flag-card flag-{"high" if st == "risk" else ("info" if st == "positive" else "medium")}">'
                f'<div class="flag-top"><span class="flag-badge">{st_lbl}</span><span class="stage-badge">{src_txt}</span></div>'
                f'<div class="flag-risk">{det_txt}{url_html}</div></div>'
            )
        chk_items = "".join(f"<li>{esc(x)}</li>" for x in safe_list(intel.get("verify_checklist")) if str(x or "").strip())
        chk_html = f'<ul class="gap-list" style="margin-top:8px;">{chk_items}</ul>' if chk_items else ""
        sum_txt = esc(intel.get("summary") or "")
        sum_html = f'<div class="verdict-reason" style="margin:0 0 10px;">{sum_txt}</div>' if sum_txt else ""
        intel_block = f"""
  <div class="card">
    <h2>🏢 目标公司外部公开背调与舆情雷达</h2>
    {sum_html}
    {"".join(sig_rows)}
    {chk_html}
  </div>"""

    # 2.6 Salary & Offer Reality Audit (v4.0 — concrete base math + labor law + bottom line)
    sal = safe_dict(data.get("salary_and_offer_audit"))
    salary_block = ""
    if sal and any(sal.get(k) for k in ("claimed_range", "estimated_fixed_base", "offer_bottom_line", "labor_law_alert")):
        sal_rows = []
        for k_lbl, k_key, accent_cls in (
            ("JD 标称薪资", "claimed_range", ""),
            ("真实固定底薪穿透测算", "estimated_fixed_base", "sal-hi"),
            ("隐性缩水与社保/年终风险", "hidden_deductions", ""),
            ("劳动法 / 试用期合规提醒", "labor_law_alert", "sal-warn"),
            ("接 Offer 决策底线", "offer_bottom_line", "sal-ok"),
        ):
            val = str(sal.get(k_key) or "").strip()
            if val:
                sal_rows.append(
                    f'<div class="sal-row {accent_cls}"><span class="sal-k">{k_lbl}</span><span class="sal-v">{esc(val)}</span></div>'
                )
        salary_block = f"""
  <div class="card">
    <h2>💰 真实薪资穿透测算与接 Offer 底线</h2>
    <div class="sal-grid">{"".join(sal_rows)}</div>
  </div>"""

    # 2.7 Raw Resume Sanity & Plausibility Checks (v4.0)
    san_list = safe_list(data.get("sanity_checks"))
    sanity_block = ""
    if san_list:
        san_rows = []
        for it in san_list:
            it = safe_dict(it)
            lv = str(it.get("level") or "medium").lower()
            if lv not in ("high", "medium", "info"):
                lv = "medium"
            lv_lbl = {"high": "硬伤/必改", "medium": "建议核实", "info": "提示"}[lv]
            san_rows.append(
                f'<div class="flag-card flag-{lv}">'
                f'<div class="flag-top"><span class="flag-badge">{lv_lbl}</span><span class="stage-badge">{esc(it.get("category") or "常识体检")}</span></div>'
                f'<div class="flag-risk"><strong>发现问题：</strong>{esc(it.get("issue"))}</div>'
                f'<div class="flag-q"><strong>修正建议：</strong>{esc(it.get("fix"))}</div></div>'
            )
        sanity_block = f"""
  <div class="card">
    <h2>🩺 原简历硬伤与逻辑常识自检（防背调/一面翻车）</h2>
    {"".join(san_rows)}
  </div>"""

    # 2.8 High-Win-Rate Career Pivots (v4.0 — concrete alternative tracks + search keywords)
    piv_list = safe_list(data.get("career_pivots"))
    pivots_block = ""
    if piv_list:
        piv_cards = []
        for pv in piv_list:
            pv = safe_dict(pv)
            titles = [str(x).strip() for x in safe_list(pv.get("target_titles")) if str(x or "").strip()]
            kws = [str(x).strip() for x in safe_list(pv.get("search_keywords")) if str(x or "").strip()]
            t_chips = "".join(f'<span class="kw-chip kw-ok">{esc(x)}</span>' for x in titles)
            k_chips = "".join(f'<span class="kw-chip kw-hi">{esc(x)}</span>' for x in kws)
            t_line = f'<div class="kw-list" style="margin-bottom:5px;"><strong style="font-size:12px;color:#475569;">推荐岗位：</strong>{t_chips}</div>' if t_chips else ""
            k_line = f'<div class="kw-list"><strong style="font-size:12px;color:#475569;">BOSS/官网搜索词：</strong>{k_chips}</div>' if k_chips else ""
            piv_cards.append(
                f'<div class="diff-card">'
                f'<div class="diff-sec">🧭 {esc(pv.get("direction"))}</div>'
                f'<div style="font-size:13px;color:#334155;margin-bottom:7px;">{esc(pv.get("why_fit"))}</div>'
                f'{t_line}{k_line}</div>'
            )
        pivots_block = f"""
  <div class="card">
    <h2>🧭 高胜率替代赛道与求职检索导航</h2>
    {"".join(piv_cards)}
  </div>"""

    # 3.5 Evidence Recall Prompts (v4.0 — mine real forgotten facts without fabrication)
    ev_list = safe_list(data.get("evidence_prompts"))
    evidence_block = ""
    if ev_list:
        ev_rows = []
        for ev in ev_list:
            ev = safe_dict(ev)
            ev_rows.append(
                f'<div class="flag-card flag-info">'
                f'<div class="flag-top"><span class="flag-badge">深挖真实干货</span><span class="stage-badge">对应原经历：{esc(ev.get("target_bullet"))}</span></div>'
                f'<div class="flag-risk"><strong>回忆追问：</strong>{esc(ev.get("recall_question"))}</div>'
                f'<div class="flag-q"><strong>补齐后的提分价值：</strong>{esc(ev.get("impact_if_true"))}</div></div>'
            )
        evidence_block = f"""
  <div class="card">
    <h2>🔍 真实经历干货深挖追问（回忆起真实数据即可增量写入，零编造提分）</h2>
    {"".join(ev_rows)}
  </div>"""

    # 3. Gaps
    gaps = safe_list(data.get("gaps_and_placeholders"))
    if gaps:
        gaps_block = '<ul class="gap-list">' + "".join(
            f'<li><strong>{esc(safe_dict(g).get("gap"))}</strong>：{esc(safe_dict(g).get("action"))}</li>'
            for g in gaps
        ) + "</ul>"
    else:
        gaps_block = '<div class="empty-ok">✓ 当前简历经历与目标 JD 无明显硬性短板。</div>'

    # 4. Diffs
    diffs_html = []
    for df in safe_list(data.get("diff_highlights")):
        df = safe_dict(df)
        diffs_html.append(f"""
        <div class="diff-card">
          <div class="diff-sec">{esc(df.get('section'))}</div>
          <div class="diff-grid">
            <div class="diff-before"><div class="dl">改前（原简历）</div><p>{esc(df.get('before'))}</p></div>
            <div class="diff-after"><div class="dl">改后（靶向重构 · 严守零编造）</div><p>{esc(df.get('after'))}</p></div>
          </div>
          <div class="diff-why">改动逻辑：{esc(df.get('why'))}</div>
        </div>""")

    # 5. BOSS / Multi-channel outreach messages + extra scripts
    boss_html = []
    outreach_list = safe_list(data.get("outreach_messages"))
    for idx, bm in enumerate(safe_list(data.get("boss_messages"))):
        bm = safe_dict(bm)
        msg_txt = str(bm.get("message") or "")
        boss_html.append(f"""
        <div class="boss-card">
          <div class="boss-head">
            <span class="boss-style">{esc(bm.get('style'))}</span>
            <span class="boss-len">{len(msg_txt)} 字</span>
            <button class="copy-btn no-print" data-orig="一键复制" onclick="copyMsg('boss-msg-{idx}', this)">一键复制</button>
          </div>
          <p class="boss-text" id="boss-msg-{idx}">{esc(msg_txt)}</p>
        </div>""")

    for idx, om in enumerate(outreach_list):
        om = safe_dict(om)
        chan = str(om.get("channel") or "多渠道")
        style = str(om.get("style") or "")
        tag_label = f"{chan} · {style}" if style else chan
        msg_txt = str(om.get("message") or "")
        boss_html.append(f"""
        <div class="boss-card">
          <div class="boss-head">
            <span class="boss-style">{esc(tag_label)}</span>
            <span class="boss-len">{len(msg_txt)} 字</span>
            <button class="copy-btn no-print" data-orig="一键复制" onclick="copyMsg('outreach-msg-{idx}', this)">一键复制</button>
          </div>
          <p class="boss-text" id="outreach-msg-{idx}">{esc(msg_txt)}</p>
        </div>""")

    for idx, ex in enumerate(safe_list(data.get("extra_scripts"))):
        ex = safe_dict(ex)
        msg_txt = str(ex.get("message") or "")
        boss_html.append(f"""
        <div class="boss-card boss-extra">
          <div class="boss-head">
            <span class="boss-style extra-tag">{esc(ex.get('scene'))}</span>
            <span class="boss-len">{len(msg_txt)} 字</span>
            <button class="copy-btn no-print" data-orig="一键复制" onclick="copyMsg('extra-msg-{idx}', this)">一键复制</button>
          </div>
          <p class="boss-text" id="extra-msg-{idx}">{esc(msg_txt)}</p>
        </div>""")
    outreach_title = "五、多渠道求职与沟通话术包（一键复制）" if outreach_list else "五、BOSS直聘全链路话术包（一键复制）"

    # 6. Interview Q&A (with follow_up + red_line + prep checkbox)
    qa_html = []
    for idx, qa in enumerate(safe_list(data.get("interview_qa")), 1):
        qa = safe_dict(qa)
        follow = f'<div class="qa-follow"><strong>面试官二连追问：</strong>{esc(qa.get("follow_up"))}</div>' if qa.get("follow_up") else ""
        red_line = f'<div class="qa-redline"><strong>防穿帮红线：</strong>{esc(qa.get("red_line"))}</div>' if qa.get("red_line") else ""
        qa_html.append(f"""
        <details class="qa-card" {'open' if idx == 1 else ''}>
          <summary>
            <span class="qa-num">Q{idx}</span>
            <span class="qa-qtext">{esc(qa.get('question'))}</span>
            <label class="prep-chk no-print" onclick="event.stopPropagation();"><input type="checkbox" data-chk="qa-{idx}" /><span>已掌握</span></label>
          </summary>
          <div class="qa-body">
            <div class="qa-trap"><strong>面试官真实意图 / 陷阱：</strong>{esc(qa.get('trap'))}</div>
            <div class="qa-star"><strong>STAR 高分应答框架：</strong>{esc(qa.get('star_outline'))}</div>
            {follow}
            {red_line}
          </div>
        </details>""")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>求职作战看板 · {esc(meta.get('target_company'))} - {esc(meta.get('target_role'))}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", "Noto Sans SC", -apple-system, sans-serif;
    background: #F8FAFC; color: #0F172A; line-height: 1.65; padding: 24px 16px 64px;
  }}
  .wrap {{ max-width: 960px; margin: 0 auto; display: flex; flex-direction: column; gap: 20px; }}
  .toolbar {{
    display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
    background: #0F172A; color: #F8FAFC; padding: 12px 20px; border-radius: 14px;
  }}
  .prog-info {{ font-size: 13.5px; font-weight: 700; display: flex; align-items: center; gap: 12px; }}
  .prog-bar {{ width: 140px; height: 8px; background: rgba(255,255,255,0.18); border-radius: 999px; overflow: hidden; }}
  .prog-fill {{ height: 100%; width: 0%; background: #34D399; transition: width 0.2s; }}
  .tb-btns {{ display: flex; gap: 8px; }}
  .tb-btn {{
    border: 1px solid rgba(255,255,255,0.22); background: rgba(255,255,255,0.08); color: #FFF;
    padding: 6px 12px; border-radius: 8px; font-size: 12.5px; font-weight: 700; cursor: pointer;
  }}
  .tb-btn:hover {{ background: #2563EB; border-color: #2563EB; }}
  .card {{
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 16px;
    padding: 24px 28px; box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
  }}
  .hero {{ display: flex; justify-content: space-between; align-items: center; gap: 20px; flex-wrap: wrap; }}
  .hero h1 {{ font-size: 22px; font-weight: 800; color: #0F172A; }}
  .hero .sub {{ color: #64748B; font-size: 14px; margin-top: 4px; }}
  .score-box {{ text-align: right; }}
  .score-num {{ font-size: 40px; font-weight: 900; line-height: 1; }}
  .score-box.good .score-num {{ color: #059669; }}
  .score-box.warn .score-num {{ color: #D97706; }}
  .score-box.bad .score-num {{ color: #DC2626; }}
  .verdict-pill {{ display: inline-block; margin-top: 6px; padding: 4px 12px; border-radius: 999px; font-size: 13px; font-weight: 700; }}
  .good .verdict-pill {{ background: #ECFDF5; color: #047857; }}
  .warn .verdict-pill {{ background: #FFFBEB; color: #B45309; }}
  .bad .verdict-pill {{ background: #FEF2F2; color: #B91C1C; }}
  .verdict-reason {{ margin-top: 16px; padding: 12px 16px; background: #F1F5F9; border-radius: 10px; font-size: 15px; font-weight: 600; color: #1E293B; }}
  h2 {{ font-size: 17px; font-weight: 800; margin-bottom: 14px; color: #0F172A; }}
  .dim-layout {{ display: grid; grid-template-columns: 310px 1fr; gap: 24px; align-items: center; }}
  @media (max-width: 780px) {{ .dim-layout {{ grid-template-columns: 1fr; }} .radar-wrap {{ text-align: center; }} }}
  .dim-row {{ margin-bottom: 13px; }}
  .dim-row:last-child {{ margin-bottom: 0; }}
  .dim-head {{ display: flex; justify-content: space-between; font-size: 14px; font-weight: 700; margin-bottom: 5px; }}
  .dim-head small {{ color: #64748B; font-weight: 500; }}
  .dim-score {{ color: #1D4ED8; }}
  .bar-track {{ height: 8px; background: #E2E8F0; border-radius: 999px; overflow: hidden; }}
  .bar-fill {{ height: 100%; background: linear-gradient(90deg, #2563EB, #0EA5E9); border-radius: 999px; }}
  .dim-comment {{ font-size: 13px; color: #475569; margin-top: 4px; }}
  .kw-grid {{ display: flex; flex-direction: column; gap: 10px; }}
  .kw-row {{ display: flex; align-items: flex-start; gap: 12px; flex-wrap: wrap; }}
  .kw-lbl {{ font-size: 12px; font-weight: 800; padding: 3px 10px; border-radius: 7px; white-space: nowrap; min-width: 146px; text-align: center; }}
  .kw-list {{ display: flex; flex-wrap: wrap; gap: 6px; flex: 1; }}
  .kw-chip {{ font-size: 12.5px; font-weight: 700; padding: 3px 10px; border-radius: 999px; }}
  .kw-ok {{ background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }}
  .kw-hi {{ background: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; }}
  .kw-no {{ background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; }}
  .kw-none {{ font-size: 12.5px; color: #94A3B8; padding: 3px 0; }}
  .flag-card {{ border-radius: 12px; padding: 14px 16px; margin-bottom: 12px; border: 1px solid #E2E8F0; }}
  .flag-card:last-child {{ margin-bottom: 0; }}
  .flag-high {{ background: #FEF2F2; border-color: #FECACA; }}
  .flag-medium {{ background: #FFFBEB; border-color: #FDE68A; }}
  .flag-info {{ background: #EFF6FF; border-color: #BFDBFE; }}
  .flag-top {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 6px; }}
  .flag-badge {{ font-size: 12px; font-weight: 800; padding: 2px 8px; border-radius: 6px; background: #0F172A; color: #FFF; }}
  .flag-high .flag-badge {{ background: #DC2626; }}
  .flag-medium .flag-badge {{ background: #D97706; }}
  .stage-badge {{ font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 6px; background: #FFFFFF; color: #334155; border: 1px solid #CBD5E1; }}
  .flag-quote {{ font-size: 13px; font-weight: 700; color: #1E293B; }}
  .flag-risk, .flag-q {{ font-size: 13.5px; color: #334155; margin-top: 4px; }}
  .prep-chk {{ display: inline-flex; align-items: center; gap: 5px; font-size: 12px; font-weight: 700; color: #475569; cursor: pointer; background: #FFF; padding: 2px 8px; border-radius: 6px; border: 1px solid #CBD5E1; }}
  .empty-ok {{ padding: 12px 16px; background: #ECFDF5; color: #047857; border-radius: 10px; font-weight: 600; }}
  .sal-grid {{ display: flex; flex-direction: column; gap: 7px; }}
  .sal-row {{ display: flex; gap: 12px; align-items: baseline; padding: 8px 12px; border-radius: 9px; background: #F8FAFC; border: 1px solid #E2E8F0; font-size: 13.2px; }}
  .sal-k {{ min-width: 155px; font-weight: 800; color: #475569; flex-shrink: 0; }}
  .sal-v {{ color: #0F172A; font-weight: 600; }}
  .sal-row.sal-hi {{ background: #EFF6FF; border-color: #BFDBFE; }}
  .sal-row.sal-warn {{ background: #FEF2F2; border-color: #FECACA; }}
  .sal-row.sal-ok {{ background: #ECFDF5; border-color: #A7F3D0; }}
  .gap-list {{ padding-left: 20px; display: flex; flex-direction: column; gap: 8px; font-size: 14px; color: #334155; }}
  .diff-card {{ border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px 16px; margin-bottom: 12px; }}
  .diff-sec {{ font-size: 13px; font-weight: 800; color: #1D4ED8; margin-bottom: 8px; }}
  .diff-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
  @media (max-width: 700px) {{ .diff-grid {{ grid-template-columns: 1fr; }} }}
  .diff-before {{ background: #FEF2F2; padding: 10px 12px; border-radius: 8px; font-size: 13.5px; }}
  .diff-after {{ background: #ECFDF5; padding: 10px 12px; border-radius: 8px; font-size: 13.5px; }}
  .dl {{ font-size: 12px; font-weight: 800; color: #475569; margin-bottom: 4px; }}
  .diff-why {{ margin-top: 8px; font-size: 13px; color: #475569; }}
  .boss-card {{ border: 1px solid #E2E8F0; border-radius: 12px; padding: 14px 16px; margin-bottom: 12px; background: #F8FAFC; }}
  .boss-extra {{ background: #F0FDF4; border-color: #BBF7D0; }}
  .boss-head {{ display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }}
  .boss-style {{ font-size: 13px; font-weight: 800; color: #1D4ED8; background: #EFF6FF; padding: 3px 10px; border-radius: 6px; }}
  .extra-tag {{ color: #047857; background: #DCFCE7; }}
  .boss-len {{ font-size: 12px; color: #64748B; margin-right: auto; }}
  .copy-btn {{ border: none; background: #0F172A; color: #FFF; padding: 5px 12px; border-radius: 7px; font-size: 12.5px; font-weight: 700; cursor: pointer; }}
  .copy-btn:hover {{ background: #1D4ED8; }}
  .boss-text {{ font-size: 14.5px; color: #0F172A; }}
  .qa-card {{ border: 1px solid #E2E8F0; border-radius: 12px; padding: 12px 16px; margin-bottom: 10px; }}
  .qa-card summary {{ cursor: pointer; font-weight: 700; font-size: 14.5px; color: #0F172A; list-style: none; display: flex; align-items: center; gap: 8px; }}
  .qa-qtext {{ flex: 1; }}
  .qa-num {{ display: inline-block; background: #1D4ED8; color: #FFF; font-size: 12px; padding: 1px 7px; border-radius: 5px; flex-shrink: 0; }}
  .qa-body {{ margin-top: 10px; padding-top: 10px; border-top: 1px dashed #E2E8F0; font-size: 13.5px; color: #334155; display: flex; flex-direction: column; gap: 6px; }}
  .qa-follow {{ background: #EFF6FF; padding: 8px 10px; border-radius: 8px; color: #1E3A8A; }}
  .qa-redline {{ background: #FEF2F2; padding: 8px 10px; border-radius: 8px; color: #991B1B; }}
  @media print {{
    body {{ background: #FFF; padding: 0; }}
    .no-print {{ display: none !important; }}
    .card {{ box-shadow: none; break-inside: avoid; border: 1px solid #CBD5E1; margin-bottom: 12px; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <div class="toolbar no-print">
    <div class="prog-info">
      <span id="progText">面试备战进度：0 / 0</span>
      <div class="prog-bar"><div class="prog-fill" id="progFill"></div></div>
    </div>
    <div class="tb-btns">
      <button class="tb-btn" onclick="toggleAllQA(true)">展开全部面试题</button>
      <button class="tb-btn" onclick="toggleAllQA(false)">收起全部</button>
      <button class="tb-btn" onclick="printStudySheet()">打印 / 导出背题 PDF</button>
    </div>
  </div>

  <div class="card">
    <div class="hero">
      <div>
        <h1>求职作战看板 · {esc(meta.get('target_company'))}</h1>
        <div class="sub">候选人：{esc(meta.get('candidate_name'))} ｜ 目标岗位：{esc(meta.get('target_role'))} ｜ 生成时间：{esc(meta.get('generated_at'))}</div>
      </div>
      <div class="score-box {verdict_cls}">
        <div class="score-num">{score:.1f}<span style="font-size:18px;color:#94A3B8;"> / 5.0</span></div>
        <div class="verdict-pill">{esc(verdict)}</div>
      </div>
    </div>
    <div class="verdict-reason">{esc(data.get('verdict_reason'))}</div>
  </div>

  <div class="card">
    <h2>一、五维匹配度雷达拆解</h2>
    <div class="dim-layout">
      <div class="radar-wrap">{radar_svg}</div>
      <div>{''.join(dims_html)}</div>
    </div>
  </div>
{kw_block}
  <div class="card">
    <h2>二、国内 JD 暗坑排雷雷达（附提问轮次）</h2>
    {flags_block}
  </div>
  {salary_block}
  {intel_block}
  {sanity_block}
  {pivots_block}

  <div class="card">
    <h2>三、简历核心短板与待补强数据（严守零编造）</h2>
    {gaps_block}
  </div>
  {evidence_block}

  <div class="card">
    <h2>四、简历改写前后对比（Diff）</h2>
    {''.join(diffs_html)}
  </div>

  <div class="card">
    <h2>{outreach_title}</h2>
    {''.join(boss_html)}
  </div>

  <div class="card">
    <h2>六、针对短板的 5 道面试拷打题（含二连追问与防穿帮红线）</h2>
    {''.join(qa_html)}
  </div>
</div>
<script>
const STORE_KEY = {json.dumps(storage_key, ensure_ascii=False)};

function copyMsg(id, btn) {{
  const el = document.getElementById(id);
  const txt = el ? el.innerText : '';
  const orig = btn.dataset.orig || '一键复制';
  const ok = () => {{
    btn.innerText = '✓ 已复制';
    clearTimeout(btn._tmr);
    btn._tmr = setTimeout(() => btn.innerText = orig, 1500);
  }};
  const fallback = () => {{
    const ta = document.createElement('textarea');
    ta.value = txt; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try {{
      if (document.execCommand('copy')) ok();
      else alert('浏览器限制了自动复制，请手动选中文字 Ctrl+C 复制');
    }} finally {{ document.body.removeChild(ta); }}
  }};
  if (navigator.clipboard && window.isSecureContext) {{
    navigator.clipboard.writeText(txt).then(ok).catch(fallback);
  }} else {{ fallback(); }}
}}

function toggleAllQA(open) {{
  document.querySelectorAll('details.qa-card').forEach(d => d.open = open);
}}

function printStudySheet() {{
  toggleAllQA(true);
  setTimeout(() => window.print(), 80);
}}

(function initChecklist() {{
  const boxes = Array.from(document.querySelectorAll('input[data-chk]'));
  let saved = {{}};
  try {{ saved = JSON.parse(localStorage.getItem(STORE_KEY) || '{{}}'); }} catch (e) {{}}
  const refresh = () => {{
    const done = boxes.filter(b => b.checked).length;
    const total = boxes.length;
    document.getElementById('progText').textContent = `面试备战进度：${{done}} / ${{total}}`;
    document.getElementById('progFill').style.width = total ? (done / total * 100).toFixed(0) + '%' : '0%';
  }};
  boxes.forEach(b => {{
    b.checked = !!saved[b.dataset.chk];
    b.addEventListener('change', () => {{
      saved[b.dataset.chk] = b.checked;
      try {{ localStorage.setItem(STORE_KEY, JSON.stringify(saved)); }} catch (e) {{}}
      refresh();
    }});
  }});
  refresh();
}})();
</script>
</body>
</html>"""


def md_quote(text: str) -> str:
    return "\n".join("> " + line for line in str(text or "").splitlines())


def render_md(data: dict) -> str:
    meta = safe_dict(data.get("meta"))
    dims = safe_list(data.get("dimensions"))
    score = compute_weighted_score(dims, safe_float(data.get("overall_score"), 0.0))
    lines = [
        f"# 求职作战报告：{meta.get('target_company', '')} - {meta.get('target_role', '')}",
        f"- 候选人：{meta.get('candidate_name', '')} | 综合评分：**{score:.1f} / 5.0** | 结论：**{data.get('verdict', '')}**",
        f"- 核心判断：{data.get('verdict_reason', '')}\n",
        "## 一、五维匹配度拆解",
    ]
    for d in dims:
        d = safe_dict(d)
        lines.append(f"- **{d.get('name', '')}**（{d.get('weight', '')}）：`{safe_float(d.get('score')):.1f}/5.0` — {d.get('comment', '')}")
    intel = safe_dict(data.get("company_intel"))
    if intel and (intel.get("summary") or safe_list(intel.get("signals"))):
        lines.append("\n## 目标公司外部背调与舆情雷达")
        if intel.get("summary"):
            lines.append(f"- **综合结论**：{intel.get('summary')}")
        for s in safe_list(intel.get("signals")):
            s = safe_dict(s)
            lines.append(f"- [{s.get('type', 'info')}]（{s.get('source', '公开信息')}）{s.get('detail', '')}")

    kw_map = safe_dict(data.get("jd_keyword_map"))
    if kw_map:
        km = [str(x).strip() for x in safe_list(kw_map.get("matched")) if str(x or "").strip()]
        kh = [str(x).strip() for x in safe_list(kw_map.get("highlighted")) if str(x or "").strip()]
        kn = [str(x).strip() for x in safe_list(kw_map.get("missing_unfabricated")) if str(x or "").strip()]
        if km or kh or kn:
            lines.append("\n### JD 核心要求命中对照")
            if km:
                lines.append(f"- **✓ 已硬命中**：{'、'.join(km)}")
            if kh:
                lines.append(f"- **↑ 已显性化前置**：{'、'.join(kh)}")
            if kn:
                lines.append(f"- **✕ 真实缺失（严守零编造未写入）**：{'、'.join(kn)}")

    lines.append("\n## 二、国内 JD 暗坑排雷（含建议提问轮次）")
    flags = safe_list(data.get("red_flags"))
    if flags:
        for f in flags:
            f = safe_dict(f)
            lvl = str(f.get("level") or "medium").upper()
            lines.append(
                f"- **[{lvl} · 建议提问轮次：{f.get('ask_stage', 'HR面/谈薪环节')}]** 原文「{f.get('quote', '')}」\n"
                f"  - 风险：{f.get('risk', '')}\n"
                f"  - 高情商反问话术：{f.get('verify_question', '')}"
            )
    else:
        lines.append("- 未在 JD 原文中发现明显暗坑隐语。")

    lines.append("\n## 三、简历短板与待补强数据")
    for g in safe_list(data.get("gaps_and_placeholders")):
        g = safe_dict(g)
        lines.append(f"- **{g.get('gap', '')}**：{g.get('action', '')}")

    lines.append("\n## 四、简历改写前后对比（Diff）")
    for df in safe_list(data.get("diff_highlights")):
        df = safe_dict(df)
        lines.append(
            f"- **{df.get('section', '')}**\n"
            f"  - 改前：{df.get('before', '')}\n"
            f"  - 改后：{df.get('after', '')}\n"
            f"  - 逻辑：{df.get('why', '')}"
        )

    outreach_md = safe_list(data.get("outreach_messages"))
    lines.append("\n## 五、多渠道求职与沟通话术包" if outreach_md else "\n## 五、BOSS直聘全链路话术包")
    for bm in safe_list(data.get("boss_messages")):
        bm = safe_dict(bm)
        msg = str(bm.get("message") or "")
        lines.append(f"### {bm.get('style', '')}（{len(msg)}字）\n{md_quote(msg)}\n")
    for om in outreach_md:
        om = safe_dict(om)
        msg = str(om.get("message") or "")
        chan = om.get("channel", "多渠道")
        st = om.get("style", "")
        lines.append(f"### {chan} · {st}（{len(msg)}字）\n{md_quote(msg)}\n")
    for ex in safe_list(data.get("extra_scripts")):
        ex = safe_dict(ex)
        msg = str(ex.get("message") or "")
        lines.append(f"### {ex.get('scene', '')}（{len(msg)}字）\n{md_quote(msg)}\n")

    lines.append("## 六、5 道针对性面试拷打题（含二连追问与防穿帮红线）")
    for idx, qa in enumerate(safe_list(data.get("interview_qa")), 1):
        qa = safe_dict(qa)
        lines.append(f"### Q{idx}. {qa.get('question', '')}")
        lines.append(f"- **真实意图**：{qa.get('trap', '')}")
        lines.append(f"- **STAR 框架**：{qa.get('star_outline', '')}")
        if qa.get("follow_up"):
            lines.append(f"- **面试官二连追问**：{qa.get('follow_up')}")
        if qa.get("red_line"):
            lines.append(f"- **防穿帮红线**：{qa.get('red_line')}")
        lines.append("")

    return "\n".join(lines)


def main():
    setup_utf8_console()
    ap = argparse.ArgumentParser(description="渲染交互式求职作战看板 HTML + Markdown 报告")
    ap.add_argument("json_path", help="report_data.json 路径")
    ap.add_argument("--html", required=True, help="输出 HTML 路径")
    ap.add_argument("--md", required=True, help="输出 Markdown 路径")
    args = ap.parse_args()

    with open(args.json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("report_data.json 根节点必须是 JSON 对象")

    os.makedirs(os.path.dirname(os.path.abspath(args.html)), exist_ok=True)
    os.makedirs(os.path.dirname(os.path.abspath(args.md)), exist_ok=True)
    with open(args.html, "w", encoding="utf-8") as f:
        f.write(render_html(data))
    with open(args.md, "w", encoding="utf-8") as f:
        f.write(render_md(data))
    print(f"OK: rendered report -> {args.html} & {args.md}")


if __name__ == "__main__":
    main()
