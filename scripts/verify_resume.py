import argparse
import json
import math
import os
import re
import sys
import unicodedata
import fitz  # PyMuPDF

# Chinese inflation phrases: (word, exclusion_substr, equivalent_raw_evidence_regex)
CN_INFLATION_WORDS = [
    ("精通", None, None),
    ("主导", None, r"(?:主导|牵头|独立负责|全面负责|全权负责|项目负责人|技术负责人|核心负责人)"),
    ("全栈", "安全栈", None),
    ("架构师", None, None),
    ("技术专家", None, None),
    ("从0到1搭建", None, r"(?:从0到1|从零到一)"),
    ("百万级", None, None),
    ("千万级", None, None),
    ("亿级", None, None),
]

DEGREE_GROUPS = [
    ("博士", ("博士", "phd", "ph.d", "doctorate", "dphil", "m.d"), r"(?<![a-z])(?:ph\.?d|m\.?d)(?![a-z])"),
    ("硕士", ("硕士", "研究生", "mba", "mpa", "master", "m.s", "m.sc", "msc", "m.eng", "meng", "m.a"), r"(?<![a-z])(?:m\.?s\.?c?|m\.?a|m\.?eng|mba|mpa)(?![a-z])"),
    ("本科", ("本科", "学士", "bachelor", "b.s", "b.sc", "bsc", "b.eng", "beng", "b.a"), r"(?<![a-z])(?:b\.?s\.?c?|b\.?a|b\.?eng)(?![a-z])"),
    ("大专", ("大专", "专科", "高职", "associate"), None),
]


def _has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", str(text or "")))


def _degree_matches_raw(deg: str, raw_n: str, raw_lower: str = "") -> bool:
    dn = norm(deg)
    if not dn or dn in raw_n:
        return True
    deg_low = unicodedata.normalize("NFKC", str(deg or "")).lower()
    for _, aliases, pat in DEGREE_GROUPS:
        deg_hit = any(a in dn for a in aliases) or (bool(pat) and bool(re.search(pat, deg_low)))
        if deg_hit:
            return any(a in raw_n for a in aliases) or (bool(pat) and bool(re.search(pat, raw_lower)))
    return False


def _company_matches_raw(comp: str, raw_n: str) -> bool:
    cn = norm(comp)
    if not cn or cn in raw_n:
        return True
    core = re.sub(r"[（(][^）)]+[）)]|科技有限公司|信息技术有限公司|股份有限公司|网络科技有限公司|有限公司|集团", "", comp).strip()
    core_n = norm(core)
    return len(core_n) >= 3 and core_n in raw_n
# English boundary-checked inflation tokens (avoids HTTP500 -> P50 false positive!)
EN_INFLATION_REGEX = [
    ("P50", r"(?<![a-z0-9])p50(?![a-z0-9])"),
    ("P95", r"(?<![a-z0-9])p95(?![a-z0-9])"),
    ("P99", r"(?<![a-z0-9])p99(?![a-z0-9])"),
]

FORBIDDEN_BOSS_WORDS = ["定制简历", "针对贵司定制"]
VALID_ASK_STAGES = {"业务/技术面", "HR面/谈薪环节"}

UNIT_MAP = {
    "秒": "s",
    "毫秒": "ms",
    "小时": "h",
    "分钟": "min",
    "万": "w",
    "千": "k",
}


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def safe_dict(v) -> dict:
    return v if isinstance(v, dict) else {}


def safe_list(v) -> list:
    return v if isinstance(v, list) else []


def safe_str(v) -> str:
    return "" if v is None else str(v).strip()


def read_text_multi(path: str) -> str:
    for enc in ("utf-8-sig", "utf-8", "utf-16", "gb18030", "gbk"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    raise RuntimeError(f"无法读取文本文件编码: {path}")


def norm(text: str) -> str:
    s = unicodedata.normalize("NFKC", str(text or "")).lower()
    return re.sub(r"\s+", "", s)


def extract_years(text: str) -> set:
    # Strip phone numbers first so 13820241999 doesn't leak 2024/1999
    cleaned = re.sub(r"1[3-9]\d[\-\s]?\d{4}[\-\s]?\d{4}", "", unicodedata.normalize("NFKC", str(text or "")))
    return set(re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", cleaned))


def normalize_unit_token(tok: str) -> str:
    t = re.sub(r"\s+", "", unicodedata.normalize("NFKC", tok)).lower()
    for zh, en in UNIT_MAP.items():
        if t.endswith(zh):
            return t[:-len(zh)] + en
    return t


def extract_quant_numbers(text: str) -> set:
    cleaned = unicodedata.normalize("NFKC", str(text or ""))
    cleaned = re.sub(r"(\d),(\d{3})\b", r"\1\2", cleaned)
    cleaned = re.sub(r"\[待补充[:：][^\]]+\]", "", cleaned)
    cleaned = re.sub(r"1[3-9]\d[\-\s]?\d{4}[\-\s]?\d{4}", "", cleaned)
    cleaned = re.sub(r"(?<!\d)(?:19|20)\d{2}(?:[\.\-/年]\d{1,2})?", "", cleaned)
    # Suffix-unit numbers (e.g., 62%, 1.8秒, 1.8s, 300条; negative lookbehind avoids K8s -> 8s!)
    suffix = re.findall(
        r"(?<![A-Za-z0-9])\d+(?:\.\d+)?\s*(?:%|倍|万|亿|千|百|小时|分钟|毫秒|秒|ms|min|s|h|天|个|次|条|题|份|套|家|人|k|K|w|W)(?![A-Za-z])",
        cleaned,
    )
    # Prefix-label metrics (e.g., QPS 5000, SLA 99.95%, 并发 2000)
    prefix = re.findall(
        r"(?:qps|tps|dau|mau|rt|sla|并发)\s*[:：]?\s*\d+(?:\.\d+)?%?",
        cleaned,
        flags=re.IGNORECASE,
    )
    out = {normalize_unit_token(m) for m in suffix}
    out |= {re.sub(r"\s+", "", m).lower() for m in prefix}
    # Normalize 条/题 equivalence (300条 <-> 300题)
    expanded = set()
    for x in out:
        if x.endswith("题"):
            expanded.add(x[:-1] + "条")
        else:
            expanded.add(x)
    return expanded


UNIT_DIM = {
    "亿": ("scale", 1e8),
    "万": ("scale", 1e4),
    "w": ("scale", 1e4),
    "千": ("scale", 1e3),
    "k": ("scale", 1e3),
    "百": ("scale", 1e2),
    "小时": ("time", 3600.0),
    "h": ("time", 3600.0),
    "分钟": ("time", 60.0),
    "min": ("time", 60.0),
    "秒": ("time", 1.0),
    "s": ("time", 1.0),
    "毫秒": ("time", 1e-3),
    "ms": ("time", 1e-3),
    "天": ("day", 1.0),
    "个": ("item", 1.0),
    "次": ("times", 1.0),
    "条": ("entry", 1.0),
    "题": ("entry", 1.0),
    "份": ("copy", 1.0),
    "套": ("set", 1.0),
    "家": ("org", 1.0),
    "人": ("person", 1.0),
    "%": ("pct", 1.0),
}


def extract_dim_values(text: str) -> dict:
    """Group numeric values from raw resume by physical/unit dimension for safe derived-ratio checks."""
    cleaned = unicodedata.normalize("NFKC", str(text or ""))
    cleaned = re.sub(r"\[待补充[:：][^\]]+\]", "", cleaned)
    cleaned = re.sub(r"1[3-9]\d[\-\s]?\d{4}[\-\s]?\d{4}", "", cleaned)
    cleaned = re.sub(r"(?<!\d)(?:19|20)\d{2}(?:[\.\-/年]\d{1,2})?", "", cleaned)
    by_dim = {}
    for m in re.finditer(
        r"(\d+(?:\.\d+)?)\s*(%|亿|万|千|百|小时|分钟|毫秒|秒|ms|min|s|h|天|个|次|条|题|份|套|家|人|k|K|w|W)",
        cleaned,
    ):
        num = float(m.group(1))
        unit = m.group(2).lower()
        if unit in UNIT_DIM and num > 0:
            dim, mult = UNIT_DIM[unit]
            by_dim.setdefault(dim, []).append(num * mult)
    return by_dim


def is_derived_quant(tok: str, raw_dim_vals: dict) -> bool:
    """Allow arithmetic ratios & deltas strictly derived from TWO same-dimension raw numbers
    (e.g., 680万/500万 -> 136% or 36% or 180万; 62%->81% -> 19%; 3.6s->1.8s -> 50% or 1.8s)."""
    m = re.match(r"^(\d+(?:\.\d+)?)(%|倍|亿|万|w|千|k|小时|h|分钟|min|秒|s|毫秒|ms)$", tok)
    if not m:
        return False
    val = float(m.group(1))
    kind = m.group(2)

    # 1. Ratio / percentage / percentage-point diff
    if kind in ("%", "倍"):
        for dim, vals in raw_dim_vals.items():
            uniq = sorted(set(vals))
            if len(uniq) < 2:
                continue
            for i in range(len(uniq)):
                for j in range(len(uniq)):
                    if i == j or uniq[i] <= 0:
                        continue
                    a, b = uniq[i], uniq[j]
                    if kind == "%":
                        cands = [b / a * 100.0, abs(b - a) / a * 100.0]
                        if dim == "pct":
                            cands.append(abs(b - a))  # 62% -> 81% => 19% percentage points!
                        tol = max(1.0, abs(val) * 0.015)
                    else:
                        cands = [b / a]
                        tol = max(0.08, abs(val) * 0.02)
                    for c in cands:
                        if abs(c - val) <= tol:
                            return True
        return False

    # 2. Same-dimension absolute delta (e.g., 500万 -> 680万 => 净增 180万; 7小时 -> 4小时 => 减少 3小时)
    if kind in UNIT_DIM:
        target_dim, mult = UNIT_DIM[kind]
        target_val = val * mult
        uniq = sorted(set(raw_dim_vals.get(target_dim, [])))
        if len(uniq) >= 2:
            tol = max(0.05 * mult, abs(target_val) * 0.015)
            for i in range(len(uniq)):
                for j in range(i + 1, len(uniq)):
                    if abs((uniq[j] - uniq[i]) - target_val) <= tol:
                        return True
    return False


def verify(pdf_path: str, json_path: str, raw_path: str = None, report_path: str = None, jd_path: str = None, preview_png: str = None, draft_mode: bool = False, max_pages: int = None) -> int:
    errors = []
    warnings = []
    infos = []

    if not os.path.isfile(pdf_path):
        print(f"[FAIL] PDF 不存在: {pdf_path}")
        return 1
    if not os.path.isfile(json_path):
        print(f"[FAIL] tailored_resume.json 不存在: {json_path}")
        return 1

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            errors.append("tailored_resume.json 根节点不是 JSON 对象")
            data = {}
    except Exception as e:
        errors.append(f"tailored_resume.json 解析失败: {e}")
        data = {}

    if max_pages is None:
        max_pages = 2 if int(data.get("max_pages") or 1) >= 2 else 1

    try:
        with fitz.open(pdf_path) as doc:
            page_count = len(doc)
            full_text = "\n".join(p.get_text("text") for p in doc).strip()
            if preview_png and page_count >= 1:
                os.makedirs(os.path.dirname(os.path.abspath(preview_png)), exist_ok=True)
                doc[0].get_pixmap(dpi=180).save(preview_png)
                if page_count >= 2:
                    stem, ext = os.path.splitext(preview_png)
                    doc[1].get_pixmap(dpi=180).save(f"{stem}_p2{ext or '.png'}")
    except Exception as e:
        print(f"[FAIL] 无法打开或解析 PDF: {e}")
        return 1

    # 1. Page-count check (1-page strict or 2-page senior/academic)
    if page_count < 1 or page_count > max_pages:
        errors.append(f"PDF 页数为 {page_count} 页（要求 ≤ {max_pages} 页 A4！）")

    # 2. ATS selectability check (bilingual zh/en aware)
    is_en_resume = safe_str(data.get("lang")).lower() == "en"
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", full_text))
    latin_words = len(re.findall(r"[A-Za-z]{2,}", full_text))
    if is_en_resume:
        if len(full_text) < 200 or latin_words < 30:
            errors.append(f"ATS 英文文本提取异常（总字数={len(full_text)}, 英文词数={latin_words}）")
    elif len(full_text) < 200 or cjk_chars < 30:
        errors.append(f"ATS 文本提取异常（总字数={len(full_text)}, 中文字数={cjk_chars}）")

    # 3. Artifact leak check
    for bad in ("**", "[object Object]"):
        if bad in full_text:
            errors.append(f"PDF 中存在未渲染残留符号: {bad}")
    if re.search(r"(?:^|[:：]\s*)(?:None|undefined)\b", full_text, re.MULTILINE):
        errors.append("PDF 中检测到疑似程序空值泄露 (None / undefined)")

    # 4. Draft placeholder guard
    todos = re.findall(r"(?:\[待补充[:：][^\]]+\]|待补充|TODO|XX%)", full_text)
    if todos:
        msg = f"正式投递 PDF 中包含未清理占位符 {todos}，严禁直接投递！（仅草稿预览请传 --draft）"
        if draft_mode:
            warnings.append(msg)
        else:
            errors.append(msg)

    # 5. Deep Zero-Hallucination & Anti-Inflation Gate
    if not raw_path or not os.path.isfile(raw_path):
        warnings.append("未提供原始简历 (--raw)，已跳过零编造与防拔高校验！")
    else:
        raw_txt = read_text_multi(raw_path)
        raw_n = norm(raw_txt)
        raw_n_lower = unicodedata.normalize("NFKC", raw_txt).lower()
        tailored_n = norm(full_text)
        tailored_lower = unicodedata.normalize("NFKC", full_text).lower()
        raw_years = extract_years(raw_txt)
        raw_quants = extract_quant_numbers(raw_txt)
        raw_dim_vals = extract_dim_values(raw_txt)
        raw_plain_nums = [
            float(x)
            for x in re.findall(r"\d+(?:\.\d+)?", re.sub(r"(\d),(\d{3})\b", r"\1\2", unicodedata.normalize("NFKC", raw_txt)))
            if float(x) >= 100
        ]
        is_cross_lang_en = safe_str(data.get("lang")).lower() == "en" and _has_cjk(raw_txt)
        cross_lang_exempted = False

        for exp in safe_list(data.get("experience")):
            exp = safe_dict(exp)
            comp = safe_str(exp.get("company"))
            if comp and not _company_matches_raw(comp, raw_n):
                if is_cross_lang_en and not _has_cjk(comp):
                    cross_lang_exempted = True
                else:
                    errors.append(f"零编造拦截：公司名 '{comp}' 未出现在原始简历中！")
            for y in extract_years(safe_str(exp.get("period"))):
                if y not in raw_years:
                    errors.append(f"零编造拦截：工作时间年份 '{y}' 未出现在原始简历中！")

        for edu in safe_list(data.get("education")):
            edu = safe_dict(edu)
            sch = safe_str(edu.get("school"))
            deg = safe_str(edu.get("degree"))
            if sch and norm(sch) not in raw_n:
                if is_cross_lang_en and not _has_cjk(sch):
                    cross_lang_exempted = True
                else:
                    errors.append(f"零编造拦截：学校名 '{sch}' 未出现在原始简历中！")
            if deg and not _degree_matches_raw(deg, raw_n, raw_n_lower):
                errors.append(f"零编造拦截：学历 '{deg}' 未出现在原始简历中！")
            for y in extract_years(safe_str(edu.get("period"))):
                if y not in raw_years:
                    errors.append(f"零编造拦截：教育时间年份 '{y}' 未出现在原始简历中！")
        if cross_lang_exempted:
            infos.append("跨语种翻译模式（中→英）：英文公司/学校译名已免字面比对，仍严格校验年份、学位与量化指标。")

        # Chinese anti-inflation check (with safe exclusions & genuine senior ownership evidence)
        for w, excl, raw_ev in CN_INFLATION_WORDS:
            wn = norm(w)
            t_check = tailored_n.replace(norm(excl), "") if excl else tailored_n
            has_raw_ev = (wn in raw_n) or (bool(raw_ev) and bool(re.search(raw_ev, raw_n)))
            if wn in t_check and not has_raw_ev:
                errors.append(f"防隐性拔高拦截：原简历未出现 '{w}'，定制简历擅自拔高使用了该词！")

        # English boundary-checked anti-inflation (HTTP500 will NOT trigger P50!)
        for label, pat in EN_INFLATION_REGEX:
            if re.search(pat, tailored_lower) and not re.search(pat, raw_n_lower):
                errors.append(f"防隐性拔高拦截：原简历未出现 '{label}'，定制简历擅自拔高使用了该词！")

        # Normalized quant metric diff (with same-dimension derived-ratio awareness)
        cand_new = sorted(q for q in extract_quant_numbers(full_text) if q not in raw_quants)
        derived_ok = []
        truly_new = []
        for q in cand_new:
            m_plain = re.match(r"^(\d+(?:\.\d+)?)(k|w|千|万|亿)$", q)
            plain_ok = False
            if m_plain and m_plain.group(2) in UNIT_DIM:
                target_v = float(m_plain.group(1)) * UNIT_DIM[m_plain.group(2)][1]
                plain_ok = any(abs(n - target_v) <= max(1.0, target_v * 0.01) for n in raw_plain_nums)
            if is_derived_quant(q, raw_dim_vals) or plain_ok:
                derived_ok.append(q)
            else:
                truly_new.append(q)
        if derived_ok:
            infos.append(f"检测到基于原简历同量纲数字换算的衍生指标（已自动放行）: {derived_ok}")
        if truly_new:
            errors.append(f"量化数据一致性拦截：以下量化指标未在原简历中出现（严禁捏造，如为真实数据请先写入原简历）: {truly_new}")

        # Tech-stack hallucination check (English tech tokens in skills / tech_stack)
        tech_blob = " ".join(
            safe_str(safe_dict(s).get("items")) for s in safe_list(data.get("skills"))
        ) + " " + " ".join(
            safe_str(safe_dict(p).get("tech_stack")) for p in safe_list(data.get("projects"))
        )
        tech_tokens = set(re.findall(r"\b[A-Za-z][A-Za-z0-9+#.\-]{1,20}\b", tech_blob))
        ignore_en = {"ai", "api", "rag", "eval", "pdf", "word", "sql", "agent", "prompt", "llm", "cet-6", "code", "review"}
        new_tech = sorted(t for t in tech_tokens if t.lower() not in ignore_en and norm(t) not in raw_n)
        if new_tech:
            warnings.append(f"技能/技术栈中出现原简历未直接提及的英文词（请人工确认未虚构技术栈）: {new_tech}")

    # 6. Report quality & arithmetic gate
    if report_path and os.path.isfile(report_path):
        try:
            with open(report_path, "r", encoding="utf-8") as f:
                rep = json.load(f)
            if not isinstance(rep, dict):
                errors.append("report_data.json 根节点不是 JSON 对象")
                rep = {}
        except Exception as e:
            errors.append(f"report_data.json 解析失败: {e}")
            rep = {}

        # Weighted score arithmetic verification
        dims = safe_list(rep.get("dimensions"))
        w_sum, sc_sum = 0.0, 0.0
        for d in dims:
            d = safe_dict(d)
            wm = re.search(r"\d+(?:\.\d+)?", safe_str(d.get("weight")))
            sm = re.search(r"\d+(?:\.\d+)?", safe_str(d.get("score")))
            if wm and sm:
                w = float(wm.group(0))
                w_sum += w
                sc_sum += w * float(sm.group(0))
        if w_sum > 0:
            calc = round(sc_sum / w_sum, 1)
            given = float(rep.get("overall_score") or 0)
            if abs(calc - given) > 0.11:
                errors.append(f"五维加权总分算术不一致：按权重计算应为 {calc:.1f}，但 overall_score 填了 {given:.1f}")

        # Red-flag ask_stage enum check & JD quote anti-hallucination check
        jd_n = None
        if jd_path and os.path.isfile(jd_path):
            jd_n = re.sub(r"[\s，,。\.；;：:！!？?（）()【】\[\]「」\"'、·\-—/]+", "", unicodedata.normalize("NFKC", read_text_multi(jd_path)).lower())

        for rf in safe_list(rep.get("red_flags")):
            rf = safe_dict(rf)
            stage = safe_str(rf.get("ask_stage"))
            if stage and stage not in VALID_ASK_STAGES:
                errors.append(f"暗坑 ask_stage='{stage}' 不在合法枚举 {sorted(VALID_ASK_STAGES)} 内")
            if jd_n is not None:
                quote = safe_str(rf.get("quote"))
                q_n = re.sub(r"[\s，,。\.；;：:！!？?（）()【】\[\]「」\"'、·\-—/]+", "", unicodedata.normalize("NFKC", quote).lower())
                if q_n and q_n not in jd_n:
                    # Also allow ellipsis-split fragments if each fragment (>=4 chars) exists in JD
                    frags = [f for f in re.split(r"\.{2,}|…+", q_n) if len(f) >= 4]
                    if not frags or not all(f in jd_n for f in frags):
                        errors.append(f"JD暗坑原文核验拦截：引文「{quote}」未出现在目标 JD 原文中（禁止 AI 脑补假暗坑）！")

        # BOSS messages, multi-channel outreach_messages & extra_scripts check
        for bm in safe_list(rep.get("boss_messages")):
            bm = safe_dict(bm)
            msg_txt = safe_str(bm.get("message"))
            if len(msg_txt) > 120:
                errors.append(f"BOSS直聘话术「{bm.get('style')}」长达 {len(msg_txt)} 字，违反 <=120 字红线！")
            for fw in FORBIDDEN_BOSS_WORDS:
                if fw in msg_txt:
                    errors.append(f"BOSS直聘话术包含穿帮词 '{fw}'！")
            if re.search(r"(?:XX|待补充)", msg_txt):
                errors.append(f"BOSS直聘话术包含未替换占位符: {msg_txt}")

        for om in safe_list(rep.get("outreach_messages")):
            om = safe_dict(om)
            chan = safe_str(om.get("channel"))
            msg_txt = safe_str(om.get("message"))
            if "boss" in chan.lower() and len(msg_txt) > 120:
                errors.append(f"多渠道话术({chan}·{om.get('style')})长达 {len(msg_txt)} 字，违反 BOSS <=120 字红线！")
            for fw in FORBIDDEN_BOSS_WORDS:
                if fw in msg_txt:
                    errors.append(f"多渠道话术({chan})包含穿帮词 '{fw}'！")
            if re.search(r"(?:XX|待补充)", msg_txt):
                errors.append(f"多渠道话术({chan})包含未替换占位符: {msg_txt}")

        for ex in safe_list(rep.get("extra_scripts")):
            ex = safe_dict(ex)
            msg_txt = safe_str(ex.get("message"))
            if re.search(r"(?:XX|待补充)", msg_txt):
                errors.append(f"进阶话术「{ex.get('scene')}」包含未替换占位符（易导致复制误发社死），请改为自然表达或引导公式！")

    print(f"=== RESUME VERIFICATION: {os.path.basename(pdf_path)} ===")
    print(f"Pages: {page_count}/{max_pages} | Extractable chars: {len(full_text)} (CJK: {cjk_chars})")
    if preview_png:
        print(f"Preview PNG: {preview_png}")
    for info in infos:
        print(f"[INFO] {info}")
    for w in warnings:
        print(f"[WARN] {w}")
    for e in errors:
        print(f"[FAIL] {e}")

    if errors:
        return 1
    print("[PASS] 页数控制、ATS可读性、零编造、防拔高、算分与话术规范全部验收通过！")
    return 0


def main():
    setup_utf8_console()
    ap = argparse.ArgumentParser(description="校验定制简历 PDF 与诊断报告的完整性、页数合规与零编造红线")
    ap.add_argument("--pdf", required=True)
    ap.add_argument("--json", required=True)
    ap.add_argument("--raw", default=None)
    ap.add_argument("--report", default=None)
    ap.add_argument("--jd", default=None, help="目标 JD 原文路径（核验 red_flags[].quote 真实出自 JD）")
    ap.add_argument("--preview", default=None)
    ap.add_argument("--max-pages", type=int, choices=[1, 2], default=None, help="允许最大页数（默认读取 JSON max_pages，缺省为 1）")
    ap.add_argument("--draft", action="store_true", help="草稿预览模式（允许 [待补充] 占位符）")
    args = ap.parse_args()
    sys.exit(verify(args.pdf, args.json, args.raw, args.report, args.jd, args.preview, args.draft, max_pages=args.max_pages))


if __name__ == "__main__":
    main()
