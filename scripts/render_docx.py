import argparse
import copy
import json
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import render_pdf as rp  # noqa: E402

try:
    from docx import Document
    from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
    from docx.oxml import OxmlElement, parse_xml
    from docx.oxml.ns import nsdecls, qn
    from docx.shared import Mm, Pt, RGBColor
except ImportError:
    Document = None


def _hex_to_rgb(hex_color: str) -> RGBColor:
    h = (hex_color or "#1D4ED8").lstrip("#")
    if len(h) != 6:
        h = "1D4ED8"
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _set_run_font(run, lang: str, size_pt: float, bold: bool = False, color: RGBColor = None):
    east_asia = "Microsoft YaHei"
    latin = "Calibri" if lang == "en" else "Microsoft YaHei"
    run.font.name = latin
    run.font.size = Pt(size_pt)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), east_asia)


def _add_inline_markdown(paragraph, text: str, lang: str, size_pt: float, base_color: RGBColor, bold_color: RGBColor):
    """Parse **bold** inline segments into native Word bold runs with zero raw markdown markers."""
    s = rp.safe_str(text)
    if not s:
        return
    parts = re.split(r"(\*\*[^*]+?\*\*)", s)
    for part in parts:
        if not part:
            continue
        if part.startswith("**") and part.endswith("**") and len(part) > 4:
            run = paragraph.add_run(part[2:-2])
            _set_run_font(run, lang, size_pt, bold=True, color=bold_color)
        else:
            cleaned = part.replace("**", "")
            if cleaned:
                run = paragraph.add_run(cleaned)
                _set_run_font(run, lang, size_pt, bold=False, color=base_color)


def _set_paragraph_bottom_border(paragraph, color_hex: str, size_eighth_pt: int = 8):
    ppr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size_eighth_pt))
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), color_hex.lstrip("#"))
    pbdr.append(bottom)
    ppr.append(pbdr)


def _set_cell_shading(cell, fill_hex: str):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex.lstrip("#")}"/>')
    tcpr.append(shd)


def _set_table_borders(table, color_hex: str = "94A3B8"):
    tblpr = table._tbl.tblPr
    c = color_hex.lstrip("#")
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{c}"/>'
        f'<w:left w:val="single" w:sz="6" w:space="0" w:color="{c}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{c}"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="{c}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
        f"</w:tblBorders>"
    )
    tblpr.append(borders)


def _set_cell_margins(cell, top_twip: int = 60, bottom_twip: int = 60, left_twip: int = 100, right_twip: int = 100):
    tcpr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top_twip), ("bottom", bottom_twip), ("left", left_twip), ("right", right_twip)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tcpr.append(tc_mar)


def _resolve_photo_file(data: dict, photo_override: str = None, anonymize: bool = False) -> str:
    if anonymize:
        return ""
    raw_path = photo_override
    if not raw_path and isinstance(data.get("basic"), dict):
        raw_path = data["basic"].get("photo")
    if not raw_path:
        return ""
    p = str(raw_path).strip()
    if p and os.path.isfile(p) and os.path.splitext(p)[1].lower() in (".jpg", ".jpeg", ".png", ".bmp"):
        return p
    return ""


def render_docx(
    json_path: str,
    out_docx: str,
    theme_override: str = None,
    accent_override: str = None,
    lang_override: str = None,
    photo_override: str = None,
    anonymize: bool = False,
):
    if Document is None:
        raise RuntimeError(
            "缺少 python-docx 依赖，请先执行: pip install python-docx -i https://pypi.tuna.tsinghua.edu.cn/simple"
        )

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    data = copy.deepcopy(data)
    if theme_override:
        data["theme"] = theme_override
    if accent_override:
        data["accent"] = accent_override
    if lang_override:
        data["lang"] = lang_override
    if anonymize:
        data = rp.anonymize_data(data)

    theme_name = rp.safe_str(data.get("theme") or "tech").lower()
    if theme_name not in rp.LAYOUT_CHOICES:
        theme_name = "tech"
    lang = "en" if rp.safe_str(data.get("lang")).lower() == "en" else "zh"
    lbl = rp.LABELS[lang]
    pal = rp.resolve_palette(theme_name, data.get("accent"))

    primary_rgb = _hex_to_rgb(pal["primary"])
    accent_rgb = _hex_to_rgb(pal["accent"])
    muted_rgb = _hex_to_rgb(pal["muted"])
    body_rgb = RGBColor(0x1F, 0x29, 0x37)

    basic = data.get("basic") if isinstance(data.get("basic"), dict) else {}
    is_campus = rp.safe_str(data.get("candidate_type") or "experienced").lower() == "campus"
    is_compact = theme_name == "compact"
    lists = rp._filter_valid_lists(data)
    photo_file = _resolve_photo_file(data, photo_override=photo_override, anonymize=anonymize)

    base_pt = 9.0 if is_compact else 9.8
    sec_pt = 10.5 if is_compact else 11.2
    name_pt = 17.0 if is_compact else 19.5

    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.top_margin = Mm(11 if is_compact else 13.5)
    sec.bottom_margin = Mm(11 if is_compact else 13.5)
    sec.left_margin = Mm(13 if is_compact else 15)
    sec.right_margin = Mm(13 if is_compact else 15)
    content_w_mm = 210 - (26 if is_compact else 30)

    # Set default Normal style spacing to clean zero
    normal_style = doc.styles["Normal"]
    normal_style.paragraph_format.space_before = Pt(0)
    normal_style.paragraph_format.space_after = Pt(2)
    normal_style.paragraph_format.line_spacing = 1.22 if is_compact else 1.28

    def add_section_heading(title: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6 if is_compact else 8.5)
        p.paragraph_format.space_after = Pt(3.5)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(title)
        _set_run_font(r, lang, sec_pt, bold=True, color=accent_rgb)
        _set_paragraph_bottom_border(p, pal["accent"], size_eighth_pt=8)
        return p

    def add_item_header(left_main: str, left_sub: str, right_text: str, tag_text: str = ""):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(3.5 if is_compact else 5)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.tab_stops.add_tab_stop(Mm(content_w_mm), WD_TAB_ALIGNMENT.RIGHT)

        r_org = p.add_run(left_main)
        _set_run_font(r_org, lang, base_pt + 0.3, bold=True, color=primary_rgb)
        if left_sub:
            r_sep = p.add_run("  ·  ")
            _set_run_font(r_sep, lang, base_pt - 0.3, bold=False, color=muted_rgb)
            r_sub = p.add_run(left_sub)
            _set_run_font(r_sub, lang, base_pt, bold=True, color=RGBColor(0x33, 0x41, 0x55))
        if tag_text:
            r_tag = p.add_run(f"  [{tag_text}]")
            _set_run_font(r_tag, lang, base_pt - 1.2, bold=False, color=accent_rgb)
        if right_text:
            r_tab = p.add_run("\t" + right_text)
            _set_run_font(r_tab, lang, base_pt - 0.6, bold=False, color=muted_rgb)
        return p

    def add_bullet(text: str):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Mm(4.2)
        p.paragraph_format.first_line_indent = Mm(-3.0)
        p.paragraph_format.space_before = Pt(0.5)
        p.paragraph_format.space_after = Pt(1.8 if is_compact else 2.2)
        r_dot = p.add_run("• ")
        _set_run_font(r_dot, lang, base_pt, bold=True, color=accent_rgb)
        _add_inline_markdown(p, text, lang, base_pt, body_rgb, primary_rgb)
        return p

    # --- Header ---
    name_str = rp.safe_str(basic.get("name")) or lbl["doc_title"]
    target_role = rp.safe_str(basic.get("target_role"))
    fact_keys = (
        ("years_of_exp", "education_brief", "city", "status", "expected_salary")
        if lang == "en"
        else ("years_of_exp", "education_brief", "age", "city", "status", "expected_salary", "political_status")
    )
    row1 = [rp.safe_str(basic.get(k)) for k in fact_keys if rp.safe_str(basic.get(k))]
    row2 = [rp.safe_str(basic.get(k)) for k in ("phone", "email") if rp.safe_str(basic.get(k))]
    for lnk in rp.safe_list(basic.get("links")):
        val = rp.safe_str(lnk)
        if val:
            row2.append(val)

    if theme_name == "formal":
        p_title = doc.add_paragraph()
        p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_title.paragraph_format.space_after = Pt(5)
        rt = p_title.add_run(lbl["doc_title"])
        _set_run_font(rt, lang, 15.0, bold=True, color=accent_rgb)

        fields = []
        field_defs = [
            ("姓名" if lang == "zh" else "Name", basic.get("name")),
            ("应聘岗位" if lang == "zh" else "Target Role", basic.get("target_role")),
            ("工作年限" if lang == "zh" else "Experience", basic.get("years_of_exp")),
            ("学历专业" if lang == "zh" else "Education", basic.get("education_brief")),
            ("年龄" if lang == "zh" else "Age", basic.get("age")),
            ("政治面貌" if lang == "zh" else "Affiliation", basic.get("political_status")),
            ("联系电话" if lang == "zh" else "Phone", basic.get("phone")),
            ("电子邮箱" if lang == "zh" else "Email", basic.get("email")),
            ("所在城市" if lang == "zh" else "Location", basic.get("city")),
            ("到岗状态" if lang == "zh" else "Status", basic.get("status")),
            ("期望薪资" if lang == "zh" else "Expected", basic.get("expected_salary")),
            ("主页链接" if lang == "zh" else "Links", " / ".join(rp.safe_list(basic.get("links")))),
        ]
        for k_lbl, raw_v in field_defs:
            v = rp.safe_str(raw_v)
            if v:
                fields.append((k_lbl, v))
        n_rows = max(1, (len(fields) + 1) // 2)
        n_cols = 5 if photo_file else 4
        tbl = doc.add_table(rows=n_rows, cols=n_cols)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        _set_table_borders(tbl, pal["accent"])
        for r_idx in range(n_rows):
            f1 = fields[r_idx * 2] if r_idx * 2 < len(fields) else ("", "")
            f2 = fields[r_idx * 2 + 1] if r_idx * 2 + 1 < len(fields) else ("", "")
            cells = tbl.rows[r_idx].cells
            for ci, (txt, is_lbl) in enumerate([(f1[0], True), (f1[1], False), (f2[0], True), (f2[1], False)]):
                c = cells[ci]
                c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                _set_cell_margins(c, 50, 50, 80, 80)
                if is_lbl:
                    _set_cell_shading(c, pal["tag_bg"])
                cp = c.paragraphs[0]
                cp.paragraph_format.space_after = Pt(0)
                if is_lbl:
                    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cr = cp.add_run(txt)
                _set_run_font(cr, lang, base_pt - 0.5, bold=is_lbl, color=accent_rgb if is_lbl else primary_rgb)
        if photo_file:
            top_cell = tbl.rows[0].cells[4]
            if n_rows > 1:
                top_cell.merge(tbl.rows[n_rows - 1].cells[4])
            top_cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            pp = top_cell.paragraphs[0]
            pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pp.paragraph_format.space_after = Pt(0)
            pp.add_run().add_picture(photo_file, width=Mm(23))
    elif photo_file:
        # Clean borderless 2-col header table for text + ID photo
        htbl = doc.add_table(rows=1, cols=2)
        htbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        c_left, c_right = htbl.rows[0].cells[0], htbl.rows[0].cells[1]
        c_left.width = Mm(content_w_mm - 28)
        c_right.width = Mm(28)
        p_nm = c_left.paragraphs[0]
        p_nm.paragraph_format.space_after = Pt(2)
        rn = p_nm.add_run(name_str)
        _set_run_font(rn, lang, name_pt, bold=True, color=primary_rgb)
        if target_role:
            rt = p_nm.add_run("   " + lbl["target_prefix"] + target_role)
            _set_run_font(rt, lang, 10.5, bold=True, color=accent_rgb)
        if row1:
            p1 = c_left.add_paragraph()
            p1.paragraph_format.space_after = Pt(1.5)
            r1 = p1.add_run("  ·  ".join(row1))
            _set_run_font(r1, lang, 8.8, bold=False, color=RGBColor(0x33, 0x41, 0x55))
        if row2:
            p2 = c_left.add_paragraph()
            p2.paragraph_format.space_after = Pt(2)
            r2 = p2.add_run("  ·  ".join(row2))
            _set_run_font(r2, lang, 8.8, bold=False, color=muted_rgb)
        pr = c_right.paragraphs[0]
        pr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        pr.paragraph_format.space_after = Pt(0)
        pr.add_run().add_picture(photo_file, width=Mm(23))
        p_hr = doc.add_paragraph()
        p_hr.paragraph_format.space_before = Pt(0)
        p_hr.paragraph_format.space_after = Pt(3)
        _set_paragraph_bottom_border(p_hr, pal["accent"], size_eighth_pt=12)
    else:
        p_nm = doc.add_paragraph()
        if theme_name == "classic":
            p_nm.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_nm.paragraph_format.space_after = Pt(2.5)
        rn = p_nm.add_run(name_str)
        _set_run_font(rn, lang, name_pt, bold=True, color=primary_rgb)
        if target_role:
            if theme_name == "classic":
                p_role = doc.add_paragraph()
                p_role.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_role.paragraph_format.space_after = Pt(2)
                rt = p_role.add_run(lbl["target_prefix"] + target_role)
                _set_run_font(rt, lang, 10.5, bold=True, color=accent_rgb)
            else:
                p_nm.paragraph_format.tab_stops.add_tab_stop(Mm(content_w_mm), WD_TAB_ALIGNMENT.RIGHT)
                rt = p_nm.add_run("\t" + lbl["target_prefix"] + target_role)
                _set_run_font(rt, lang, 10.6, bold=True, color=accent_rgb)

        if row1:
            p1 = doc.add_paragraph()
            if theme_name == "classic":
                p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p1.paragraph_format.space_after = Pt(1.5)
            r1 = p1.add_run("  ·  ".join(row1))
            _set_run_font(r1, lang, 8.8, bold=False, color=RGBColor(0x33, 0x41, 0x55))
        if row2:
            p2 = doc.add_paragraph()
            if theme_name == "classic":
                p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p2.paragraph_format.space_after = Pt(4)
            r2 = p2.add_run("  ·  ".join(row2))
            _set_run_font(r2, lang, 8.8, bold=False, color=muted_rgb)
            _set_paragraph_bottom_border(p2, pal["accent"], size_eighth_pt=12)
        else:
            _set_paragraph_bottom_border(p_nm, pal["accent"], size_eighth_pt=12)

    # --- Section Renderers ---
    def write_summary():
        s = rp.safe_str(data.get("summary"))
        if not s:
            return
        add_section_heading(lbl["summary_formal"] if theme_name == "formal" else lbl["summary"])
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        _add_inline_markdown(p, s, lang, base_pt, body_rgb, primary_rgb)

    def write_education():
        if not lists["edus"]:
            return
        add_section_heading(lbl["education"])
        for edu in lists["edus"]:
            meta = " · ".join(x for x in [rp.safe_str(edu.get("major")), rp.safe_str(edu.get("degree"))] if x)
            add_item_header(rp.safe_str(edu.get("school")), meta, rp.safe_str(edu.get("period")))
            honors = rp.safe_str(edu.get("honors"))
            if honors:
                ph = doc.add_paragraph()
                ph.paragraph_format.space_after = Pt(2)
                _add_inline_markdown(ph, honors, lang, base_pt - 0.5, muted_rgb, primary_rgb)

    def write_experience():
        if not lists["exps"]:
            return
        add_section_heading(lbl["internship"] if is_campus else lbl["experience"])
        for exp in lists["exps"]:
            period = rp.safe_str(exp.get("period"))
            loc = rp.safe_str(exp.get("location"))
            right = f"{period} · {loc}" if (period and loc) else (period or loc)
            add_item_header(rp.safe_str(exp.get("company")), rp.safe_str(exp.get("role")), right)
            for b in rp.safe_list(exp.get("bullets")):
                if rp.safe_str(b):
                    add_bullet(b)

    def write_projects():
        if not lists["prjs"]:
            return
        add_section_heading(lbl["projects"])
        for prj in lists["prjs"]:
            add_item_header(
                rp.safe_str(prj.get("name")),
                rp.safe_str(prj.get("role")),
                rp.safe_str(prj.get("period")),
                tag_text=rp.safe_str(prj.get("tech_stack")),
            )
            for b in rp.safe_list(prj.get("bullets")):
                if rp.safe_str(b):
                    add_bullet(b)

    def write_skills():
        if not lists["sks"]:
            return
        add_section_heading(lbl["skills_formal"] if theme_name == "formal" else lbl["skills"])
        sep = ": " if lang == "en" else "："
        joiner = ", " if lang == "en" else "、"
        for sk in lists["sks"]:
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(1.8)
            if isinstance(sk, dict):
                cat = rp.safe_str(sk.get("category"))
                val = rp.safe_str(sk.get("items"), sep=joiner)
                if cat:
                    rc = p.add_run(cat + sep)
                    _set_run_font(rc, lang, base_pt, bold=True, color=accent_rgb)
                if val:
                    _add_inline_markdown(p, val, lang, base_pt, body_rgb, primary_rgb)
            else:
                _add_inline_markdown(p, rp.safe_str(sk), lang, base_pt, body_rgb, primary_rgb)

    def write_custom():
        for cs in lists["csecs"]:
            add_section_heading(cs["title"] or lbl["custom_default"])
            for it in cs["items"]:
                if isinstance(it, dict):
                    head = rp.safe_str(it.get("heading") or it.get("title") or it.get("name"))
                    per = rp.safe_str(it.get("period") or it.get("date"))
                    if head or per:
                        add_item_header(head, "", per)
                    for b in rp.safe_list(it.get("bullets")):
                        if rp.safe_str(b):
                            add_bullet(b)
                    desc = rp.safe_str(it.get("description") or it.get("detail"))
                    if desc:
                        add_bullet(desc)
                else:
                    s = rp.safe_str(it)
                    if s:
                        add_bullet(s)

    if theme_name == "academic":
        order = [write_education, write_summary, write_experience, write_projects, write_custom, write_skills]
    elif is_campus:
        order = [write_education, write_summary, write_experience, write_projects, write_skills, write_custom]
    else:
        order = [write_summary, write_experience, write_projects, write_skills, write_education, write_custom]

    for fn in order:
        fn()

    out_dir = os.path.dirname(os.path.abspath(out_docx))
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    doc.save(out_docx)
    print(f"[OK] Word 简历已导出: {out_docx} (主题={theme_name}, 配色={pal['accent']}, 语言={lang})")


def main():
    rp.setup_utf8_console()
    ap = argparse.ArgumentParser(description="将 tailored_resume.json 渲染为 ATS / 猎头友好的中文/英文 Word (.docx) 简历")
    ap.add_argument("json_path", help="tailored_resume.json 路径")
    ap.add_argument("--out", required=True, help="输出 DOCX 路径")
    ap.add_argument("--theme", choices=list(rp.LAYOUT_CHOICES), default=None, help="覆盖主题")
    ap.add_argument("--accent", default=None, help="覆盖主色板（blue/slate/teal/navy/burgundy/indigo 或 #RRGGBB）")
    ap.add_argument("--lang", choices=["zh", "en"], default=None, help="覆盖语言（zh/en）")
    ap.add_argument("--photo", default=None, help="可选：本地证件照路径")
    ap.add_argument("--anonymize", action="store_true", help="输出隐私脱敏分享版 DOCX")
    args = ap.parse_args()
    render_docx(
        args.json_path,
        args.out,
        theme_override=args.theme,
        accent_override=args.accent,
        lang_override=args.lang,
        photo_override=args.photo,
        anonymize=args.anonymize,
    )


if __name__ == "__main__":
    main()
