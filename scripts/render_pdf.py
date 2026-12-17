import argparse
import base64
import html
import json
import os
import re
import shutil
import sys
from playwright.sync_api import sync_playwright

LAYOUT_CHOICES = ["tech", "classic", "minimal", "sidebar", "executive", "formal", "academic", "compact"]

ACCENT_PALETTES = {
    "blue":     {"primary": "#0F172A", "accent": "#1D4ED8", "muted": "#475569", "tag_bg": "#EFF6FF", "tag_fg": "#1E40AF", "side_bg": "#F8FAFC", "banner_bg": "#0F172A"},
    "slate":    {"primary": "#111827", "accent": "#1F2937", "muted": "#4B5563", "tag_bg": "#F3F4F6", "tag_fg": "#111827", "side_bg": "#F9FAFB", "banner_bg": "#111827"},
    "teal":     {"primary": "#18181B", "accent": "#0F766E", "muted": "#52525B", "tag_bg": "#F0FDFA", "tag_fg": "#115E59", "side_bg": "#F0FDFA", "banner_bg": "#134E4A"},
    "navy":     {"primary": "#0F172A", "accent": "#1E3A5F", "muted": "#475569", "tag_bg": "#F1F5F9", "tag_fg": "#1E3A5F", "side_bg": "#F1F5F9", "banner_bg": "#1E3A5F"},
    "burgundy": {"primary": "#18181B", "accent": "#881337", "muted": "#52525B", "tag_bg": "#FFF1F2", "tag_fg": "#9F1239", "side_bg": "#FFF5F6", "banner_bg": "#4C0519"},
    "indigo":   {"primary": "#0F172A", "accent": "#4338CA", "muted": "#475569", "tag_bg": "#EEF2FF", "tag_fg": "#3730A3", "side_bg": "#F5F7FF", "banner_bg": "#1E1B4B"},
}

DEFAULT_ACCENT_BY_THEME = {
    "tech": "blue",
    "classic": "slate",
    "minimal": "teal",
    "sidebar": "indigo",
    "executive": "navy",
    "formal": "navy",
    "academic": "slate",
    "compact": "blue",
}

LABELS = {
    "zh": {
        "doc_title": "个人简历",
        "target_prefix": "求职意向：",
        "summary": "核心优势",
        "summary_formal": "个人优势",
        "experience": "工作经历",
        "internship": "实习经历",
        "projects": "核心项目",
        "skills": "专业技能",
        "skills_formal": "专业技能与资格证书",
        "education": "教育背景",
        "custom_default": "附加信息",
        "contact": "联系方式",
        "profile": "基本概况",
    },
    "en": {
        "doc_title": "RESUME",
        "target_prefix": "Target Role: ",
        "summary": "PROFESSIONAL SUMMARY",
        "summary_formal": "SUMMARY",
        "experience": "WORK EXPERIENCE",
        "internship": "INTERNSHIP EXPERIENCE",
        "projects": "KEY PROJECTS",
        "skills": "CORE SKILLS",
        "skills_formal": "SKILLS & CERTIFICATIONS",
        "education": "EDUCATION",
        "custom_default": "ADDITIONAL",
        "contact": "CONTACT",
        "profile": "PROFILE",
    },
}

ALLOWED_PHOTO_EXT = {".jpg", ".jpeg", ".png", ".webp"}
MAX_PHOTO_BYTES = 5 * 1024 * 1024


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def safe_str(val, sep=" · ") -> str:
    if val is None:
        return ""
    if isinstance(val, list):
        return sep.join(str(x).strip() for x in val if x is not None and str(x).strip())
    return str(val).strip()


def safe_list(val) -> list:
    if val is None:
        return []
    if isinstance(val, list):
        return val
    return [val]


def resolve_palette(theme_name: str, accent_name: str = None) -> dict:
    key = safe_str(accent_name).lower()
    if key in ACCENT_PALETTES:
        return ACCENT_PALETTES[key]
    if re.match(r"^#[0-9a-f]{6}$", key):
        return {
            "primary": "#0F172A",
            "accent": key,
            "muted": "#475569",
            "tag_bg": "#F1F5F9",
            "tag_fg": key,
            "side_bg": "#F8FAFC",
            "banner_bg": key,
        }
    return ACCENT_PALETTES[DEFAULT_ACCENT_BY_THEME.get(theme_name, "blue")]


def load_safe_photo_data_uri(photo_path: str) -> str:
    p = safe_str(photo_path)
    if not p:
        return ""
    if re.match(r"^(?:https?|file|data):", p, re.IGNORECASE):
        print("[WARN] 出于安全与离线可靠性考虑，证件照仅支持本地图片路径，已忽略远程/协议路径。", file=sys.stderr)
        return ""
    if not os.path.isfile(p):
        print(f"[WARN] 未找到证件照文件，已自动降级为无照片模式: {p}", file=sys.stderr)
        return ""
    ext = os.path.splitext(p)[1].lower()
    if ext not in ALLOWED_PHOTO_EXT:
        print(f"[WARN] 证件照仅支持 JPG/PNG/WebP（不支持 {ext}），已忽略。", file=sys.stderr)
        return ""
    if os.path.getsize(p) > MAX_PHOTO_BYTES:
        print("[WARN] 证件照超过 5MB 上限，已忽略。", file=sys.stderr)
        return ""
    with open(p, "rb") as f:
        raw = f.read()
    if raw.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    elif raw.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        mime = "image/webp"
    else:
        print("[WARN] 证件照文件头校验失败（非有效 JPG/PNG/WebP），已忽略。", file=sys.stderr)
        return ""
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def find_browser_executable():
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    for cmd in ("google-chrome", "chromium", "chromium-browser", "msedge", "chrome"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def fmt_inline(text) -> str:
    raw = safe_str(text)
    if not raw:
        return ""
    safe = html.escape(raw)
    safe = re.sub(r"\*\*([^\n*]+?)\*\*", r"<strong>\1</strong>", safe)
    safe = re.sub(r"\*([^\n*]+?)\*", r"<em>\1</em>", safe)
    safe = re.sub(r"(\[待补充[:：][^\]]+\])", r'<span class="todo-slot">\1</span>', safe)
    return safe


def anonymize_data(data: dict) -> dict:
    d = json.loads(json.dumps(data, ensure_ascii=False))
    basic = d.get("basic") if isinstance(d.get("basic"), dict) else {}
    lang = "en" if safe_str(d.get("lang")).lower() == "en" else "zh"

    replacements = []
    real_name = safe_str(basic.get("name"))
    masked_name = ("Candidate" if lang == "en" else (real_name[0] + "同学")) if real_name else ("Candidate" if lang == "en" else "候选人")
    if real_name:
        replacements.append((real_name, masked_name))

    for idx, exp in enumerate(safe_list(d.get("experience")), 1):
        if isinstance(exp, dict):
            comp = safe_str(exp.get("company"))
            if comp:
                alias = f"Company {chr(64 + idx)}" if lang == "en" else f"某科技公司 {chr(64 + idx)}"
                replacements.append((comp, alias))
                short = re.sub(r"[（(][^）)]+[）)]|科技有限公司|股份有限公司|有限公司", "", comp).strip()
                if len(short) >= 2:
                    replacements.append((short, alias))

    for edu in safe_list(d.get("education")):
        if isinstance(edu, dict):
            sch = safe_str(edu.get("school"))
            if sch:
                replacements.append((sch, "Top University" if lang == "en" else "某重点本科高校"))

    replacements.sort(key=lambda x: len(x[0]), reverse=True)

    def scrub_str(s: str) -> str:
        for old, new in replacements:
            if old:
                s = s.replace(old, new)
        s = re.sub(r"1[3-9]\d[\-\s]?\d{4}[\-\s]?\d{4}", "138-****-0000", s)
        s = re.sub(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", "candidate@example.com", s)
        s = re.sub(r"github\.com/[A-Za-z0-9_\-]+", "github.com/anonymous", s, flags=re.IGNORECASE)
        return s

    def walk(node):
        if isinstance(node, str):
            return scrub_str(node)
        if isinstance(node, list):
            return [walk(x) for x in node]
        if isinstance(node, dict):
            return {k: walk(v) for k, v in node.items()}
        return node

    d = walk(d)
    if isinstance(d.get("basic"), dict):
        d["basic"]["name"] = masked_name
        d["basic"].pop("photo", None)
    return d


def _filter_valid_lists(data: dict) -> dict:
    edus = [
        e for e in safe_list(data.get("education"))
        if isinstance(e, dict) and (safe_str(e.get("school")) or safe_str(e.get("major")) or safe_str(e.get("degree")))
    ]
    exps = [
        e for e in safe_list(data.get("experience"))
        if isinstance(e, dict) and (safe_str(e.get("company")) or safe_str(e.get("role")) or any(safe_str(b) for b in safe_list(e.get("bullets"))))
    ]
    prjs = [
        p for p in safe_list(data.get("projects"))
        if isinstance(p, dict) and (safe_str(p.get("name")) or any(safe_str(b) for b in safe_list(p.get("bullets"))))
    ]
    sks = []
    for sk in safe_list(data.get("skills")):
        if isinstance(sk, dict):
            if safe_str(sk.get("items"), sep="、"):
                sks.append(sk)
        elif safe_str(sk):
            sks.append(sk)
    csecs = []
    for cs in safe_list(data.get("custom_sections")):
        if not isinstance(cs, dict):
            continue
        valid_items = []
        for it in safe_list(cs.get("items")):
            if isinstance(it, dict):
                if safe_str(it.get("heading") or it.get("title") or it.get("name")) or any(safe_str(b) for b in safe_list(it.get("bullets"))):
                    valid_items.append(it)
            elif safe_str(it):
                valid_items.append(it)
        if valid_items:
            csecs.append({"title": safe_str(cs.get("title")), "items": valid_items})
    return {"edus": edus, "exps": exps, "prjs": prjs, "sks": sks, "csecs": csecs}


def _render_custom_items_html(items: list, hanging: bool = False) -> str:
    str_bullets = []
    rich_items = []
    for it in items:
        if isinstance(it, dict):
            hd = safe_str(it.get("heading") or it.get("title") or it.get("name"))
            mt = safe_str(it.get("meta") or it.get("role"))
            pd = safe_str(it.get("period") or it.get("date"))
            bl = "".join(f"<li>{fmt_inline(b)}</li>" for b in safe_list(it.get("bullets")) if safe_str(b))
            mt_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(mt)}</span>' if mt else ""
            bl_html = f'<ul class="bullets">{bl}</ul>' if bl else ""
            rich_items.append(
                f'<div class="item"><div class="item-head"><div class="item-left">'
                f'<span class="item-org">{html.escape(hd)}</span>{mt_html}</div>'
                f'<div class="item-date">{html.escape(pd)}</div></div>{bl_html}</div>'
            )
        elif safe_str(it):
            str_bullets.append(f"<li>{fmt_inline(it)}</li>")
    parts = []
    if rich_items:
        parts.append("".join(rich_items))
    if str_bullets:
        ul_cls = "bullets pub-list" if hanging else "bullets"
        parts.append(f'<ul class="{ul_cls}">{"".join(str_bullets)}</ul>')
    return "".join(parts)


def build_formal_resume_html(data: dict, photo_uri: str = "", palette: dict = None, lang: str = "zh") -> str:
    lbl = LABELS[lang]
    p = palette or ACCENT_PALETTES["navy"]
    basic = data.get("basic") if isinstance(data.get("basic"), dict) else {}
    is_campus = safe_str(data.get("candidate_type") or "experienced").lower() == "campus"
    lists = _filter_valid_lists(data)

    info_pairs = (
        [
            ("Name", safe_str(basic.get("name"))),
            ("Target Role", safe_str(basic.get("target_role"))),
            ("Education", safe_str(basic.get("education_brief"))),
            ("Experience", safe_str(basic.get("years_of_exp") or basic.get("status"))),
            ("Location", safe_str(basic.get("city"))),
            ("Phone", safe_str(basic.get("phone"))),
            ("Email", safe_str(basic.get("email"))),
            ("Links", safe_str(basic.get("links"), sep=" · ")),
        ]
        if lang == "en"
        else [
            ("姓　　名", safe_str(basic.get("name"))),
            ("求职意向", safe_str(basic.get("target_role"))),
            ("学历背景", safe_str(basic.get("education_brief"))),
            ("到岗/状态" if is_campus else "工作状态", safe_str(basic.get("years_of_exp") or basic.get("status"))),
            ("政治面貌", safe_str(basic.get("political_status") or basic.get("age"))),
            ("所在城市", safe_str(basic.get("city"))),
            ("联系电话", safe_str(basic.get("phone"))),
            ("电子邮箱", safe_str(basic.get("email"))),
        ]
    )
    non_empty = [(k, v) for k, v in info_pairs if v]
    rows_count = max(1, (len(non_empty) + 1) // 2)
    basic_rows = []
    for r_i in range(rows_count):
        k1, v1 = non_empty[r_i * 2] if r_i * 2 < len(non_empty) else ("", "")
        photo_cell = (
            f'<td class="photo-td" rowspan="{rows_count}"><img class="formal-avatar" src="{photo_uri}" alt="ID" /></td>'
            if (photo_uri and r_i == 0)
            else ""
        )
        if r_i * 2 + 1 < len(non_empty):
            k2, v2 = non_empty[r_i * 2 + 1]
            basic_rows.append(
                f'<tr><th class="lbl">{html.escape(k1)}</th><td class="val">{html.escape(v1)}</td>'
                f'<th class="lbl">{html.escape(k2)}</th><td class="val">{html.escape(v2)}</td>{photo_cell}</tr>'
            )
        else:
            basic_rows.append(
                f'<tr><th class="lbl">{html.escape(k1)}</th><td class="val" colspan="3">{html.escape(v1)}</td>{photo_cell}</tr>'
            )
    colspan = 5 if photo_uri else 4

    def sec_block(title: str, body_html: str) -> str:
        if not body_html:
            return ""
        return (
            f'<tr><th class="sec-band" colspan="{colspan}">{html.escape(title)}</th></tr>'
            f'<tr><td class="sec-cell" colspan="{colspan}">{body_html}</td></tr>'
        )

    def render_summary():
        s = safe_str(data.get("summary"))
        return sec_block(lbl["summary_formal"], f'<p class="summary">{fmt_inline(s)}</p>') if s else ""

    def render_education():
        if not lists["edus"]:
            return ""
        parts = []
        for edu in lists["edus"]:
            meta = " · ".join(x for x in [safe_str(edu.get("major")), safe_str(edu.get("degree"))] if x)
            honors_str = safe_str(edu.get("honors"))
            honors = f'<div class="edu-honors">{fmt_inline(honors_str)}</div>' if honors_str else ""
            meta_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(meta)}</span>' if meta else ""
            parts.append(
                f'<div class="item"><div class="item-head"><div class="item-left">'
                f'<span class="item-org">{html.escape(safe_str(edu.get("school")))}</span>{meta_html}'
                f'</div><div class="item-date">{html.escape(safe_str(edu.get("period")))}</div></div>{honors}</div>'
            )
        return sec_block(lbl["education"], "".join(parts))

    def render_experience():
        if not lists["exps"]:
            return ""
        parts = []
        for exp in lists["exps"]:
            bullets = "".join(f"<li>{fmt_inline(b)}</li>" for b in safe_list(exp.get("bullets")) if safe_str(b))
            loc = f" · {html.escape(safe_str(exp.get('location')))}" if safe_str(exp.get("location")) else ""
            role_str = safe_str(exp.get("role"))
            role_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(role_str)}</span>' if role_str else ""
            parts.append(
                f'<div class="item"><div class="item-head"><div class="item-left">'
                f'<span class="item-org">{html.escape(safe_str(exp.get("company")))}</span>{role_html}'
                f'</div><div class="item-date">{html.escape(safe_str(exp.get("period")))}{loc}</div></div>'
                f'<ul class="bullets">{bullets}</ul></div>'
            )
        return sec_block(lbl["internship"] if is_campus else lbl["experience"], "".join(parts))

    def render_projects():
        if not lists["prjs"]:
            return ""
        parts = []
        for prj in lists["prjs"]:
            bullets = "".join(f"<li>{fmt_inline(b)}</li>" for b in safe_list(prj.get("bullets")) if safe_str(b))
            stack_str = safe_str(prj.get("tech_stack"))
            stack = f'<span class="stack-pill">{html.escape(stack_str)}</span>' if stack_str else ""
            role_str = safe_str(prj.get("role"))
            role_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(role_str)}</span>' if role_str else ""
            parts.append(
                f'<div class="item"><div class="item-head"><div class="item-left">'
                f'<span class="item-org">{html.escape(safe_str(prj.get("name")))}</span>{role_html}{stack}'
                f'</div><div class="item-date">{html.escape(safe_str(prj.get("period")))}</div></div>'
                f'<ul class="bullets">{bullets}</ul></div>'
            )
        return sec_block(lbl["projects"], "".join(parts))

    def render_skills():
        if not lists["sks"]:
            return ""
        rows = []
        for sk in lists["sks"]:
            if isinstance(sk, dict):
                cat = safe_str(sk.get("category"))
                val = safe_str(sk.get("items"), sep=", " if lang == "en" else "、")
                if cat and val:
                    sep = ": " if lang == "en" else "："
                    rows.append(f'<div class="skill-row"><span class="skill-cat">{html.escape(cat)}{sep}</span>{fmt_inline(val)}</div>')
                elif val:
                    rows.append(f'<div class="skill-row">{fmt_inline(val)}</div>')
            else:
                rows.append(f'<div class="skill-row">{fmt_inline(sk)}</div>')
        return sec_block(lbl["skills_formal"], f'<div class="skills-box">{"".join(rows)}</div>')

    def render_custom():
        blocks = []
        for cs in lists["csecs"]:
            body = _render_custom_items_html(cs["items"])
            if body:
                blocks.append(sec_block(cs["title"] or lbl["custom_default"], body))
        return "".join(blocks)

    order = (
        [render_education, render_summary, render_experience, render_projects, render_skills, render_custom]
        if is_campus
        else [render_summary, render_experience, render_projects, render_skills, render_education, render_custom]
    )
    body_rows = "".join(fn() for fn in order)
    is_multi = int(data.get("max_pages") or 1) >= 2
    page_css = "@page { size: A4 portrait; margin: 13mm 14mm 15mm 14mm; }" if is_multi else "@page { size: A4 portrait; margin: 0; }"
    body_w_css = "width: 100%;" if is_multi else "width: 210mm;"
    page_pad_css = "width: 100%; padding: 0;" if is_multi else "width: 210mm; padding: var(--pad-v) var(--pad-h);"
    font_fam = (
        '"Inter", "Helvetica Neue", "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif'
        if lang == "en"
        else '"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", "Noto Sans SC", "Source Han Sans SC", sans-serif'
    )

    return f"""<!DOCTYPE html>
<html lang="{'en' if lang == 'en' else 'zh-CN'}">
<head>
<meta charset="UTF-8" />
<title>{html.escape(safe_str(basic.get('name')) or lbl['doc_title'])} - {lbl['doc_title']}</title>
<style>
  {page_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --primary: {p['primary']};
    --accent: {p['accent']};
    --muted: {p['muted']};
    --tag-bg: {p['tag_bg']};
    --tag-fg: {p['tag_fg']};
    --base-fs: 10.0pt;
    --line-h: 1.48;
    --sec-gap: 10px;
    --item-gap: 7px;
    --pad-v: 13mm;
    --pad-h: 14mm;
  }}
  html, body {{
    {body_w_css} background: #FFFFFF; color: var(--primary);
    font-family: {font_fam};
    font-size: var(--base-fs); line-height: var(--line-h);
    font-variant-numeric: tabular-nums;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }}
  .page {{ {page_pad_css} }}
  .doc-title {{
    text-align: center; font-size: 16.5pt; font-weight: 800; letter-spacing: 8px;
    color: var(--accent); margin-bottom: 10px;
  }}
  table.formal-grid {{ width: 100%; border-collapse: collapse; border: 1.5px solid var(--accent); }}
  table.formal-grid th, table.formal-grid td {{ border: 1px solid #94A3B8; padding: 5.5px 9px; vertical-align: middle; text-align: left; }}
  th.lbl {{ width: 14%; background: var(--tag-bg); color: var(--accent); font-weight: 700; text-align: center; white-space: nowrap; font-size: 9.2pt; }}
  td.val {{ width: 29%; color: var(--primary); font-size: 9.4pt; overflow-wrap: anywhere; }}
  td.photo-td {{ width: 14%; text-align: center; padding: 4px; background: #FFFFFF; }}
  .formal-avatar {{ width: 23mm; height: 31mm; object-fit: cover; border-radius: 2px; display: block; margin: 0 auto; }}
  th.sec-band {{ background: #E2E8F0; color: var(--accent); font-weight: 800; font-size: 10.2pt; letter-spacing: 2px; padding: 4.5px 10px; border-top: 1.2px solid var(--accent); }}
  td.sec-cell {{ padding: 8px 11px; vertical-align: top; }}
  .summary {{ text-align: justify; color: #1F2937; }}
  .item {{ margin-bottom: var(--item-gap); break-inside: avoid; page-break-inside: avoid; }}
  .item:last-child {{ margin-bottom: 0; }}
  .item-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-bottom: 3px; }}
  .item-left {{ display: flex; align-items: baseline; flex-wrap: wrap; gap: 5px; }}
  .item-org {{ font-weight: 700; color: var(--primary); }}
  .role-sep {{ color: #94A3B8; }}
  .item-role {{ font-weight: 600; color: #334155; font-size: 9.5pt; }}
  .stack-pill {{ font-size: 8.2pt; font-weight: 600; background: var(--tag-bg); color: var(--tag-fg); padding: 1px 6px; border-radius: 3px; margin-left: 4px; }}
  .item-date {{ font-size: 9pt; color: var(--muted); white-space: nowrap; flex-shrink: 0; }}
  .bullets {{ padding-left: 16px; }}
  .bullets li {{ margin-bottom: 2.5px; text-align: justify; overflow-wrap: anywhere; }}
  .bullets li:last-child {{ margin-bottom: 0; }}
  strong {{ font-weight: 700; color: var(--primary); }}
  .todo-slot {{ background: #FEF3C7; color: #B45309; padding: 0 3px; font-weight: 700; }}
  .skills-box {{ display: flex; flex-direction: column; gap: 3px; }}
  .skill-cat {{ font-weight: 700; color: var(--accent); }}
  .edu-honors {{ font-size: 9.1pt; color: var(--muted); margin-top: 2px; }}
</style>
</head>
<body>
  <div class="page" id="resumePage">
    <div class="doc-title">{lbl['doc_title']}</div>
    <table class="formal-grid">
      {''.join(basic_rows)}
      {body_rows}
    </table>
  </div>
</body>
</html>"""


def build_resume_html(data: dict, photo_uri: str = "") -> str:
    theme_name = safe_str(data.get("theme") or "tech").lower()
    if theme_name not in LAYOUT_CHOICES:
        theme_name = "tech"
    lang = "en" if safe_str(data.get("lang")).lower() == "en" else "zh"
    lbl = LABELS[lang]
    p = resolve_palette(theme_name, data.get("accent"))

    if theme_name == "formal":
        return build_formal_resume_html(data, photo_uri=photo_uri, palette=p, lang=lang)

    basic = data.get("basic") if isinstance(data.get("basic"), dict) else {}
    is_campus = safe_str(data.get("candidate_type") or "experienced").lower() == "campus"
    is_multi = int(data.get("max_pages") or 1) >= 2
    lists = _filter_valid_lists(data)

    fact_keys = ("years_of_exp", "education_brief", "city", "status", "expected_salary") if lang == "en" else ("years_of_exp", "education_brief", "age", "city", "status", "expected_salary", "political_status")
    row1_parts = [html.escape(safe_str(basic.get(k))) for k in fact_keys if safe_str(basic.get(k))]
    row2_parts = [html.escape(safe_str(basic.get(k))) for k in ("phone", "email") if safe_str(basic.get(k))]
    for lnk in safe_list(basic.get("links")):
        val = safe_str(lnk)
        if val:
            row2_parts.append(html.escape(val))

    row1_html = ' <span class="sep">·</span> '.join(row1_parts)
    row2_html = ' <span class="sep">·</span> '.join(row2_parts)
    target_role = safe_str(basic.get("target_role"))
    target_html = f'<div class="target-role">{lbl["target_prefix"]}{html.escape(target_role)}</div>' if target_role else ""
    photo_html = f'<img class="avatar" src="{photo_uri}" alt="ID" />' if photo_uri else ""

    def render_summary():
        s = safe_str(data.get("summary"))
        if not s:
            return ""
        return f'<section class="sec"><h2 class="sec-title">{lbl["summary"]}</h2><p class="summary">{fmt_inline(s)}</p></section>'

    def render_education(compact_side: bool = False):
        if not lists["edus"]:
            return ""
        edu_html = []
        for edu in lists["edus"]:
            honors_str = safe_str(edu.get("honors"))
            honors = f'<div class="edu-honors">{fmt_inline(honors_str)}</div>' if honors_str else ""
            meta = " · ".join(x for x in [safe_str(edu.get("major")), safe_str(edu.get("degree"))] if x)
            if compact_side:
                edu_html.append(
                    f'<div class="side-item"><div class="side-org">{html.escape(safe_str(edu.get("school")))}</div>'
                    f'<div class="side-meta">{html.escape(meta)}</div>'
                    f'<div class="side-date">{html.escape(safe_str(edu.get("period")))}</div>{honors}</div>'
                )
            else:
                meta_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(meta)}</span>' if meta else ""
                edu_html.append(
                    f'<div class="item edu-item"><div class="item-head"><div class="item-left">'
                    f'<span class="item-org">{html.escape(safe_str(edu.get("school")))}</span>{meta_html}'
                    f'</div><div class="item-date">{html.escape(safe_str(edu.get("period")))}</div></div>{honors}</div>'
                )
        return f'<section class="sec edu-sec"><h2 class="sec-title">{lbl["education"]}</h2>{"".join(edu_html)}</section>'

    def render_experience():
        if not lists["exps"]:
            return ""
        title = lbl["internship"] if is_campus else lbl["experience"]
        items_html = []
        for exp in lists["exps"]:
            bullets = "".join(f"<li>{fmt_inline(b)}</li>" for b in safe_list(exp.get("bullets")) if safe_str(b))
            loc_str = safe_str(exp.get("location"))
            loc = f" · {html.escape(loc_str)}" if loc_str else ""
            role_str = safe_str(exp.get("role"))
            role_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(role_str)}</span>' if role_str else ""
            items_html.append(
                f'<div class="item"><div class="item-head"><div class="item-left">'
                f'<span class="item-org">{html.escape(safe_str(exp.get("company")))}</span>{role_html}'
                f'</div><div class="item-date">{html.escape(safe_str(exp.get("period")))}{loc}</div></div>'
                f'<ul class="bullets">{bullets}</ul></div>'
            )
        return f'<section class="sec"><h2 class="sec-title">{title}</h2>{"".join(items_html)}</section>'

    def render_projects():
        if not lists["prjs"]:
            return ""
        proj_html = []
        for prj in lists["prjs"]:
            bullets = "".join(f"<li>{fmt_inline(b)}</li>" for b in safe_list(prj.get("bullets")) if safe_str(b))
            stack_str = safe_str(prj.get("tech_stack"))
            stack = f'<span class="stack-pill">{html.escape(stack_str)}</span>' if stack_str else ""
            role_str = safe_str(prj.get("role"))
            role_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(role_str)}</span>' if role_str else ""
            proj_html.append(
                f'<div class="item"><div class="item-head"><div class="item-left">'
                f'<span class="item-org">{html.escape(safe_str(prj.get("name")))}</span>{role_html}{stack}'
                f'</div><div class="item-date">{html.escape(safe_str(prj.get("period")))}</div></div>'
                f'<ul class="bullets">{bullets}</ul></div>'
            )
        return f'<section class="sec"><h2 class="sec-title">{lbl["projects"]}</h2>{"".join(proj_html)}</section>'

    def render_skills(compact_side: bool = False):
        if not lists["sks"]:
            return ""
        sk_rows = []
        sep = ": " if lang == "en" else "："
        joiner = ", " if lang == "en" else "、"
        for sk in lists["sks"]:
            if isinstance(sk, dict):
                cat = safe_str(sk.get("category"))
                val = safe_str(sk.get("items"), sep=joiner)
                if compact_side:
                    cat_h = f'<div class="side-sk-cat">{html.escape(cat)}</div>' if cat else ""
                    sk_rows.append(f'<div class="side-item">{cat_h}<div class="side-sk-val">{fmt_inline(val)}</div></div>')
                elif cat and val:
                    sk_rows.append(f'<div class="skill-row"><span class="skill-cat">{html.escape(cat)}{sep}</span><span class="skill-val">{fmt_inline(val)}</span></div>')
                elif val:
                    sk_rows.append(f'<div class="skill-row"><span class="skill-val">{fmt_inline(val)}</span></div>')
            else:
                sk_rows.append(f'<div class="skill-row"><span class="skill-val">{fmt_inline(sk)}</span></div>')
        return f'<section class="sec"><h2 class="sec-title">{lbl["skills"]}</h2><div class="skills-box">{"".join(sk_rows)}</div></section>'

    def render_custom():
        out_html = []
        is_acad = theme_name == "academic"
        for cs in lists["csecs"]:
            body = _render_custom_items_html(cs["items"], hanging=is_acad)
            if body:
                out_html.append(f'<section class="sec"><h2 class="sec-title">{html.escape(cs["title"] or lbl["custom_default"])}</h2>{body}</section>')
        return "".join(out_html)

    # Assemble page body by layout architecture
    if theme_name == "sidebar":
        # Two-column modern sidebar (left narrow info/skills/edu, right wide summary/exp/projects/custom)
        side_contacts = "".join(f'<div class="side-line">{x}</div>' for x in row2_parts)
        side_facts = "".join(f'<div class="side-line fact">{x}</div>' for x in row1_parts)
        side_photo = f'<img class="side-avatar" src="{photo_uri}" alt="ID" />' if photo_uri else ""
        side_role_html = f'<div class="side-role">{html.escape(target_role)}</div>' if target_role else ""
        side_contact_sec = (
            f'<section class="sec"><h2 class="sec-title">{lbl["contact"]}</h2>{side_contacts}</section>'
            if side_contacts
            else ""
        )
        side_profile_sec = (
            f'<section class="sec"><h2 class="sec-title">{lbl["profile"]}</h2>{side_facts}</section>'
            if side_facts
            else ""
        )
        side_html = (
            f'<aside class="sidebar-col">'
            f'{side_photo}'
            f'<div class="side-name">{html.escape(safe_str(basic.get("name")))}</div>'
            f'{side_role_html}'
            f'{side_contact_sec}'
            f'{side_profile_sec}'
            f'{render_education(compact_side=True)}'
            f'{render_skills(compact_side=True)}'
            f'</aside>'
        )
        main_order = [render_summary, render_experience, render_projects, render_custom]
        main_html = f'<main class="main-col">{"".join(fn() for fn in main_order)}</main>'
        page_inner = f'<div class="sidebar-grid">{side_html}{main_html}</div>'
    else:
        if theme_name == "academic":
            order = [render_education, render_summary, render_experience, render_projects, render_custom, render_skills]
        elif is_campus:
            order = [render_education, render_summary, render_experience, render_projects, render_skills, render_custom]
        else:
            order = [render_summary, render_experience, render_projects, render_skills, render_education, render_custom]
        sections_html = "".join(fn() for fn in order)
        r1_div = f'<div class="contact-line facts">{row1_html}</div>' if row1_html else ""
        r2_div = f'<div class="contact-line">{row2_html}</div>' if row2_html else ""
        has_photo_cls = " has-photo" if photo_uri else ""
        header_html = (
            f'<header class="header{has_photo_cls}">'
            f'<div class="header-main">'
            f'<div class="header-top"><div class="name">{html.escape(safe_str(basic.get("name")))}</div>{target_html}</div>'
            f'{r1_div}{r2_div}'
            f'</div>{photo_html}</header>'
        )
        page_inner = f'{header_html}<div class="body-wrap">{sections_html}</div>'

    # Layout-specific structural CSS (truly distinct architectures!)
    extra_css = ""
    if theme_name == "classic":
        extra_css = """
        .header { border-bottom: 2px solid var(--primary); padding-bottom: 10px; justify-content: center; text-align: center; }
        .header.has-photo { text-align: left; justify-content: space-between; }
        .header-top { justify-content: center; flex-direction: column; align-items: center; gap: 3px; }
        .header.has-photo .header-top { align-items: flex-start; }
        .name { font-size: 21pt; letter-spacing: 2px; font-family: "Songti SC", "STSong", "Noto Serif CJK SC", Georgia, serif; }
        .sec-title {
          border-top: 1.4px solid var(--primary); border-bottom: 1px solid #CBD5E1;
          padding: 3px 0 3px; letter-spacing: 1.5px; color: var(--primary); font-size: 10.6pt;
        }
        """
    elif theme_name == "minimal":
        extra_css = """
        .header { border-bottom: none; background: var(--side-bg); padding: 14px 16px; border-radius: 8px; margin-bottom: calc(var(--sec-gap) + 2px); }
        .sec-title {
          border-bottom: none; border-left: 3.5px solid var(--accent); padding: 1px 0 1px 9px;
          margin-bottom: 8px; font-size: 10.8pt; letter-spacing: 0.8px;
        }
        """
    elif theme_name == "executive":
        extra_css = """
        .page { padding: 0; }
        .header {
          background: var(--banner-bg); color: #FFFFFF; border-bottom: none;
          padding: 13mm var(--pad-h) 10mm; margin-bottom: 0;
        }
        .header .name { color: #FFFFFF; font-size: 21pt; }
        .header .target-role { color: #E2E8F0; background: rgba(255,255,255,0.14); padding: 2px 10px; border-radius: 999px; font-size: 10pt; }
        .header .contact-line, .header .contact-line.facts { color: #CBD5E1; }
        .header .sep { color: rgba(255,255,255,0.35); }
        .body-wrap { padding: 8mm var(--pad-h) var(--pad-v); }
        .sec-title { border-bottom: 1.6px solid var(--accent); font-size: 10.9pt; }
        """
    elif theme_name == "academic":
        extra_css = """
        .header { border-bottom: 1.8px solid var(--primary); padding-bottom: 9px; }
        .name { font-family: "Songti SC", "STSong", "Noto Serif CJK SC", Georgia, serif; font-size: 20.5pt; }
        .sec-title {
          font-family: "Songti SC", "STSong", "Noto Serif CJK SC", Georgia, serif;
          border-bottom: 1px solid #94A3B8; color: var(--primary); font-size: 11.2pt; letter-spacing: 0.8px;
        }
        .pub-list { list-style: none; padding-left: 0; }
        .pub-list li { padding-left: 16px; text-indent: -16px; margin-bottom: 4px; }
        """
    elif theme_name == "compact":
        extra_css = """
        :root { --base-fs: 9.4pt; --line-h: 1.38; --sec-gap: 8px; --item-gap: 5.5px; --pad-v: 10mm; --pad-h: 12mm; }
        .header { padding-bottom: 6px; border-bottom: 1.8px solid var(--accent); }
        .name { font-size: 17.5pt; }
        .sec-title { font-size: 10pt; background: var(--tag-bg); padding: 2px 8px; border-bottom: none; border-left: 3px solid var(--accent); margin-bottom: 5px; }
        .bullets li { margin-bottom: 1.8px; }
        """
    elif theme_name == "sidebar":
        extra_css = """
        html, body { background: linear-gradient(to right, var(--side-bg) 30%, #FFFFFF 30%); }
        .page { padding: 0; }
        .sidebar-grid { display: flex; align-items: stretch; }
        .sidebar-col {
          width: 30%; background: transparent; border-right: 1px solid #E2E8F0;
          padding: var(--pad-v) 7mm calc(var(--pad-v) - 1mm) 9mm; flex-shrink: 0;
        }
        .main-col { width: 70%; padding: var(--pad-v) 11mm calc(var(--pad-v) - 1mm) 9mm; flex: 1; min-width: 0; }
        .side-avatar { width: 26mm; height: 34mm; object-fit: cover; border-radius: 6px; border: 1.5px solid #CBD5E1; display: block; margin-bottom: 10px; }
        .side-name { font-size: 18pt; font-weight: 800; color: var(--primary); line-height: 1.2; margin-bottom: 4px; }
        .side-role { font-size: 9.6pt; font-weight: 700; color: var(--accent); margin-bottom: 12px; }
        .side-line { font-size: 8.6pt; color: var(--muted); margin-bottom: 3px; overflow-wrap: anywhere; }
        .side-line.fact { color: #334155; font-weight: 500; }
        .side-item { margin-bottom: 7px; break-inside: avoid; }
        .side-org { font-weight: 700; font-size: 9.1pt; color: var(--primary); }
        .side-meta { font-size: 8.5pt; color: #334155; }
        .side-date { font-size: 8.2pt; color: var(--muted); }
        .side-sk-cat { font-weight: 700; font-size: 8.8pt; color: var(--accent); margin-bottom: 1px; }
        .side-sk-val { font-size: 8.5pt; color: #334155; line-height: 1.42; overflow-wrap: anywhere; }
        .sidebar-col .sec-title { font-size: 9.4pt; letter-spacing: 0.6px; margin-bottom: 6px; }
        .main-col .sec-title { border-bottom: 1.4px solid var(--accent); }
        """

    page_css = "@page { size: A4 portrait; margin: 14mm 15mm 16mm 15mm; }" if (is_multi and theme_name not in ("executive", "sidebar")) else (
        "@page { size: A4 portrait; margin: 12mm 0 14mm 0; }" if is_multi else "@page { size: A4 portrait; margin: 0; }"
    )
    body_w_css = "width: 100%;" if is_multi else "width: 210mm;"
    page_pad_css = "width: 100%; padding: 0;" if is_multi else "width: 210mm; padding: var(--pad-v) var(--pad-h);"
    if theme_name in ("executive", "sidebar") and is_multi:
        extra_css += "\n.sidebar-grid { min-height: auto; }\n.body-wrap { padding: 6mm 14mm 0; }\n.header { padding: 8mm 14mm; }\n"

    font_fam = (
        '"Inter", "Helvetica Neue", "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif'
        if lang == "en"
        else '"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Microsoft YaHei UI", "Noto Sans CJK SC", "Noto Sans SC", "Source Han Sans SC", "WenQuanYi Micro Hei", -apple-system, sans-serif'
    )

    return f"""<!DOCTYPE html>
<html lang="{'en' if lang == 'en' else 'zh-CN'}">
<head>
<meta charset="UTF-8" />
<title>{html.escape(safe_str(basic.get('name')) or lbl['doc_title'])} - {html.escape(target_role)}</title>
<style>
  {page_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --primary: {p['primary']};
    --accent: {p['accent']};
    --muted: {p['muted']};
    --rule: {p['accent']};
    --tag-bg: {p['tag_bg']};
    --tag-fg: {p['tag_fg']};
    --side-bg: {p['side_bg']};
    --banner-bg: {p['banner_bg']};
    --base-fs: 10.2pt;
    --line-h: 1.52;
    --sec-gap: 13px;
    --item-gap: 9px;
    --pad-v: 14mm;
    --pad-h: 15mm;
  }}
  html, body {{
    {body_w_css}
    background: #FFFFFF;
    color: var(--primary);
    font-family: {font_fam};
    font-size: var(--base-fs);
    line-height: var(--line-h);
    font-variant-numeric: tabular-nums;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{ {page_pad_css} }}
  .header {{
    border-bottom: 2px solid var(--rule);
    padding-bottom: 10px;
    margin-bottom: var(--sec-gap);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
  }}
  .header-main {{ flex: 1; min-width: 0; }}
  .header-top {{ display: flex; align-items: baseline; justify-content: space-between; gap: 12px; flex-wrap: wrap; }}
  .name {{ font-size: 20pt; font-weight: 800; letter-spacing: 1px; color: var(--primary); line-height: 1.15; }}
  .target-role {{ font-size: 11.2pt; font-weight: 700; color: var(--accent); }}
  .contact-line {{ margin-top: 4.5px; font-size: 9.1pt; color: var(--muted); line-height: 1.38; overflow-wrap: anywhere; }}
  .contact-line.facts {{ color: #334155; font-weight: 500; }}
  .sep {{ margin: 0 5px; color: #CBD5E1; font-weight: 400; }}
  .header.has-photo .header-top {{ justify-content: flex-start; gap: 14px; }}
  .header.has-photo {{ align-items: flex-end; }}
  .avatar {{ width: 24mm; height: 32mm; object-fit: cover; border-radius: 4px; border: 1px solid #E2E8F0; flex-shrink: 0; }}
  .sec {{ margin-bottom: var(--sec-gap); }}
  .sec:last-child {{ margin-bottom: 0; }}
  .edu-sec {{ break-inside: avoid; page-break-inside: avoid; }}
  .sec-title {{
    font-size: 10.9pt; font-weight: 800; color: var(--accent);
    border-bottom: 1px solid #E2E8F0; padding-bottom: 3px; margin-bottom: 7px; letter-spacing: 0.6px;
    break-after: avoid; page-break-after: avoid;
  }}
  .summary {{ color: #1F2937; text-align: justify; overflow-wrap: anywhere; }}
  .item {{ margin-bottom: var(--item-gap); break-inside: avoid; page-break-inside: avoid; }}
  .item:last-child {{ margin-bottom: 0; }}
  .item-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-bottom: 3.5px; }}
  .item-left {{ display: flex; align-items: baseline; flex-wrap: wrap; gap: 5px; }}
  .item-org {{ font-weight: 700; font-size: 10.3pt; color: var(--primary); }}
  .role-sep {{ color: #94A3B8; font-weight: 400; margin: 0 1px; }}
  .item-role {{ font-weight: 600; color: #334155; font-size: 9.7pt; }}
  .stack-pill {{ font-size: 8.3pt; font-weight: 600; background: var(--tag-bg); color: var(--tag-fg); padding: 1px 6px; border-radius: 3px; margin-left: 4px; }}
  .item-date {{ font-size: 9.1pt; color: var(--muted); white-space: nowrap; flex-shrink: 0; }}
  .bullets {{ padding-left: 16px; }}
  .bullets li {{ margin-bottom: 3px; color: #1F2937; text-align: justify; overflow-wrap: anywhere; word-break: break-word; }}
  .bullets li:last-child {{ margin-bottom: 0; }}
  strong {{ font-weight: 700; color: var(--primary); }}
  em {{ font-style: italic; }}
  .todo-slot {{ background: #FEF3C7; color: #B45309; padding: 0 3px; border-radius: 2px; font-weight: 700; }}
  .skills-box {{ display: flex; flex-direction: column; gap: 3.5px; }}
  .skill-cat {{ font-weight: 700; color: var(--primary); }}
  .skill-val {{ color: #1F2937; overflow-wrap: anywhere; }}
  .edu-honors {{ font-size: 9.3pt; color: var(--muted); margin-top: 2px; }}
  {extra_css}
</style>
</head>
<body>
  <div class="page" id="resumePage">
    {page_inner}
  </div>
</body>
</html>"""


def _count_pdf_pages(pdf_path: str) -> int:
    try:
        import fitz
        with fitz.open(pdf_path) as doc:
            return len(doc)
    except Exception:
        return 1


def render_pdf(
    json_path: str,
    out_pdf: str,
    theme_override: str = None,
    photo_override: str = None,
    anonymize: bool = False,
    strict_one_page: bool = True,
    debug_html: bool = False,
    pages_override: int = None,
    accent_override: str = None,
    lang_override: str = None,
):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("tailored_resume.json 根节点必须是 JSON 对象")
    if theme_override:
        data["theme"] = theme_override
    if accent_override:
        data["accent"] = accent_override
    if lang_override:
        data["lang"] = lang_override
    if pages_override in (1, 2):
        data["max_pages"] = pages_override
    max_pages = 2 if int(data.get("max_pages") or 1) >= 2 else 1
    data["max_pages"] = max_pages
    lang = "en" if safe_str(data.get("lang")).lower() == "en" else "zh"

    if photo_override:
        if not isinstance(data.get("basic"), dict):
            data["basic"] = {}
        data["basic"]["photo"] = photo_override

    if anonymize:
        data = anonymize_data(data)

    photo_uri = ""
    if not anonymize and isinstance(data.get("basic"), dict):
        photo_uri = load_safe_photo_data_uri(data["basic"].get("photo"))

    os.makedirs(os.path.dirname(os.path.abspath(out_pdf)), exist_ok=True)
    html_str = build_resume_html(data, photo_uri=photo_uri)

    exe = find_browser_executable()
    launch_kwargs = {"headless": True}
    if exe:
        launch_kwargs["executable_path"] = exe
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        launch_kwargs["args"] = ["--no-sandbox"]

    A4_MAX_PX = 1110
    actual_pages = 1

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(**launch_kwargs)
            try:
                page = browser.new_page(viewport={"width": 794, "height": 1123})
                page.emulate_media(media="print")
                page.set_content(html_str, wait_until="load")

                if max_pages == 1:
                    presets = (
                        [
                            (9.8, 1.44, 10, 6.5, 11, 13),
                            (9.4, 1.38, 8.5, 5.5, 10, 12),
                            (9.0, 1.33, 7.5, 4.5, 9, 11.5),
                            (8.6, 1.28, 6.0, 3.8, 8, 11),
                        ]
                        if safe_str(data.get("theme")).lower() == "compact"
                        else [
                            (10.8, 1.66, 22, 14.0, 18, 16),
                            (10.6, 1.60, 18, 12.0, 16, 15.5),
                            (10.4, 1.55, 15, 10.0, 15, 15),
                            (10.2, 1.51, 13, 9.0,  14, 15),
                            (9.9,  1.46, 11, 7.5,  12.5, 15),
                            (9.6,  1.41, 10, 6.5,  11.5, 14.5),
                            (9.3,  1.37, 8.5, 5.5, 10.5, 14),
                            (9.0,  1.33, 7.5, 4.5, 9.5, 13.5),
                            (8.7,  1.29, 6.5, 4.0, 8.5, 13),
                        ]
                    )
                    used = presets[0]
                    final_h = 0
                    for idx, (fs, lh, sg, ig, pv, ph) in enumerate(presets):
                        page.evaluate(
                            """([fs, lh, sg, ig, pv, ph]) => {
                                const r = document.documentElement.style;
                                r.setProperty('--base-fs', fs + 'pt');
                                r.setProperty('--line-h', String(lh));
                                r.setProperty('--sec-gap', sg + 'px');
                                r.setProperty('--item-gap', ig + 'px');
                                r.setProperty('--pad-v', pv + 'mm');
                                r.setProperty('--pad-h', ph + 'mm');
                            }""",
                            [fs, lh, sg, ig, pv, ph],
                        )
                        final_h = page.evaluate("() => document.getElementById('resumePage').scrollHeight")
                        used = (fs, lh, sg, ig, pv, ph)
                        if safe_str(data.get("theme")).lower() == "sidebar":
                            # For sidebar layout, measure actual main-col & sidebar-col natural content height
                            final_h = page.evaluate(
                                """() => {
                                    const g = document.querySelector('.sidebar-grid');
                                    if (!g) return document.getElementById('resumePage').scrollHeight;
                                    g.style.minHeight = '0px';
                                    const h = g.scrollHeight;
                                    g.style.minHeight = h <= 1110 ? '296mm' : '0px';
                                    return h;
                                }"""
                            )
                        if idx < 2 and len(presets) > 5 and final_h <= 1045:
                            break
                        if (idx >= 2 or len(presets) <= 5) and final_h <= A4_MAX_PX:
                            break

                    if debug_html:
                        dbg_path = os.path.splitext(out_pdf)[0] + ".debug.html"
                        with open(dbg_path, "w", encoding="utf-8") as f:
                            f.write(page.content())

                    page.pdf(
                        path=out_pdf,
                        format="A4",
                        print_background=True,
                        margin={"top": "0mm", "right": "0mm", "bottom": "0mm", "left": "0mm"},
                        prefer_css_page_size=True,
                    )
                    actual_pages = _count_pdf_pages(out_pdf)
                else:
                    presets_2p = [
                        (10.2, 1.54, 14, 9.5),
                        (9.8,  1.48, 12, 8.0),
                        (9.4,  1.42, 10, 6.5),
                        (9.0,  1.36, 8.5, 5.5),
                    ]
                    used = (10.2, 1.54, 14, 9.5, 14, 15)
                    final_h = 0
                    footer_txt = (
                        'Page <span class="pageNumber"></span> / <span class="totalPages"></span>'
                        if lang == "en"
                        else '第 <span class="pageNumber"></span> 页 / 共 <span class="totalPages"></span> 页'
                    )
                    footer_tpl = (
                        '<div style="width:100%;font-size:8.5px;color:#94A3B8;text-align:center;'
                        'font-family:\'Microsoft YaHei\',\'PingFang SC\',sans-serif;">' + footer_txt + "</div>"
                    )
                    side_margin = "0mm" if safe_str(data.get("theme")).lower() in ("executive", "sidebar") else "15mm"
                    for fs, lh, sg, ig in presets_2p:
                        page.evaluate(
                            """([fs, lh, sg, ig]) => {
                                const r = document.documentElement.style;
                                r.setProperty('--base-fs', fs + 'pt');
                                r.setProperty('--line-h', String(lh));
                                r.setProperty('--sec-gap', sg + 'px');
                                r.setProperty('--item-gap', ig + 'px');
                            }""",
                            [fs, lh, sg, ig],
                        )
                        final_h = page.evaluate("() => document.getElementById('resumePage').scrollHeight")
                        used = (fs, lh, sg, ig, 14, 15)
                        page.pdf(
                            path=out_pdf,
                            format="A4",
                            print_background=True,
                            display_header_footer=True,
                            header_template="<div></div>",
                            footer_template=footer_tpl,
                            margin={"top": "14mm", "right": side_margin, "bottom": "16mm", "left": side_margin},
                            prefer_css_page_size=False,
                        )
                        actual_pages = _count_pdf_pages(out_pdf)
                        if actual_pages <= 2:
                            break
                    if debug_html:
                        dbg_path = os.path.splitext(out_pdf)[0] + ".debug.html"
                        with open(dbg_path, "w", encoding="utf-8") as f:
                            f.write(page.content())
            finally:
                browser.close()
    except Exception as e:
        raise RuntimeError(
            f"PDF 渲染失败: {e}\n提示：若本机未检测到 Chrome/Edge，请运行 `playwright install chromium`；若目标 PDF 正在被阅读器打开，请先关闭后重试。"
        )

    print(
        f"OK: rendered {out_pdf} (pages={actual_pages}/{max_pages}, height={final_h}px, font={used[0]}pt, theme={data.get('theme', 'tech')}, accent={data.get('accent', 'default')}, lang={lang}, photo={bool(photo_uri)}, anonymize={anonymize})"
    )
    if (max_pages == 1 and (final_h > A4_MAX_PX or actual_pages > 1)) or (max_pages == 2 and actual_pages > 2):
        print(
            f"[FAIL] 内容页数 ({actual_pages}页) 超出上限 ({max_pages}页 A4)，请精简 bullets 字数后重渲！",
            file=sys.stderr,
        )
        if strict_one_page:
            sys.exit(2)


def main():
    setup_utf8_console()
    ap = argparse.ArgumentParser(description="将 tailored_resume.json 渲染为 1-2 页 A4 ATS 简历 PDF（8 套专业骨架 + 6 种配色 + 中英双语）")
    ap.add_argument("json_path", help="tailored_resume.json 路径")
    ap.add_argument("--out", required=True, help="输出 PDF 路径")
    ap.add_argument("--theme", choices=LAYOUT_CHOICES, default=None, help="8 套版式骨架")
    ap.add_argument("--accent", default=None, help="主题配色: blue|slate|teal|navy|burgundy|indigo 或 #RRGGBB")
    ap.add_argument("--lang", choices=["zh", "en"], default=None, help="简历语言（zh=中文，en=英文外企模式）")
    ap.add_argument("--pages", type=int, choices=[1, 2], default=None, help="目标页数上限（1 或 2）")
    ap.add_argument("--photo", default=None, help="可选一寸证件照本地路径（JPG/PNG/WebP <=5MB）")
    ap.add_argument("--anonymize", action="store_true", help="输出脱敏分享版（全局打码并隐藏证件照）")
    ap.add_argument("--allow-overflow", action="store_true", help="允许超页时不返回非0退出码")
    ap.add_argument("--debug-html", action="store_true", help="额外输出调试用 .debug.html 文件")
    args = ap.parse_args()
    render_pdf(
        args.json_path,
        args.out,
        args.theme,
        args.photo,
        args.anonymize,
        strict_one_page=not args.allow_overflow,
        debug_html=args.debug_html,
        pages_override=args.pages,
        accent_override=args.accent,
        lang_override=args.lang,
    )


if __name__ == "__main__":
    main()
