import argparse
import json
import os
import re
import sys

import fitz  # PyMuPDF


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def analyze_pdf_ats(pdf_path: str) -> dict:
    """Inspect a PDF from an ATS machine parser's perspective (text extraction, reading order,
    image-only traps, column interleaving, contact extractability, and page overflow)."""
    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"PDF 不存在: {pdf_path}")

    issues = []
    score = 100
    pages_preview = []

    with fitz.open(pdf_path) as doc:
        page_count = len(doc)
        file_kb = round(os.path.getsize(pdf_path) / 1024.0, 1)
        all_text_parts = []
        total_blocks = 0
        two_col_suspicious_pages = 0
        image_only_pages = 0
        garbled_lines = 0
        last_page_ratio = 1.0

        for idx, page in enumerate(doc):
            txt = (page.get_text("text") or "").strip()
            all_text_parts.append(txt)
            pages_preview.append(txt[:600])
            blocks = [b for b in page.get_text("blocks") if b[6] == 0 and str(b[4]).strip()]
            total_blocks += len(blocks)
            imgs = page.get_images(full=True)

            if len(txt) < 40 and len(imgs) >= 1:
                image_only_pages += 1

            # Check last page sparse spillover (e.g. 1.2-page orphan tail!)
            if idx == page_count - 1 and page_count >= 2 and blocks:
                max_y = max(b[3] for b in blocks)
                page_h = max(1.0, page.rect.height)
                last_page_ratio = round(max_y / page_h, 2)

            # Check multi-column reading-order fragmentation (many short left/right interleaved blocks)
            pw = max(1.0, page.rect.width)
            left_blocks = [b for b in blocks if b[2] < pw * 0.48]
            right_blocks = [b for b in blocks if b[0] > pw * 0.45]
            if len(left_blocks) >= 3 and len(right_blocks) >= 3:
                # Check if reading-order jumps horizontally back and forth
                jumps = 0
                prev_side = None
                for b in blocks:
                    side = "L" if b[2] < pw * 0.48 else ("R" if b[0] > pw * 0.45 else "M")
                    if side in ("L", "R") and prev_side in ("L", "R") and side != prev_side:
                        jumps += 1
                    if side in ("L", "R"):
                        prev_side = side
                if jumps >= 3:
                    two_col_suspicious_pages += 1

            # Check single-character vertical / broken lines (common in Canva / Sketch exports)
            lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
            short_broken = sum(1 for ln in lines if len(ln) <= 2 and not re.match(r"^\d+$", ln))
            if len(lines) >= 15 and short_broken / len(lines) > 0.25:
                garbled_lines += short_broken

        full_text = "\n".join(all_text_parts).strip()
        total_chars = len(full_text)
        cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", full_text))
        latin_words = len(re.findall(r"[A-Za-z]{2,}", full_text))
        has_phone = bool(re.search(r"1[3-9]\d[\-\s]?\d{4}[\-\s]?\d{4}", full_text))
        has_email = bool(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", full_text))
        has_section_kw = bool(
            re.search(
                r"(?:工作经历|实习经历|教育背景|项目经历|核心项目|专业技能|EXPERIENCE|EDUCATION|SKILLS)",
                full_text,
                flags=re.IGNORECASE,
            )
        )

    # Compute deterministic ATS score & diagnostic issues
    if total_chars < 60 or image_only_pages > 0:
        score -= 75
        issues.append(
            {
                "level": "critical",
                "code": "IMAGE_ONLY_PDF",
                "title": "致命伤：纯图片 / 扫描件 PDF，ATS 机器读出几乎空白！",
                "detail": f"共 {page_count} 页，机器仅提取出 {total_chars} 个字符（{image_only_pages} 页疑似纯图片）。投进北森/Moka/拉勾/大厂网申系统大概率直接被当成空简历淘汰。",
            }
        )
    elif total_chars < 220:
        score -= 35
        issues.append(
            {
                "level": "high",
                "code": "LOW_TEXT_DENSITY",
                "title": "提取文字过少，可能存在文字转曲或大面积图片块",
                "detail": f"仅提取到 {total_chars} 个字符，部分内容可能无法被 ATS 关键词检索命中。",
            }
        )

    if two_col_suspicious_pages > 0:
        score -= 22
        issues.append(
            {
                "level": "high",
                "code": "COLUMN_INTERLEAVE",
                "title": "检测到多栏文本块左右穿插跳行（ATS 乱序风险）",
                "detail": f"{two_col_suspicious_pages} 页存在左右栏交替解析跳跃，传统 ATS 系统容易把左栏技能和右栏工作经历拼成乱码。",
            }
        )

    if garbled_lines > 0:
        score -= 18
        issues.append(
            {
                "level": "high",
                "code": "FRAGMENTED_LINES",
                "title": "检测到大量碎行断字（典型 Canva / 复杂文本框导出症状）",
                "detail": f"共有 {garbled_lines} 行长度 ≤2 字的碎片换行，ATS 关键词分词极易断裂。",
            }
        )

    if page_count >= 2 and last_page_ratio < 0.38:
        score -= 15
        issues.append(
            {
                "level": "medium",
                "code": "ORPHAN_OVERFLOW",
                "title": f"尴尬的 {page_count - 1 + last_page_ratio:.1f} 页尾页溢出（HR 视觉扣分项）",
                "detail": f"第 {page_count} 页仅占整页高度的 {int(last_page_ratio * 100)}%，大段留白显得排版失控；建议自适应压回严格 {page_count - 1} 页。",
            }
        )
    elif page_count >= 3:
        score -= 12
        issues.append(
            {
                "level": "medium",
                "code": "TOO_MANY_PAGES",
                "title": f"简历长达 {page_count} 页，超过国内常规 1–2 页黄金阅读上限",
                "detail": "HR 初筛平均仅停留 6–10 秒，3 页以上冗余经历会稀释核心亮点。",
            }
        )

    if total_chars >= 60 and (not has_phone or not has_email):
        score -= 10
        missing = [k for k, ok in (("手机号", has_phone), ("邮箱", has_email)) if not ok]
        issues.append(
            {
                "level": "medium",
                "code": "CONTACT_UNPARSED",
                "title": f"ATS 未识别到联系方式（缺{'、'.join(missing)}）",
                "detail": "可能把联系方式放进了页眉/图片图标中，导致系统自动建档失败。",
            }
        )

    if total_chars >= 60 and not has_section_kw:
        score -= 10
        issues.append(
            {
                "level": "medium",
                "code": "MISSING_STD_SECTIONS",
                "title": "缺少标准模块标题（如工作经历/教育背景/专业技能）",
                "detail": "花哨的自定义模块名会让 ATS 自动分段解析失败。",
            }
        )

    if file_kb > 3072:
        score -= 8
        issues.append(
            {
                "level": "low",
                "code": "FILE_TOO_LARGE",
                "title": f"文件体积偏大（{file_kb} KB > 3 MB）",
                "detail": "部分国企/银行网申系统限制简历 PDF 须 ≤ 2MB 或 3MB。",
            }
        )

    score = max(0, min(100, score))
    grade = "优秀（ATS 秒解析）" if score >= 90 else ("合格（有优化空间）" if score >= 70 else ("高风险（易被系统误杀）" if score >= 40 else "致命（ATS 几乎无法读取）"))

    return {
        "file": os.path.basename(pdf_path),
        "page_count": page_count,
        "file_kb": file_kb,
        "total_chars": total_chars,
        "cjk_chars": cjk_chars,
        "latin_words": latin_words,
        "has_phone": has_phone,
        "has_email": has_email,
        "has_section_kw": has_section_kw,
        "image_only_pages": image_only_pages,
        "two_col_suspicious_pages": two_col_suspicious_pages,
        "garbled_lines": garbled_lines,
        "last_page_ratio": last_page_ratio,
        "ats_score": score,
        "grade": grade,
        "issues": issues,
        "machine_seen_excerpt": full_text[:900] if full_text else "【空白：ATS 机器从这份 PDF 中未提取出任何可检索文字！】",
    }


def render_xray_html(before: dict, after: dict = None) -> str:
    import html as _h

    def _badge_cls(sc: int) -> str:
        return "good" if sc >= 90 else ("warn" if sc >= 65 else "bad")

    def _render_card(info: dict, heading: str) -> str:
        bcls = _badge_cls(info["ats_score"])
        iss_html = "".join(
            f'<div class="iss iss-{_h.escape(it["level"])}"><strong>{_h.escape(it["title"])}</strong><p>{_h.escape(it["detail"])}</p></div>'
            for it in info["issues"]
        ) or '<div class="iss iss-ok"><strong>✓ 零 ATS 解析隐患</strong><p>线性文本顺序清晰、联系方式与模块标题 100% 可被北森/Moka/大厂系统精准抽取。</p></div>'
        return (
            f'<div class="card">'
            f'<div class="chead"><div><h2>{_h.escape(heading)}</h2><div class="sub">{_h.escape(info["file"])} · {info["page_count"]} 页 · {info["file_kb"]} KB · 提取 {info["total_chars"]} 字符</div></div>'
            f'<div class="score {bcls}"><div class="snum">{info["ats_score"]}<span>/100</span></div><div class="sgrd">{_h.escape(info["grade"])}</div></div></div>'
            f'<div class="issues">{iss_html}</div>'
            f'<div class="raw-box"><div class="raw-lbl">ATS 招聘系统机器实际读出的原始文本流（X 光透视）</div><pre>{_h.escape(info["machine_seen_excerpt"])}</pre></div>'
            f'</div>'
        )

    cards = _render_card(before, "改造前 · 原简历 ATS X 光体检")
    if after:
        delta = after["ats_score"] - before["ats_score"]
        sign = "+" if delta >= 0 else ""
        cards = (
            f'<div class="delta-banner">ATS 机器可读性体检跃升：<strong>{before["ats_score"]} 分 ⟶ {after["ats_score"]} 分（{sign}{delta} 分）</strong>'
            f' ｜ 页数：{before["page_count"]} 页 ⟶ {after["page_count"]} 页 ｜ 提取字符：{before["total_chars"]} ⟶ {after["total_chars"]}</div>'
            f'<div class="grid2">{cards}{_render_card(after, "改造后 · CN-Resume-Ops 定制 PDF 体检")}</div>'
        )
    else:
        cards = f'<div class="single">{cards}</div>'

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>ATS 机器视角 X 光体检报告 · CN-Resume-Ops</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", sans-serif; background: #0F172A; color: #0F172A; padding: 26px 20px 48px; }}
  .wrap {{ max-width: 1180px; margin: 0 auto; }}
  .top {{ color: #F8FAFC; margin-bottom: 18px; }}
  .top h1 {{ font-size: 24px; font-weight: 900; }}
  .top p {{ color: #94A3B8; font-size: 13.5px; margin-top: 4px; }}
  .delta-banner {{ background: linear-gradient(135deg, #059669, #0D9488); color: #FFF; padding: 14px 20px; border-radius: 12px; font-size: 15px; margin-bottom: 16px; box-shadow: 0 10px 26px rgba(5,150,105,0.28); }}
  .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
  @media (max-width: 900px) {{ .grid2 {{ grid-template-columns: 1fr; }} }}
  .card {{ background: #FFFFFF; border-radius: 16px; padding: 20px 22px; box-shadow: 0 16px 40px rgba(0,0,0,0.3); display: flex; flex-direction: column; gap: 14px; }}
  .chead {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; border-bottom: 1px solid #E2E8F0; padding-bottom: 12px; }}
  .chead h2 {{ font-size: 16px; font-weight: 900; }}
  .chead .sub {{ font-size: 12px; color: #64748B; margin-top: 3px; }}
  .score {{ text-align: right; }}
  .snum {{ font-size: 32px; font-weight: 900; line-height: 1; }}
  .snum span {{ font-size: 14px; color: #94A3B8; }}
  .sgrd {{ font-size: 11.5px; font-weight: 800; margin-top: 4px; padding: 2px 8px; border-radius: 999px; display: inline-block; white-space: nowrap; }}
  .good .snum {{ color: #059669; }} .good .sgrd {{ background: #ECFDF5; color: #047857; }}
  .warn .snum {{ color: #D97706; }} .warn .sgrd {{ background: #FFFBEB; color: #B45309; }}
  .bad .snum {{ color: #DC2626; }} .bad .sgrd {{ background: #FEF2F2; color: #B91C1C; }}
  .issues {{ display: flex; flex-direction: column; gap: 8px; }}
  .iss {{ padding: 10px 12px; border-radius: 9px; font-size: 12.8px; line-height: 1.5; border: 1px solid #E2E8F0; }}
  .iss p {{ margin-top: 2px; color: #334155; }}
  .iss-critical {{ background: #FEF2F2; border-color: #FCA5A5; color: #991B1B; }}
  .iss-high {{ background: #FFF7ED; border-color: #FDBA74; color: #9A3412; }}
  .iss-medium {{ background: #FFFBEB; border-color: #FDE68A; color: #92400E; }}
  .iss-low {{ background: #F8FAFC; border-color: #CBD5E1; color: #334155; }}
  .iss-ok {{ background: #ECFDF5; border-color: #86EFAC; color: #065F46; }}
  .raw-box {{ background: #0F172A; border-radius: 10px; overflow: hidden; }}
  .raw-lbl {{ background: #1E293B; color: #38BDF8; font-size: 11.5px; font-weight: 800; padding: 7px 12px; letter-spacing: 0.5px; }}
  .raw-box pre {{ color: #E2E8F0; font-family: Consolas, "Microsoft YaHei", monospace; font-size: 11.8px; line-height: 1.55; padding: 12px; white-space: pre-wrap; word-break: break-word; max-height: 320px; overflow-y: auto; }}
</style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <h1>CN-Resume-Ops · ATS 招聘系统机器视角 X 光体检</h1>
      <p>还原北森 / Moka / 大厂网申系统解析你 PDF 简历时的真实机器视角，秒查纯图扫描、双栏乱序、碎行断字与尾页溢出。</p>
    </div>
    {cards}
  </div>
</body>
</html>"""


def main():
    setup_utf8_console()
    ap = argparse.ArgumentParser(description="ATS 招聘系统机器视角 X 光透视体检与前后对比")
    ap.add_argument("pdf_path", help="待检测的原始简历 PDF 路径")
    ap.add_argument("--after", default=None, help="可选：改造后的定制 PDF 路径，生成前后对比报告")
    ap.add_argument("--html", default=None, help="可选：输出可视化对比 HTML 路径")
    ap.add_argument("--json", default=None, help="可选：输出结构化 JSON 路径")
    args = ap.parse_args()

    before = analyze_pdf_ats(args.pdf_path)
    after = analyze_pdf_ats(args.after) if args.after else None
    result = {"before": before, "after": after}

    print(f"[ATS X-RAY BEFORE] {before['file']} -> {before['ats_score']}/100 ({before['grade']}) | pages={before['page_count']} | chars={before['total_chars']}")
    for it in before["issues"]:
        print(f"  - [{it['level'].upper()}] {it['title']}")
    if after:
        delta = after["ats_score"] - before["ats_score"]
        print(f"[ATS X-RAY AFTER ] {after['file']} -> {after['ats_score']}/100 ({after['grade']}) | delta={delta:+d} | pages={after['page_count']} | chars={after['total_chars']}")

    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    if args.html:
        os.makedirs(os.path.dirname(os.path.abspath(args.html)), exist_ok=True)
        with open(args.html, "w", encoding="utf-8") as f:
            f.write(render_xray_html(before, after))
        print(f"[OK] ATS X 光体检 HTML 已生成: {args.html}")


if __name__ == "__main__":
    main()
