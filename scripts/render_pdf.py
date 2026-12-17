import argparse
import base64
import html
import json
import os
import re
import shutil
import sys
from playwright.sync_api import sync_playwright

THEMES = {
    "classic": {
        "primary": "#111827",
        "accent": "#1F2937",
        "muted": "#4B5563",
        "rule": "#111827",
        "tag_bg": "#F3F4F6",
        "tag_fg": "#111827",
    },
    "tech": {
        "primary": "#0F172A",
        "accent": "#1D4ED8",
        "muted": "#475569",
        "rule": "#1D4ED8",
        "tag_bg": "#EFF6FF",
        "tag_fg": "#1E40AF",
    },
    "minimal": {
        "primary": "#18181B",
        "accent": "#0F766E",
        "muted": "#52525B",
        "rule": "#0F766E",
        "tag_bg": "#F0FDFA",
        "tag_fg": "#115E59",
    },
    "formal": {
        "primary": "#0F172A",
        "accent": "#1E3A5F",
        "muted": "#475569",
        "rule": "#1E3A5F",
        "tag_bg": "#F1F5F9",
        "tag_fg": "#1E3A5F",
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


def load_safe_photo_data_uri(photo_path: str) -> str:
    """Safely load a local raster ID photo (JPG/PNG/WebP <= 5MB) as a base64 data URI."""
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
    # Validate magic bytes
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
    safe = re.sub(r"(\[待补充[:：][^\]]+\])", r'<span class="todo-slot">\1</span>', safe)
    return safe


def anonymize_data(data: dict) -> dict:
    """Deeply mask sensitive info across ALL fields + strip ID photo."""
    d = json.loads(json.dumps(data, ensure_ascii=False))
    basic = d.get("basic") if isinstance(d.get("basic"), dict) else {}

    replacements = []
    real_name = safe_str(basic.get("name"))
    masked_name = (real_name[0] + "同学") if real_name else "候选人"
    if real_name:
        replacements.append((real_name, masked_name))

    for idx, exp in enumerate(safe_list(d.get("experience")), 1):
        if isinstance(exp, dict):
            comp = safe_str(exp.get("company"))
            if comp:
                alias = f"某科技公司 {chr(64 + idx)}"
                replacements.append((comp, alias))
                short = re.sub(r"[（(][^）)]+[）)]|科技有限公司|股份有限公司|有限公司", "", comp).strip()
                if len(short) >= 2:
                    replacements.append((short, alias))

    for edu in safe_list(d.get("education")):
        if isinstance(edu, dict):
            sch = safe_str(edu.get("school"))
            if sch:
                replacements.append((sch, "某重点本科高校"))

    # Sort longest-first to avoid partial replacement artifacts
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
        d["basic"].pop("photo", None)  # Never leak personal photo in anonymized mode!
    return d


def build_formal_resume_html(data: dict, photo_uri: str = "") -> str:
    """SOE / Bank / Public-Institution classic bordered single-page Chinese table resume."""
    basic = data.get("basic") if isinstance(data.get("basic"), dict) else {}
    is_campus = safe_str(data.get("candidate_type") or "experienced").lower() == "campus"

    info_pairs = [
        ("姓　　名", safe_str(basic.get("name"))),
        ("求职意向", safe_str(basic.get("target_role"))),
        ("学历背景", safe_str(basic.get("education_brief"))),
        ("工作状态" if not is_campus else "到岗/状态", safe_str(basic.get("years_of_exp") or basic.get("status"))),
        ("政治面貌", safe_str(basic.get("political_status") or basic.get("age"))),
        ("所在城市", safe_str(basic.get("city"))),
        ("联系电话", safe_str(basic.get("phone"))),
        ("电子邮箱", safe_str(basic.get("email"))),
    ]
    # Filter empty pairs gracefully; if odd count, last value cell spans across cleanly (no awkward "—")
    non_empty = [(k, v) for k, v in info_pairs if v]
    rows_count = max(1, (len(non_empty) + 1) // 2)
    basic_rows = []
    for r_i in range(rows_count):
        k1, v1 = non_empty[r_i * 2]
        photo_cell = (
            f'<td class="photo-td" rowspan="{rows_count}"><img class="formal-avatar" src="{photo_uri}" alt="证件照" /></td>'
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
        return sec_block("个人优势", f'<p class="summary">{fmt_inline(s)}</p>') if s else ""

    def render_education():
        edus = [
            e for e in safe_list(data.get("education"))
            if isinstance(e, dict) and (safe_str(e.get("school")) or safe_str(e.get("major")) or safe_str(e.get("degree")))
        ]
        if not edus:
            return ""
        parts = []
        for edu in edus:
            meta = " · ".join(x for x in [safe_str(edu.get("major")), safe_str(edu.get("degree"))] if x)
            honors_str = safe_str(edu.get("honors"))
            honors = f'<div class="edu-honors">{fmt_inline(honors_str)}</div>' if honors_str else ""
            parts.append(
                f'<div class="item"><div class="item-head"><div class="item-left">'
                f'<span class="item-org">{html.escape(safe_str(edu.get("school")))}</span>'
                f'<span class="role-sep">·</span><span class="item-role">{html.escape(meta)}</span>'
                f'</div><div class="item-date">{html.escape(safe_str(edu.get("period")))}</div></div>{honors}</div>'
            )
        return sec_block("教育背景", "".join(parts))

    def render_experience():
        exps = [
            e for e in safe_list(data.get("experience"))
            if isinstance(e, dict) and (safe_str(e.get("company")) or safe_str(e.get("role")) or any(safe_str(b) for b in safe_list(e.get("bullets"))))
        ]
        if not exps:
            return ""
        parts = []
        for exp in exps:
            bullets = "".join(f"<li>{fmt_inline(b)}</li>" for b in safe_list(exp.get("bullets")) if safe_str(b))
            loc = f" · {html.escape(safe_str(exp.get('location')))}" if safe_str(exp.get("location")) else ""
            parts.append(
                f'<div class="item"><div class="item-head"><div class="item-left">'
                f'<span class="item-org">{html.escape(safe_str(exp.get("company")))}</span>'
                f'<span class="role-sep">·</span><span class="item-role">{html.escape(safe_str(exp.get("role")))}</span>'
                f'</div><div class="item-date">{html.escape(safe_str(exp.get("period")))}{loc}</div></div>'
                f'<ul class="bullets">{bullets}</ul></div>'
            )
        return sec_block("实习经历" if is_campus else "工作经历", "".join(parts))

    def render_projects():
        prjs = [
            p for p in safe_list(data.get("projects"))
            if isinstance(p, dict) and (safe_str(p.get("name")) or any(safe_str(b) for b in safe_list(p.get("bullets"))))
        ]
        if not prjs:
            return ""
        parts = []
        for prj in prjs:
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
        return sec_block("核心项目", "".join(parts))

    def render_skills():
        sks = safe_list(data.get("skills"))
        if not sks:
            return ""
        rows = []
        for sk in sks:
            if isinstance(sk, dict):
                cat = safe_str(sk.get("category"))
                val = safe_str(sk.get("items"), sep="、")
                if cat and val:
                    rows.append(f'<div class="skill-row"><span class="skill-cat">{html.escape(cat)}：</span>{fmt_inline(val)}</div>')
                elif val:
                    rows.append(f'<div class="skill-row">{fmt_inline(val)}</div>')
            elif safe_str(sk):
                rows.append(f'<div class="skill-row">{fmt_inline(sk)}</div>')
        if not rows:
            return ""
        return sec_block("专业技能与资格证书", f'<div class="skills-box">{"".join(rows)}</div>')

    def render_custom_sections():
        csecs = [c for c in safe_list(data.get("custom_sections")) if isinstance(c, dict)]
        if not csecs:
            return ""
        blocks = []
        for cs in csecs:
            title = safe_str(cs.get("title")) or "附加信息"
            items = safe_list(cs.get("items"))
            if not items:
                continue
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
            body_parts = []
            if rich_items:
                body_parts.append("".join(rich_items))
            if str_bullets:
                body_parts.append(f'<ul class="bullets">{"".join(str_bullets)}</ul>')
            if body_parts:
                blocks.append(sec_block(title, "".join(body_parts)))
        return "".join(blocks)

    order = (
        [render_education, render_summary, render_experience, render_projects, render_skills, render_custom_sections]
        if is_campus
        else [render_summary, render_experience, render_projects, render_skills, render_education, render_custom_sections]
    )
    body_rows = "".join(fn() for fn in order)
    is_multi = int(data.get("max_pages") or 1) >= 2
    page_css = (
        "@page { size: A4 portrait; margin: 13mm 14mm 15mm 14mm; }"
        if is_multi
        else "@page { size: A4 portrait; margin: 0; }"
    )
    body_w_css = "width: 100%;" if is_multi else "width: 210mm;"
    page_pad_css = "width: 100%; padding: 0;" if is_multi else "width: 210mm; padding: var(--pad-v) var(--pad-h);"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>{html.escape(safe_str(basic.get('name')) or '个人简历')} - 个人简历</title>
<style>
  {page_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --primary: #0F172A;
    --accent: #1E3A5F;
    --muted: #475569;
    --base-fs: 10.0pt;
    --line-h: 1.48;
    --sec-gap: 10px;
    --item-gap: 7px;
    --pad-v: 13mm;
    --pad-h: 14mm;
  }}
  html, body {{
    {body_w_css} background: #FFFFFF; color: var(--primary);
    font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", "Noto Sans SC", "Source Han Sans SC", sans-serif;
    font-size: var(--base-fs); line-height: var(--line-h);
    font-variant-numeric: tabular-nums;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }}
  .page {{ {page_pad_css} }}
  .doc-title {{
    text-align: center; font-size: 16.5pt; font-weight: 800; letter-spacing: 8px;
    color: var(--accent); margin-bottom: 10px;
  }}
  table.formal-grid {{
    width: 100%; border-collapse: collapse; border: 1.5px solid #1E3A5F;
  }}
  table.formal-grid th, table.formal-grid td {{
    border: 1px solid #94A3B8; padding: 5.5px 9px; vertical-align: middle; text-align: left;
  }}
  th.lbl {{
    width: 14%; background: #F1F5F9; color: #1E3A5F; font-weight: 700; text-align: center;
    white-space: nowrap; font-size: 9.2pt;
  }}
  td.val {{ width: 29%; color: #0F172A; font-size: 9.4pt; overflow-wrap: anywhere; }}
  td.photo-td {{ width: 14%; text-align: center; padding: 4px; background: #FFFFFF; }}
  .formal-avatar {{ width: 23mm; height: 31mm; object-fit: cover; border-radius: 2px; display: block; margin: 0 auto; }}
  th.sec-band {{
    background: #E2E8F0; color: #1E3A5F; font-weight: 800; font-size: 10.2pt;
    letter-spacing: 2px; padding: 4.5px 10px; border-top: 1.2px solid #1E3A5F;
  }}
  td.sec-cell {{ padding: 8px 11px; vertical-align: top; }}
  .summary {{ text-align: justify; color: #1F2937; }}
  .item {{ margin-bottom: var(--item-gap); break-inside: avoid; page-break-inside: avoid; }}
  .item:last-child {{ margin-bottom: 0; }}
  .item-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin-bottom: 3px; }}
  .item-left {{ display: flex; align-items: baseline; flex-wrap: wrap; gap: 5px; }}
  .item-org {{ font-weight: 700; color: #0F172A; }}
  .role-sep {{ color: #94A3B8; }}
  .item-role {{ font-weight: 600; color: #334155; font-size: 9.5pt; }}
  .stack-pill {{ font-size: 8.2pt; font-weight: 600; background: #F1F5F9; color: #1E3A5F; padding: 1px 6px; border-radius: 3px; margin-left: 4px; }}
  .item-date {{ font-size: 9pt; color: var(--muted); white-space: nowrap; flex-shrink: 0; }}
  .bullets {{ padding-left: 16px; }}
  .bullets li {{ margin-bottom: 2.5px; text-align: justify; overflow-wrap: anywhere; }}
  .bullets li:last-child {{ margin-bottom: 0; }}
  strong {{ font-weight: 700; color: #0F172A; }}
  .todo-slot {{ background: #FEF3C7; color: #B45309; padding: 0 3px; font-weight: 700; }}
  .skills-box {{ display: flex; flex-direction: column; gap: 3px; }}
  .skill-cat {{ font-weight: 700; color: #1E3A5F; }}
  .edu-honors {{ font-size: 9.1pt; color: var(--muted); margin-top: 2px; }}
</style>
</head>
<body>
  <div class="page" id="resumePage">
    <div class="doc-title">个人简历</div>
    <table class="formal-grid">
      {''.join(basic_rows)}
      {body_rows}
    </table>
  </div>
</body>
</html>"""


def build_resume_html(data: dict, photo_uri: str = "") -> str:
    theme_name = safe_str(data.get("theme") or "tech").lower()
    if theme_name == "formal":
        return build_formal_resume_html(data, photo_uri=photo_uri)
    t = THEMES.get(theme_name, THEMES["tech"])
    basic = data.get("basic") if isinstance(data.get("basic"), dict) else {}
    candidate_type = safe_str(data.get("candidate_type") or "experienced").lower()
    is_campus = candidate_type == "campus"

    # Clean 2-line semantic header (ZERO trailing | or orphan links!)
    row1_parts = [
        html.escape(safe_str(basic.get(k)))
        for k in ("years_of_exp", "education_brief", "age", "city", "status", "expected_salary", "political_status")
        if safe_str(basic.get(k))
    ]
    row2_parts = [
        html.escape(safe_str(basic.get(k)))
        for k in ("phone", "email")
        if safe_str(basic.get(k))
    ]
    for lnk in safe_list(basic.get("links")):
        val = safe_str(lnk)
        if val:
            row2_parts.append(html.escape(val))

    row1_html = ' <span class="sep">·</span> '.join(row1_parts)
    row2_html = ' <span class="sep">·</span> '.join(row2_parts)
    target_role = safe_str(basic.get("target_role"))
    target_html = f'<div class="target-role">求职意向：{html.escape(target_role)}</div>' if target_role else ""
    photo_html = f'<img class="avatar" src="{photo_uri}" alt="证件照" />' if photo_uri else ""

    def render_summary():
        s = safe_str(data.get("summary"))
        if not s:
            return ""
        return f"""
        <section class="sec">
          <h2 class="sec-title">核心优势</h2>
          <p class="summary">{fmt_inline(s)}</p>
        </section>"""

    def render_education():
        edus = [
            e for e in safe_list(data.get("education"))
            if isinstance(e, dict) and (safe_str(e.get("school")) or safe_str(e.get("major")) or safe_str(e.get("degree")))
        ]
        if not edus:
            return ""
        edu_html = []
        for edu in edus:
            honors_str = safe_str(edu.get("honors"))
            honors = f'<div class="edu-honors">{fmt_inline(honors_str)}</div>' if honors_str else ""
            meta = " · ".join(x for x in [safe_str(edu.get("major")), safe_str(edu.get("degree"))] if x)
            meta_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(meta)}</span>' if meta else ""
            edu_html.append(f"""
            <div class="item edu-item">
              <div class="item-head">
                <div class="item-left">
                  <span class="item-org">{html.escape(safe_str(edu.get('school')))}</span>
                  {meta_html}
                </div>
                <div class="item-date">{html.escape(safe_str(edu.get('period')))}</div>
              </div>
              {honors}
            </div>""")
        return f"""
        <section class="sec edu-sec">
          <h2 class="sec-title">教育背景</h2>
          {''.join(edu_html)}
        </section>"""

    def render_experience():
        exps = [
            e for e in safe_list(data.get("experience"))
            if isinstance(e, dict) and (safe_str(e.get("company")) or safe_str(e.get("role")) or any(safe_str(b) for b in safe_list(e.get("bullets"))))
        ]
        if not exps:
            return ""
        title = "实习经历" if is_campus else "工作经历"
        items_html = []
        for exp in exps:
            bullets = "".join(f"<li>{fmt_inline(b)}</li>" for b in safe_list(exp.get("bullets")) if safe_str(b))
            loc_str = safe_str(exp.get("location"))
            loc = f" · {html.escape(loc_str)}" if loc_str else ""
            role_str = safe_str(exp.get("role"))
            role_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(role_str)}</span>' if role_str else ""
            items_html.append(f"""
            <div class="item">
              <div class="item-head">
                <div class="item-left">
                  <span class="item-org">{html.escape(safe_str(exp.get('company')))}</span>
                  {role_html}
                </div>
                <div class="item-date">{html.escape(safe_str(exp.get('period')))}{loc}</div>
              </div>
              <ul class="bullets">{bullets}</ul>
            </div>""")
        return f"""
        <section class="sec">
          <h2 class="sec-title">{title}</h2>
          {''.join(items_html)}
        </section>"""

    def render_projects():
        prjs = [
            p for p in safe_list(data.get("projects"))
            if isinstance(p, dict) and (safe_str(p.get("name")) or any(safe_str(b) for b in safe_list(p.get("bullets"))))
        ]
        if not prjs:
            return ""
        proj_html = []
        for prj in prjs:
            bullets = "".join(f"<li>{fmt_inline(b)}</li>" for b in safe_list(prj.get("bullets")) if safe_str(b))
            stack_str = safe_str(prj.get("tech_stack"))
            stack = f'<span class="stack-pill">{html.escape(stack_str)}</span>' if stack_str else ""
            role_str = safe_str(prj.get("role"))
            role_html = f'<span class="role-sep">·</span><span class="item-role">{html.escape(role_str)}</span>' if role_str else ""
            proj_html.append(f"""
            <div class="item">
              <div class="item-head">
                <div class="item-left">
                  <span class="item-org">{html.escape(safe_str(prj.get('name')))}</span>
                  {role_html}
                  {stack}
                </div>
                <div class="item-date">{html.escape(safe_str(prj.get('period')))}</div>
              </div>
              <ul class="bullets">{bullets}</ul>
            </div>""")
        return f"""
        <section class="sec">
          <h2 class="sec-title">核心项目</h2>
          {''.join(proj_html)}
        </section>"""

    def render_skills():
        sks = safe_list(data.get("skills"))
        if not sks:
            return ""
        sk_rows = []
        for sk in sks:
            if isinstance(sk, dict):
                cat = safe_str(sk.get("category"))
                val = safe_str(sk.get("items"), sep="、")
                if cat and val:
                    sk_rows.append(
                        f'<div class="skill-row"><span class="skill-cat">{html.escape(cat)}：</span>'
                        f'<span class="skill-val">{fmt_inline(val)}</span></div>'
                    )
                elif val:
                    sk_rows.append(f'<div class="skill-row"><span class="skill-val">{fmt_inline(val)}</span></div>')
            else:
                val = safe_str(sk)
                if val:
                    sk_rows.append(f'<div class="skill-row"><span class="skill-val">{fmt_inline(val)}</span></div>')
        if not sk_rows:
            return ""
        return f"""
        <section class="sec">
          <h2 class="sec-title">专业技能</h2>
          <div class="skills-box">{''.join(sk_rows)}</div>
        </section>"""

    def render_custom_sections():
        csecs = [c for c in safe_list(data.get("custom_sections")) if isinstance(c, dict)]
        if not csecs:
            return ""
        out_html = []
        for cs in csecs:
            title = safe_str(cs.get("title")) or "附加信息"
            items = safe_list(cs.get("items"))
            if not items:
                continue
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
            body_parts = []
            if rich_items:
                body_parts.append("".join(rich_items))
            if str_bullets:
                body_parts.append(f'<ul class="bullets">{"".join(str_bullets)}</ul>')
            if body_parts:
                out_html.append(f"""
        <section class="sec">
          <h2 class="sec-title">{html.escape(title)}</h2>
          {''.join(body_parts)}
        </section>""")
        return "".join(out_html)

    order = (
        [render_education, render_summary, render_experience, render_projects, render_skills, render_custom_sections]
        if is_campus
        else [render_summary, render_experience, render_projects, render_skills, render_education, render_custom_sections]
    )
    sections_html = "".join(fn() for fn in order)
    is_multi = int(data.get("max_pages") or 1) >= 2
    page_css = (
        "@page { size: A4 portrait; margin: 14mm 15mm 16mm 15mm; }"
        if is_multi
        else "@page { size: A4 portrait; margin: 0; }"
    )
    body_w_css = "width: 100%;" if is_multi else "width: 210mm;"
    page_pad_css = "width: 100%; padding: 0;" if is_multi else "width: 210mm; padding: var(--pad-v) var(--pad-h);"

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<title>{html.escape(safe_str(basic.get('name')) or '简历')} - {html.escape(target_role)}</title>
<style>
  {page_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  :root {{
    --primary: {t['primary']};
    --accent: {t['accent']};
    --muted: {t['muted']};
    --rule: {t['rule']};
    --tag-bg: {t['tag_bg']};
    --tag-fg: {t['tag_fg']};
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
    font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Microsoft YaHei UI", "Noto Sans CJK SC", "Noto Sans SC", "Source Han Sans SC", "WenQuanYi Micro Hei", -apple-system, sans-serif;
    font-size: var(--base-fs);
    line-height: var(--line-h);
    font-variant-numeric: tabular-nums;
    -webkit-print-color-adjust: exact;
    print-color-adjust: exact;
  }}
  .page {{
    {page_pad_css}
  }}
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
  .header-top {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
  }}
  .name {{
    font-size: 20pt;
    font-weight: 800;
    letter-spacing: 1px;
    color: var(--primary);
    line-height: 1.15;
  }}
  .target-role {{
    font-size: 11.2pt;
    font-weight: 700;
    color: var(--accent);
  }}
  .contact-line {{
    margin-top: 4.5px;
    font-size: 9.1pt;
    color: var(--muted);
    line-height: 1.38;
    overflow-wrap: anywhere;
  }}
  .contact-line.facts {{
    color: #334155;
    font-weight: 500;
  }}
  .sep {{ margin: 0 5px; color: #CBD5E1; font-weight: 400; }}
  .header.has-photo .header-top {{
    justify-content: flex-start;
    gap: 14px;
  }}
  .header.has-photo {{
    align-items: flex-end;
  }}
  .avatar {{
    width: 24mm;
    height: 32mm;
    object-fit: cover;
    border-radius: 4px;
    border: 1px solid #E2E8F0;
    flex-shrink: 0;
  }}
  .sec {{ margin-bottom: var(--sec-gap); }}
  .sec:last-child {{ margin-bottom: 0; }}
  .edu-sec {{ break-inside: avoid; page-break-inside: avoid; }}
  .sec-title {{
    font-size: 10.9pt;
    font-weight: 800;
    color: var(--accent);
    border-bottom: 1px solid #E2E8F0;
    padding-bottom: 3px;
    margin-bottom: 7px;
    letter-spacing: 0.6px;
    break-after: avoid;
    page-break-after: avoid;
  }}
  .summary {{ color: #1F2937; text-align: justify; overflow-wrap: anywhere; }}
  .item {{ margin-bottom: var(--item-gap); break-inside: avoid; page-break-inside: avoid; }}
  .item:last-child {{ margin-bottom: 0; }}
  .item-head {{
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 10px;
    margin-bottom: 3.5px;
  }}
  .item-left {{
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 5px;
  }}
  .item-org {{ font-weight: 700; font-size: 10.3pt; color: var(--primary); }}
  .role-sep {{ color: #94A3B8; font-weight: 400; margin: 0 1px; }}
  .item-role {{ font-weight: 600; color: #334155; font-size: 9.7pt; }}
  .stack-pill {{
    font-size: 8.3pt;
    font-weight: 600;
    background: var(--tag-bg);
    color: var(--tag-fg);
    padding: 1px 6px;
    border-radius: 3px;
    margin-left: 4px;
  }}
  .item-date {{ font-size: 9.1pt; color: var(--muted); white-space: nowrap; flex-shrink: 0; }}
  .bullets {{ padding-left: 16px; }}
  .bullets li {{
    margin-bottom: 3px;
    color: #1F2937;
    text-align: justify;
    overflow-wrap: anywhere;
    word-break: break-word;
  }}
  .bullets li:last-child {{ margin-bottom: 0; }}
  strong {{ font-weight: 700; color: var(--primary); }}
  .todo-slot {{
    background: #FEF3C7; color: #B45309; padding: 0 3px; border-radius: 2px; font-weight: 700;
  }}
  .skills-box {{ display: flex; flex-direction: column; gap: 3.5px; }}
  .skill-cat {{ font-weight: 700; color: var(--primary); }}
  .skill-val {{ color: #1F2937; overflow-wrap: anywhere; }}
  .edu-honors {{ font-size: 9.3pt; color: var(--muted); margin-top: 2px; }}
</style>
</head>
<body>
  <div class="page" id="resumePage">
    <header class="header{' has-photo' if photo_uri else ''}">
      <div class="header-main">
        <div class="header-top">
          <div class="name">{html.escape(safe_str(basic.get('name')))}</div>
          {target_html}
        </div>
        {f'<div class="contact-line facts">{row1_html}</div>' if row1_html else ''}
        {f'<div class="contact-line">{row2_html}</div>' if row2_html else ''}
      </div>
      {photo_html}
    </header>
    {sections_html}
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


def render_pdf(json_path: str, out_pdf: str, theme_override: str = None, photo_override: str = None, anonymize: bool = False, strict_one_page: bool = True, debug_html: bool = False, pages_override: int = None):
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("tailored_resume.json 根节点必须是 JSON 对象")
    if theme_override:
        data["theme"] = theme_override
    if pages_override in (1, 2):
        data["max_pages"] = pages_override
    max_pages = 2 if int(data.get("max_pages") or 1) >= 2 else 1
    data["max_pages"] = max_pages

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
                    # Bidirectional auto-fit: handles BOTH concise (campus/2yr) AND dense (6yr+) resumes gracefully
                    presets = [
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
                    used = presets[3]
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
                        if idx < 2 and final_h <= 1045:
                            break
                        if idx >= 2 and final_h <= A4_MAX_PX:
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
                    # Comfortable 2-page A4 layout with clean margins & subtle page-number footer
                    presets_2p = [
                        (10.2, 1.54, 14, 9.5),
                        (9.8,  1.48, 12, 8.0),
                        (9.4,  1.42, 10, 6.5),
                        (9.0,  1.36, 8.5, 5.5),
                    ]
                    used = (10.2, 1.54, 14, 9.5, 14, 15)
                    final_h = 0
                    footer_tpl = (
                        '<div style="width:100%;font-size:8.5px;color:#94A3B8;text-align:center;'
                        'font-family:\'Microsoft YaHei\',\'PingFang SC\',sans-serif;">'
                        '第 <span class="pageNumber"></span> 页 / 共 <span class="totalPages"></span> 页</div>'
                    )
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
                            margin={"top": "14mm", "right": "15mm", "bottom": "16mm", "left": "15mm"},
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
        f"OK: rendered {out_pdf} (pages={actual_pages}/{max_pages}, height={final_h}px, font={used[0]}pt, theme={data.get('theme', 'tech')}, photo={bool(photo_uri)}, anonymize={anonymize})"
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
    ap = argparse.ArgumentParser(description="将 tailored_resume.json 渲染为 1-2 页 A4 中文 ATS 简历 PDF")
    ap.add_argument("json_path", help="tailored_resume.json 路径")
    ap.add_argument("--out", required=True, help="输出 PDF 路径")
    ap.add_argument("--theme", choices=["classic", "tech", "minimal", "formal"], default=None)
    ap.add_argument("--pages", type=int, choices=[1, 2], default=None, help="目标页数上限（1=单页严格自适应，2=资深/学术双页）")
    ap.add_argument("--photo", default=None, help="可选一寸证件照本地路径（JPG/PNG/WebP <=5MB）")
    ap.add_argument("--anonymize", action="store_true", help="输出脱敏分享版（全局打码并隐藏证件照）")
    ap.add_argument("--allow-overflow", action="store_true", help="允许超页时不返回非0退出码")
    ap.add_argument("--debug-html", action="store_true", help="额外输出调试用 .debug.html 文件")
    args = ap.parse_args()
    render_pdf(
        args.json_path, args.out, args.theme, args.photo, args.anonymize,
        strict_one_page=not args.allow_overflow, debug_html=args.debug_html, pages_override=args.pages
    )


if __name__ == "__main__":
    main()
