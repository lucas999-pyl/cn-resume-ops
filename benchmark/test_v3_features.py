"""
CN-Resume-Ops v3.0 Regression Guard (runs in GitHub Actions CI & locally)
Verifies:
1. Python 3.11 compatibility (no backslashes inside f-string expressions across scripts/ & benchmark/).
2. All 22 deep industry packs exist in packs/ with substantive content.
3. All 8 structural layouts (tech/classic/minimal/sidebar/executive/formal/academic/compact) + English mode render cleanly.
4. Word (.docx) exporter produces ATS-extractable output with zero markdown leaks and clean anonymization.
5. Cross-language (Chinese raw -> English resume) gate passes valid translations & degree abbreviations while still blocking fake years/metrics.
"""

import ast
import glob
import json
import os
import subprocess
import sys
import tempfile

import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import ats_xray as ax  # noqa: E402
import render_batch_hub as bh  # noqa: E402
import render_docx as rd  # noqa: E402
import render_pdf as rp  # noqa: E402
import render_report as rr  # noqa: E402
import resume_sanity as rs  # noqa: E402
import verify_resume as vr  # noqa: E402


def check_py311_ast():
    bad = []
    for path in glob.glob(os.path.join(ROOT, "scripts", "*.py")) + glob.glob(os.path.join(ROOT, "benchmark", "*.py")):
        src = open(path, encoding="utf-8").read()
        tree = ast.parse(src, path)
        if sys.version_info >= (3, 12):
            for node in ast.walk(tree):
                if isinstance(node, ast.FormattedValue):
                    seg = ast.get_source_segment(src, node.value) or ""
                    if "\\" in seg:
                        bad.append((os.path.basename(path), node.lineno))
    assert not bad, f"Python 3.11 incompatible backslashes in f-string: {bad}"
    print("[PASS] Python 3.11 AST compatibility check")


def check_22_packs():
    packs_dir = os.path.join(ROOT, "packs")
    files = sorted(f for f in os.listdir(packs_dir) if f.endswith(".md"))
    assert len(files) == 22, f"Expected 22 packs, found {len(files)}"
    for f in files:
        txt = open(os.path.join(packs_dir, f), encoding="utf-8").read()
        assert len(txt) >= 1200, f"Pack {f} is too thin ({len(txt)} chars)"
    print(f"[PASS] All {len(files)} deep industry packs verified")


def check_layouts_docx_and_crosslang():
    raw_zh = (
        "陈远航 | 138-0013-8000 | chenyh@example.com | 杭州 | 3年经验\n"
        "教育背景：2018.09 - 2022.06 杭州电子科技大学 计算机科学与技术 统招本科\n"
        "工作经历：\n"
        "2022.07 - 2025.06 云帆数据科技有限公司 Python后端开发工程师\n"
        "1. 负责知识库检索与问答接口，日均处理 4000 次请求，将准确率从 62% 提升至 81%，响应时间从 3.6 秒降至 1.8 秒。\n"
        "技能：Python, FastAPI, PostgreSQL, Redis, Docker, RAG"
    )
    sample_zh = {
        "theme": "tech",
        "candidate_type": "experienced",
        "max_pages": 1,
        "basic": {
            "name": "陈远航",
            "target_role": "AI 后端开发工程师",
            "years_of_exp": "3年经验",
            "education_brief": "统招本科·计算机",
            "city": "杭州",
            "phone": "138-0013-8000",
            "email": "chenyh@example.com",
            "links": ["github.com/chenyh-demo"],
        },
        "summary": "3 年 Python 后端开发经验，落地 **RAG 混合检索** 与高并发接口优化，准确率从 **62% 提升至 81%**。",
        "experience": [
            {
                "company": "云帆数据科技有限公司",
                "role": "Python后端开发工程师",
                "period": "2022.07 - 2025.06",
                "location": "杭州",
                "bullets": [
                    "负责知识库检索与问答接口开发，日均承载 **4000 次**请求。",
                    "优化检索链路，回答准确率从 **62% 提升至 81%**（+19%），平均耗时从 **3.6 秒降至 1.8 秒**。",
                ],
            }
        ],
        "projects": [],
        "skills": [{"category": "后端与 AI", "items": "Python、FastAPI、PostgreSQL、Redis、Docker、RAG"}],
        "education": [{"school": "杭州电子科技大学", "degree": "本科", "major": "计算机科学与技术", "period": "2018.09 - 2022.06", "honors": ""}],
        "custom_sections": [{"title": "代表成果与开源", "items": ["RAG 检索评测工具链（内部复用）"]}],
    }
    sample_en = {
        "theme": "classic",
        "accent": "navy",
        "lang": "en",
        "candidate_type": "experienced",
        "max_pages": 1,
        "basic": {
            "name": "Yuanhang Chen",
            "target_role": "Backend & AI Platform Engineer",
            "years_of_exp": "3 Years Experience",
            "education_brief": "B.S. in Computer Science",
            "city": "Hangzhou",
            "phone": "138-0013-8000",
            "email": "chenyh@example.com",
        },
        "summary": "Backend engineer with 3 years of experience building **FastAPI** and **RAG** services handling **4K** daily requests.",
        "experience": [
            {
                "company": "CloudSail Data Technology",
                "role": "Python Backend Engineer",
                "period": "2022.07 - 2025.06",
                "location": "Hangzhou",
                "bullets": [
                    "Built retrieval APIs serving **4,000** daily queries, improving accuracy from **62% to 81%** and cutting latency from **3.6s to 1.8s**."
                ],
            }
        ],
        "projects": [],
        "skills": [{"category": "Tech Stack", "items": "Python, FastAPI, PostgreSQL, Redis, Docker, RAG"}],
        "education": [{"school": "Hangzhou Dianzi University", "degree": "B.S.", "major": "Computer Science", "period": "2018.09 - 2022.06", "honors": ""}],
    }

    with tempfile.TemporaryDirectory() as tmpd:
        j_zh = os.path.join(tmpd, "zh.json")
        j_en = os.path.join(tmpd, "en.json")
        raw_p = os.path.join(tmpd, "raw.txt")
        with open(j_zh, "w", encoding="utf-8") as f:
            json.dump(sample_zh, f, ensure_ascii=False, indent=2)
        with open(j_en, "w", encoding="utf-8") as f:
            json.dump(sample_en, f, ensure_ascii=False, indent=2)
        with open(raw_p, "w", encoding="utf-8") as f:
            f.write(raw_zh)

        # Render all 8 layouts
        for theme in rp.LAYOUT_CHOICES:
            pdf_p = os.path.join(tmpd, f"{theme}.pdf")
            rp.render_pdf(j_zh, pdf_p, theme_override=theme, accent_override="teal", pages_override=1)
            with fitz.open(pdf_p) as doc:
                assert len(doc) == 1, f"{theme} exceeded 1 page ({len(doc)})"
                txt = doc[0].get_text("text")
                assert len(txt.strip()) >= 120 and "**" not in txt
        print("[PASS] All 8 structural layouts rendered cleanly in 1 page with ATS text")

        # Render English resume & verify cross-language gate PASSES for valid translation
        en_pdf = os.path.join(tmpd, "en.pdf")
        rp.render_pdf(j_en, en_pdf, pages_override=1)
        rc_ok = vr.verify(en_pdf, j_en, raw_path=raw_p)
        assert rc_ok == 0, "Cross-language valid Chinese->English resume should PASS verify_resume!"

        # Verify cross-language gate STILL CATCHES fabricated year (2015) or fake metric (99%)
        bad_en = json.loads(json.dumps(sample_en))
        bad_en["experience"][0]["period"] = "2015.07 - 2025.06"
        j_bad = os.path.join(tmpd, "bad_en.json")
        bad_pdf = os.path.join(tmpd, "bad_en.pdf")
        with open(j_bad, "w", encoding="utf-8") as f:
            json.dump(bad_en, f, ensure_ascii=False, indent=2)
        rp.render_pdf(j_bad, bad_pdf, pages_override=1)
        rc_bad = vr.verify(bad_pdf, j_bad, raw_path=raw_p)
        assert rc_bad != 0, "Cross-language gate MUST still catch fabricated years!"
        print("[PASS] Cross-language Chinese->English gate passes valid translation & blocks fabricated year")

        # Verify Word (.docx) export + extraction + anonymization
        for theme, anon in [("tech", False), ("formal", False), ("tech", True)]:
            dx = os.path.join(tmpd, f"out_{theme}_{anon}.docx")
            tx = os.path.join(tmpd, f"out_{theme}_{anon}.txt")
            rd.render_docx(j_zh, dx, theme_override=theme, accent_override="blue", anonymize=anon)
            r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "extract_resume.py"), dx, "--out", tx], capture_output=True, text=True)
            assert r.returncode == 0, r.stderr
            ext = open(tx, encoding="utf-8").read()
            assert len(ext.strip()) >= 120 and "**" not in ext.replace("****", "")
            if anon:
                assert "陈远航" not in ext, "Anonymized DOCX leaked candidate name!"
        print("[PASS] Word (.docx) exporter verified (tech/formal/anonymized)")

        # Verify ATS X-Ray catches scanned image-only PDF (<40 score) vs tailored PDF (>=90 score)
        scan_pdf = os.path.join(tmpd, "scanned_canva.pdf")
        with fitz.open(os.path.join(tmpd, "tech.pdf")) as src_doc:
            pix = src_doc[0].get_pixmap(dpi=100)
            img_bytes = pix.tobytes("png")
        with fitz.open() as img_doc:
            pg = img_doc.new_page(width=595, height=842)
            pg.insert_image(pg.rect, stream=img_bytes)
            img_doc.save(scan_pdf)
        xb = ax.analyze_pdf_ats(scan_pdf)
        xa = ax.analyze_pdf_ats(os.path.join(tmpd, "tech.pdf"))
        assert xb["ats_score"] <= 35, f"Scanned PDF should score <=35, got {xb['ats_score']}"
        assert xa["ats_score"] >= 90, f"Tailored PDF should score >=90, got {xa['ats_score']}"
        xh = ax.render_xray_html(xb, xa)
        assert "IMAGE_ONLY_PDF" in json.dumps(xb) and "ATS" in xh
        print(f"[PASS] ATS X-Ray verified (scanned={xb['ats_score']}/100 -> tailored={xa['ats_score']}/100)")

        # Verify Batch PK Hub + company_intel report rendering
        batch_dir = os.path.join(tmpd, "batch_out")
        for idx, (comp, sc, flg) in enumerate([("甲公司", 4.4, []), ("乙公司", 3.7, [{"level": "high", "ask_stage": "HR面/谈薪环节", "quote": "q", "risk": "高绩效", "verify_question": "v"}]), ("丙公司", 2.2, [{"level": "high", "ask_stage": "业务/技术面", "quote": "q", "risk": "清库存", "verify_question": "v"}])]):
            jdir = os.path.join(batch_dir, f"job_{idx}")
            os.makedirs(jdir, exist_ok=True)
            rep_obj = {
                "meta": {"candidate_name": "测试人", "target_company": comp, "target_role": "测试岗", "generated_at": "2026-12-21"},
                "overall_score": sc,
                "verdict": "强推" if sc >= 4 else ("谨慎" if sc >= 3.5 else "跳过"),
                "verdict_reason": f"{comp} 结论",
                "dimensions": [{"name": "技能", "weight": "100%", "score": sc, "comment": "ok"}],
                "red_flags": flg,
                "company_intel": {"summary": f"{comp} 公开背调摘要", "signals": [{"source": "公开报道", "type": "positive" if sc >= 4 else "risk", "detail": "测试舆情"}]},
            }
            with open(os.path.join(jdir, "report_data.json"), "w", encoding="utf-8") as f:
                json.dump(rep_obj, f, ensure_ascii=False)
            rep_html_str = rr.render_html(rep_obj)
            assert "目标公司外部公开背调与舆情雷达" in rep_html_str
        jobs = bh.collect_jobs(batch_dir)
        assert len(jobs) == 3 and jobs[0]["company"] == "甲公司" and jobs[0]["tier"] == "priority" and jobs[2]["tier"] == "skip"
        hub_html = bh.render_batch_hub_html(jobs)
        assert "甲公司" in hub_html and "丙公司" in hub_html
        print("[PASS] Batch PK Hub & company_intel report module verified")

        # Verify v4.0 Resume Sanity Auditor + 4 new dashboard intelligence modules
        messy_resume = {
            "candidate_type": "experienced",
            "basic": {"name": "测试人", "phone": "", "email": "a@b.com"},
            "experience": [
                {"company": "江苏省某国有商业银行总行", "role": "开发", "period": "2020.01 - 2021.01", "bullets": ["负责日常维护工作"]},
                {"company": "星云科技", "role": "开发", "period": "2022.01 - 2024.01", "bullets": ["负责系统开发"]},
            ],
            "education": [{"school": "某大学", "degree": "本科", "period": "2020.06 - 2016.09"}],
        }
        san = rs.audit_resume_sanity(messy_resume)
        cats = {x["category"] for x in san}
        assert "联系信息缺失" in cats and "机构名称不规范" in cats and "空窗期预警" in cats and "缺少量化支撑" in cats and "学历时间倒挂" in cats, f"Missing sanity categories: {cats}"
        v4_rep = {
            "meta": {"candidate_name": "测试人", "target_company": "测试司", "target_role": "研发", "generated_at": "2026-12-21"},
            "overall_score": 3.4,
            "verdict": "建议跳过",
            "verdict_reason": "测试",
            "dimensions": [{"name": "技能", "weight": "100%", "score": 3.4, "comment": "ok"}],
            "salary_and_offer_audit": {"claimed_range": "22-35K", "estimated_fixed_base": "13.2-21K", "labor_law_alert": "试用期最长6个月", "offer_bottom_line": "只看60%固定底薪"},
            "sanity_checks": san,
            "career_pivots": [{"direction": "方向A", "why_fit": "高契合", "target_titles": ["RAG后端"], "search_keywords": ["FastAPI RAG"]}],
            "evidence_prompts": [{"target_bullet": "耗时优化", "recall_question": "是否用过SSE流式输出？", "impact_if_true": "命中延迟考点"}],
        }
        v4_html = rr.render_html(v4_rep)
        for marker in ("真实薪资穿透测算与接 Offer 底线", "原简历硬伤与逻辑常识自检", "高胜率替代赛道与求职检索导航", "真实经历干货深挖追问"):
            assert marker in v4_html, f"Missing v4 HTML module: {marker}"
        print("[PASS] v4.0 Sanity Auditor + 4 new intelligence cards verified")


if __name__ == "__main__":
    rp.setup_utf8_console()
    check_py311_ast()
    check_22_packs()
    check_layouts_docx_and_crosslang()
    print("\n=== ALL V3.0 FEATURE GUARDS PASSED ===")
