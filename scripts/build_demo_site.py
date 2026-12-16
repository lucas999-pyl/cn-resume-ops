import json
import os
import shutil
import subprocess
import sys
import fitz

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
SCRIPTS = os.path.join(ROOT, "scripts")
BENCH = os.path.join(ROOT, "benchmark")
PY = sys.executable

# Realistic target JDs for the non-programmer benchmark cases (matching their reports 100%)
CASE_JDS = {
    "c01_newmedia_docx": """岗位名称：小红书增长运营（消费品/美妆方向）
公司：星芒消费品牌（上海·静安区）
薪资：12-20K（底薪+高额提成，需随时响应热点）

岗位职责：
1. 负责品牌小红书官号与矩阵号日常内容策划、爆文笔记打造及封面点击率（CTR）优化；
2. 搭建 KOC/KOL 达人投放与置换合作体系，追踪投放 ROI 与私域引流成本；
3. 使用千瓜/灰豚等工具进行竞品爆文拆解与数据复盘。

任职要求：
1. 本科及以上学历，2 年以上消费品/美妆小红书增长运营经验，有万赞爆文实绩者优先；
2. 熟悉小红书社区规则与违禁词避坑，对数据敏感，结果导向。""",
    "c02_sales_photo": """岗位名称：政企大客户经理（KA）
公司：华东数智集团（北京·朝阳区）
薪资：22-35K + 季度回款提成

岗位职责：
1. 负责华北区政务与制造业中大型客户 SaaS 数字化解决方案开拓，完成年度回款指标；
2. 维护既有 KA 客户关系，提升年度续费率并推动二期模块增购；
3. 协同售前团队完成政企招投标方案宣讲与高层商务谈判。

任职要求：
1. 本科及以上学历，3 年以上 B2B 政企大客户销售经验，具备 500 万以上年度回款实绩者优先；
2. 熟悉 SPIN 顾问式销售与政企招投标流程，适应高频出差。""",
    "c03_campus_soe": """岗位名称：总行金融管培生（2027届校招）
公司：某股份制银行总行（南京）
薪资：总行标准校招薪酬体系（六险二金）

岗位职责：
1. 轮岗参与总行公司金融部、授信审批部、金融市场部核心业务；
2. 协助开展制造业与重点行业企业财务尽职调查、授信报告撰写及宏观行业研究。

任职要求：
1. 2027 届国内外重点高校金融、经济、财会相关专业硕士研究生，中共党员优先；
2. 成绩优异（GPA 排名前 20%），通过 CFA / CPA 或银行/证券从业资格者优先；
3. 具备国有行/股份行总行或头部券商实习经历，英语 CET-6 以上。""",
    "c04_design_pdf_lowfit": """岗位名称：3D 引擎视觉与 WebGL 交互设计师
公司：某 3D 工业软件公司（深圳·南山区）
薪资：25-40K·14薪

岗位职责：
1. 负责工业数字孪生平台 3D 场景视觉风格设定、模型资产渲染与 WebGL 实时光影调优；
2. 协同图形引擎研发团队落地 Three.js / Unity 实时交互动效与着色器规范。

任职要求：
1. 本科及以上学历，3 年以上 3D 视觉或工业软件设计经验；
2. 精通 Blender / C4D / Unreal 或 Three.js，必须提供 3D 渲染与实时引擎作品集。""",
}


def ensure_cases_ready():
    """Ensure benchmark cases exist locally before packaging docs."""
    c01_json = os.path.join(BENCH, "c01_newmedia_docx", "report_data.json")
    if not os.path.isfile(c01_json):
        subprocess.run([PY, os.path.join(BENCH, "run_benchmark.py")], check=True)


def render_png_pair(json_path: str, out_prefix: str, theme: str, photo: str = None):
    assets_dir = os.path.join(DOCS, "assets")
    os.makedirs(assets_dir, exist_ok=True)
    tmp_pdf = out_prefix + ".pdf"
    tmp_anon = out_prefix + "_anon.pdf"

    cmd1 = [PY, os.path.join(SCRIPTS, "render_pdf.py"), json_path, "--out", tmp_pdf, "--theme", theme]
    if photo and os.path.isfile(photo):
        cmd1 += ["--photo", photo]
    subprocess.run(cmd1, check=True, stdout=subprocess.DEVNULL)

    cmd2 = [PY, os.path.join(SCRIPTS, "render_pdf.py"), json_path, "--out", tmp_anon, "--theme", theme, "--anonymize"]
    if photo and os.path.isfile(photo):
        cmd2 += ["--photo", photo]
    subprocess.run(cmd2, check=True, stdout=subprocess.DEVNULL)

    png1 = os.path.join(assets_dir, os.path.basename(out_prefix) + ".png")
    png2 = os.path.join(assets_dir, os.path.basename(out_prefix) + "_anon.png")
    with fitz.open(tmp_pdf) as d:
        d[0].get_pixmap(dpi=160).save(png1)
    with fitz.open(tmp_anon) as d:
        d[0].get_pixmap(dpi=160).save(png2)
    os.remove(tmp_pdf)
    os.remove(tmp_anon)
    return "assets/" + os.path.basename(png1), "assets/" + os.path.basename(png2)


def build_site():
    ensure_cases_ready()
    reports_dir = os.path.join(DOCS, "reports")
    os.makedirs(reports_dir, exist_ok=True)

    photo_sample = os.path.join(BENCH, "sample_id_photo.jpg")
    ai_dir = os.path.join(ROOT, "output", "某AISaaS科技公司_AI_Agent应用开发工程师_20261210")

    case_specs = [
        {
            "id": "ai_backend",
            "tab_label": "AI Agent 研发",
            "tag": "3.8分 · 抓出3个高危暗坑",
            "verdict_type": "warn",
            "theme": "tech",
            "theme_label": "tech · 深海蓝社招",
            "summary_note": "核心技术栈命中但缺 SFT/K8s；门禁拦截“熟悉→精通”与“平均→P50”隐性拔高，并揭露 JD 一人三岗、高绩效压薪与 1.5 年项目空窗。",
            "raw_path": os.path.join(ROOT, "examples", "sample_raw_resume.txt"),
            "jd_text": open(os.path.join(ROOT, "examples", "sample_target_jd.txt"), encoding="utf-8").read(),
            "resume_json": os.path.join(ai_dir, "tailored_resume.json"),
            "report_json": os.path.join(ai_dir, "report_data.json"),
            "photo": None,
        },
        {
            "id": "newmedia_ops",
            "tab_label": "小红书增长运营",
            "tag": "4.4分 · 强烈建议投递",
            "verdict_type": "good",
            "theme": "minimal",
            "theme_label": "minimal · 雅致青灰",
            "summary_note": "从真实 .docx（含页眉与表格）无损提取；首屏直出 12 篇万赞与 CTR 4.1%→8.2% 实绩，并提示核实底薪提成与热点加班调休。",
            "raw_path": os.path.join(BENCH, "c01_newmedia_docx", "raw.txt"),
            "jd_text": CASE_JDS["c01_newmedia_docx"],
            "resume_json": os.path.join(BENCH, "c01_newmedia_docx", "tailored_resume.json"),
            "report_json": os.path.join(BENCH, "c01_newmedia_docx", "report_data.json"),
            "photo": None,
        },
        {
            "id": "campus_bank",
            "tab_label": "国企/银行校招",
            "tag": "4.6分 · 经典表格+证件照",
            "verdict_type": "good",
            "theme": "formal",
            "theme_label": "formal · 国企经典表格",
            "summary_note": "自动切换 campus 校招模式（教育背景置顶 + 实习经历命名），使用国企银行最爱的深蓝灰表格式单页排版，支持中共党员与一寸证件照。",
            "raw_path": os.path.join(BENCH, "c03_campus_soe", "raw.txt"),
            "jd_text": CASE_JDS["c03_campus_soe"],
            "resume_json": os.path.join(BENCH, "c03_campus_soe", "tailored_resume.json"),
            "report_json": os.path.join(BENCH, "c03_campus_soe", "report_data.json"),
            "photo": photo_sample,
        },
        {
            "id": "design_skip",
            "tab_label": "UI设计（低分劝退）",
            "tag": "2.6分 · 建议跳过止损",
            "verdict_type": "bad",
            "theme": "minimal",
            "theme_label": "minimal · 止损演示",
            "summary_note": "反盲目海投演示：从 .pdf 提取 2D UI 简历对比 3D WebGL 岗 JD，雷达图直接塌陷至 2.6 分并给出“建议跳过”止损决策，不忽悠硬投。",
            "raw_path": os.path.join(BENCH, "c04_design_pdf_lowfit", "raw.txt"),
            "jd_text": CASE_JDS["c04_design_pdf_lowfit"],
            "resume_json": os.path.join(BENCH, "c04_design_pdf_lowfit", "tailored_resume.json"),
            "report_json": os.path.join(BENCH, "c04_design_pdf_lowfit", "report_data.json"),
            "photo": None,
        },
        {
            "id": "b2b_sales",
            "tab_label": "B2B 政企大客户销售",
            "tag": "4.5分 · 680万回款+证件照",
            "verdict_type": "good",
            "theme": "classic",
            "theme_label": "classic · 商务黑灰",
            "summary_note": "非技术大客户销售实测：采用沉稳商务黑灰模板 + 右上角标准一寸照，精准突出 680 万回款、132% 完成率与 91% 续费率。",
            "raw_path": os.path.join(BENCH, "c02_sales_photo", "raw.txt"),
            "jd_text": CASE_JDS["c02_sales_photo"],
            "resume_json": os.path.join(BENCH, "c02_sales_photo", "tailored_resume.json"),
            "report_json": os.path.join(BENCH, "c02_sales_photo", "report_data.json"),
            "photo": photo_sample,
        },
    ]

    cases_payload = []
    for sp in case_specs:
        rep_html = os.path.join(reports_dir, f"case_{sp['id']}.html")
        rep_md = os.path.join(reports_dir, f"case_{sp['id']}.md")
        subprocess.run([PY, os.path.join(SCRIPTS, "render_report.py"), sp["report_json"], "--html", rep_html, "--md", rep_md], check=True, stdout=subprocess.DEVNULL)
        os.remove(rep_md)

        tmp_prefix = os.path.join(DOCS, "assets", f"case_{sp['id']}")
        img_main, img_anon = render_png_pair(sp["resume_json"], tmp_prefix, sp["theme"], sp["photo"])

        raw_txt = open(sp["raw_path"], "r", encoding="utf-8").read().strip()
        cases_payload.append({
            "id": sp["id"],
            "tab_label": sp["tab_label"],
            "tag": sp["tag"],
            "verdict_type": sp["verdict_type"],
            "theme_label": sp["theme_label"],
            "summary_note": sp["summary_note"],
            "report_url": f"reports/case_{sp['id']}.html",
            "img_main": img_main,
            "img_anon": img_anon,
            "raw_resume": raw_txt,
            "target_jd": sp["jd_text"].strip(),
        })
        print(f"Built Live Demo case: {sp['id']} -> {rep_html} & {img_main}")

    index_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>CN-Resume-Ops · 5大行业全链路求职分析在线体验</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans SC", -apple-system, sans-serif;
    background: #F1F5F9; color: #0F172A; line-height: 1.6;
  }}
  .hero {{
    background: linear-gradient(135deg, #0F172A 0%, #1E293B 55%, #0F3460 100%);
    color: #F8FAFC; padding: 36px 20px 30px; text-align: center;
  }}
  .hero-inner {{ max-width: 1080px; margin: 0 auto; }}
  .badges {{ display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }}
  .badge {{
    font-size: 12px; font-weight: 700; padding: 4px 12px; border-radius: 999px;
    background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.18); color: #E2E8F0;
  }}
  .badge.green {{ background: rgba(16,185,129,0.2); border-color: rgba(52,211,153,0.4); color: #6EE7B7; }}
  .hero h1 {{ font-size: 30px; font-weight: 900; letter-spacing: -0.5px; margin-bottom: 8px; }}
  .hero p {{ font-size: 15px; color: #CBD5E1; max-width: 780px; margin: 0 auto 18px; }}
  .cmd-row {{ display: flex; justify-content: center; align-items: center; gap: 10px; flex-wrap: wrap; }}
  .cmd-box {{
    display: inline-flex; align-items: center; gap: 10px; background: rgba(2,6,23,0.75);
    border: 1px solid rgba(56,189,248,0.35); border-radius: 10px; padding: 8px 12px 8px 16px;
    font-family: Consolas, Menlo, monospace; font-size: 13.5px; color: #38BDF8;
  }}
  .cmd-btn {{
    border: none; background: #2563EB; color: #FFF; padding: 5px 12px; border-radius: 7px;
    font-size: 12px; font-weight: 700; cursor: pointer; font-family: inherit;
  }}
  .cmd-btn:hover {{ background: #1D4ED8; }}
  .gh-link {{
    padding: 9px 16px; border-radius: 9px; background: #FFFFFF; color: #0F172A;
    font-weight: 800; font-size: 13px; text-decoration: none;
  }}
  .gh-link:hover {{ background: #E2E8F0; }}
  .studio-link {{
    padding: 9px 18px; border-radius: 9px; background: linear-gradient(135deg, #10B981, #059669); color: #FFFFFF;
    font-weight: 800; font-size: 13.5px; text-decoration: none; box-shadow: 0 6px 18px rgba(16,185,129,0.32);
  }}
  .studio-link:hover {{ filter: brightness(1.08); }}

  .main {{ max-width: 1180px; margin: 22px auto 64px; padding: 0 16px; }}
  .case-selector-title {{
    font-size: 13.5px; font-weight: 800; color: #475569; margin-bottom: 10px; text-align: center;
    letter-spacing: 0.4px;
  }}
  .case-grid {{
    display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px; margin-bottom: 18px;
  }}
  @media (max-width: 960px) {{ .case-grid {{ grid-template-columns: repeat(2, 1fr); }} }}
  .case-btn {{
    text-align: left; background: #FFFFFF; border: 1.5px solid #CBD5E1; border-radius: 12px;
    padding: 12px 14px; cursor: pointer; transition: all 0.15s;
    display: flex; flex-direction: column; gap: 5px;
  }}
  .case-btn:hover {{ border-color: #2563EB; transform: translateY(-1px); }}
  .case-btn.active {{
    background: #0F172A; color: #FFFFFF; border-color: #0F172A;
    box-shadow: 0 10px 24px rgba(15,23,42,0.18);
  }}
  .case-btn .cname {{ font-size: 14.5px; font-weight: 800; }}
  .case-btn .ctag {{ font-size: 12px; font-weight: 700; padding: 2px 8px; border-radius: 6px; align-self: flex-start; }}
  .ctag.good {{ background: #ECFDF5; color: #047857; }}
  .ctag.warn {{ background: #FFFBEB; color: #B45309; }}
  .ctag.bad {{ background: #FEF2F2; color: #B91C1C; }}
  .case-btn.active .ctag.good {{ background: rgba(16,185,129,0.22); color: #6EE7B7; }}
  .case-btn.active .ctag.warn {{ background: rgba(245,158,11,0.22); color: #FCD34D; }}
  .case-btn.active .ctag.bad {{ background: rgba(239,68,68,0.24); color: #FCA5A5; }}

  .case-banner {{
    background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 14px; padding: 14px 20px;
    margin-bottom: 16px; display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  }}
  .case-note {{ font-size: 14px; color: #334155; font-weight: 600; flex: 1; min-width: 260px; }}
  .view-tabs {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .vtab {{
    border: 1.5px solid #CBD5E1; background: #F8FAFC; color: #334155; padding: 8px 16px;
    border-radius: 10px; font-size: 13.5px; font-weight: 800; cursor: pointer;
  }}
  .vtab.active {{ background: #1D4ED8; color: #FFFFFF; border-color: #1D4ED8; }}

  .view-panel {{ display: none; }}
  .view-panel.active {{ display: block; }}

  .report-frame {{
    width: 100%; height: 1180px; border: 1px solid #CBD5E1; border-radius: 16px;
    background: #F8FAFC; box-shadow: 0 12px 32px rgba(15,23,42,0.07);
  }}

  .compare-grid {{
    display: grid; grid-template-columns: 440px 1fr; gap: 18px; align-items: start;
  }}
  @media (max-width: 960px) {{ .compare-grid {{ grid-template-columns: 1fr; }} }}
  .io-col {{ display: flex; flex-direction: column; gap: 14px; }}
  .io-card {{
    background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 14px; overflow: hidden;
    box-shadow: 0 6px 18px rgba(15,23,42,0.04);
  }}
  .io-head {{
    background: #F8FAFC; border-bottom: 1px solid #E2E8F0; padding: 10px 16px;
    font-size: 13px; font-weight: 800; color: #1E293B; display: flex; justify-content: space-between; align-items: center;
  }}
  .io-head span.sub {{ font-size: 11.5px; font-weight: 600; color: #64748B; }}
  .io-pre {{
    padding: 14px 16px; font-family: "PingFang SC", "Microsoft YaHei", monospace;
    font-size: 12.5px; line-height: 1.62; color: #334155; white-space: pre-wrap;
    max-height: 410px; overflow-y: auto;
  }}
  .pdf-card {{
    background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 14px; padding: 16px 18px 22px;
    box-shadow: 0 10px 28px rgba(15,23,42,0.06);
  }}
  .pdf-bar {{
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    margin-bottom: 14px; padding-bottom: 10px; border-bottom: 1px solid #E2E8F0;
  }}
  .pdf-bar .title {{ font-size: 14px; font-weight: 800; color: #0F172A; }}
  .anon-toggle {{ display: flex; gap: 6px; }}
  .mini-pill {{
    border: 1px solid #CBD5E1; background: #F8FAFC; color: #334155; padding: 5px 12px;
    border-radius: 999px; font-size: 12px; font-weight: 700; cursor: pointer;
  }}
  .mini-pill.active {{ background: #0F172A; color: #FFF; border-color: #0F172A; }}
  .pdf-img {{
    width: 100%; border: 1px solid #CBD5E1; border-radius: 6px;
    box-shadow: 0 12px 32px rgba(15,23,42,0.10); display: block;
  }}
  footer {{ text-align: center; padding: 20px; color: #64748B; font-size: 13px; }}
  footer a {{ color: #1D4ED8; text-decoration: none; font-weight: 700; }}
</style>
</head>
<body>
  <section class="hero">
    <div class="hero-inner">
      <div class="badges">
        <span class="badge green">v2.0 · 100% 本地隐私 · 零上传</span>
        <span class="badge">5 大行业规则包 + 7 项零编造门禁</span>
        <span class="badge">1–2 页自适应 ATS 中文 PDF</span>
        <span class="badge">零安装纯浏览器在线 Studio</span>
      </div>
      <h1>CN-Resume-Ops · 5 大行业全链路实测在线体验</h1>
      <p>不只是简历模板！任选下方 1 个行业真实样本，完整查看<strong>「原始简历 + 目标岗位 JD ⟶ 五维雷达排雷作战看板 + 靶向定制 PDF + 一键脱敏版」</strong>端到端产出，或直接打开零安装在线 Studio 免费排版导出 PDF。</p>
      <div class="cmd-row">
        <a class="studio-link" href="studio.html">✨ 免安装在线 Studio（浏览器直接排版导 PDF）</a>
        <div class="cmd-box">
          <span id="installCmd">npx skills add Lucas999-Pyl/cn-resume-ops -g -y</span>
          <button class="cmd-btn" onclick="copyInstall(this)">复制安装命令</button>
        </div>
        <a class="gh-link" href="https://github.com/Lucas999-Pyl/cn-resume-ops" target="_blank" rel="noopener">GitHub 源码 / Star</a>
      </div>
    </div>
  </section>

  <main class="main">
    <div class="case-selector-title">第 1 步：选择一个真实行业案例（每份均包含该岗位专属的匹配体检、暗坑排雷、BOSS 话术与定制 PDF）</div>
    <div class="case-grid" id="caseGrid"></div>

    <div class="case-banner">
      <div class="case-note" id="caseNote"></div>
      <div class="view-tabs">
        <button class="vtab active" id="vtab-compare" onclick="switchView('compare')">输入(原简历+JD) ⟶ 定制单页 PDF</button>
        <button class="vtab" id="vtab-report" onclick="switchView('report')">交互式《求职作战看板》(含雷达图/话术)</button>
      </div>
    </div>

    <!-- View 1: End-to-End Input (Raw Resume + Target JD) -> Tailored 1-Page PDF -->
    <div id="view-compare" class="view-panel active">
      <div class="compare-grid">
        <div class="io-col">
          <div class="io-card">
            <div class="io-head"><span>输入 1 · 原始简历文本</span><span class="sub">直接从 .docx / .pdf / .txt 提取</span></div>
            <pre class="io-pre" id="rawPre"></pre>
          </div>
          <div class="io-card">
            <div class="io-head"><span>输入 2 · 目标岗位 JD</span><span class="sub">BOSS直聘 / 校招官网原文</span></div>
            <pre class="io-pre" id="jdPre"></pre>
          </div>
        </div>
        <div class="pdf-card">
          <div class="pdf-bar">
            <span class="title" id="pdfTitle">输出 · 靶向定制单页 A4 中文 PDF</span>
            <div class="anon-toggle">
              <button class="mini-pill active" id="btnFormal" onclick="setAnon(false)">正式投递版</button>
              <button class="mini-pill" id="btnAnon" onclick="setAnon(true)">一键脱敏分享版</button>
            </div>
          </div>
          <img class="pdf-img" id="pdfImg" src="" alt="靶向定制单页 PDF 预览" />
        </div>
      </div>
    </div>

    <!-- View 2: Full Interactive Battle Dashboard for THIS exact case -->
    <div id="view-report" class="view-panel">
      <iframe class="report-frame" id="reportFrame" src="" title="求职作战看板交互演示"></iframe>
    </div>
  </main>

  <footer>
    由 <a href="https://github.com/Lucas999-Pyl/cn-resume-ops" target="_blank" rel="noopener">Lucas999-Pyl/cn-resume-ops</a> 开源驱动 · 本地运行不上传任何个人简历
  </footer>

<script>
const CASES = {json.dumps(cases_payload, ensure_ascii=False)};
let curCase = CASES[0];
let curView = 'compare';
let showAnon = false;

function renderCaseButtons() {{
  const grid = document.getElementById('caseGrid');
  grid.innerHTML = '';
  CASES.forEach(c => {{
    const btn = document.createElement('button');
    btn.className = 'case-btn' + (c.id === curCase.id ? ' active' : '');
    btn.innerHTML = `<span class="cname">${{c.tab_label}}</span><span class="ctag ${{c.verdict_type}}">${{c.tag}}</span>`;
    btn.onclick = () => selectCase(c.id);
    grid.appendChild(btn);
  }});
}}

function selectCase(id) {{
  curCase = CASES.find(x => x.id === id) || CASES[0];
  showAnon = false;
  renderCaseButtons();
  updateCaseUI();
}}

function updateCaseUI() {{
  document.getElementById('caseNote').textContent = curCase.summary_note;
  document.getElementById('rawPre').textContent = curCase.raw_resume;
  document.getElementById('jdPre').textContent = curCase.target_jd;
  document.getElementById('pdfTitle').textContent = `输出 · 靶向定制单页 PDF（${{curCase.theme_label}}）`;
  document.getElementById('pdfImg').src = showAnon ? curCase.img_anon : curCase.img_main;
  document.getElementById('btnFormal').classList.toggle('active', !showAnon);
  document.getElementById('btnAnon').classList.toggle('active', showAnon);
  document.getElementById('reportFrame').src = curCase.report_url;
}}

function setAnon(flag) {{
  showAnon = flag;
  document.getElementById('pdfImg').src = showAnon ? curCase.img_anon : curCase.img_main;
  document.getElementById('btnFormal').classList.toggle('active', !showAnon);
  document.getElementById('btnAnon').classList.toggle('active', showAnon);
}}

function switchView(v) {{
  curView = v;
  document.getElementById('vtab-compare').classList.toggle('active', v === 'compare');
  document.getElementById('vtab-report').classList.toggle('active', v === 'report');
  document.getElementById('view-compare').classList.toggle('active', v === 'compare');
  document.getElementById('view-report').classList.toggle('active', v === 'report');
}}

function copyInstall(btn) {{
  const txt = document.getElementById('installCmd').innerText;
  const ok = () => {{ btn.innerText = '✓ 已复制'; setTimeout(() => btn.innerText = '复制安装命令', 1500); }};
  if (navigator.clipboard && window.isSecureContext) {{
    navigator.clipboard.writeText(txt).then(ok);
  }} else {{
    const ta = document.createElement('textarea');
    ta.value = txt; document.body.appendChild(ta); ta.select();
    document.execCommand('copy'); document.body.removeChild(ta); ok();
  }}
}}

renderCaseButtons();
updateCaseUI();
</script>
</body>
</html>"""

    with open(os.path.join(DOCS, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)
    print("OK: rebuilt interactive 5-industry Live Demo -> docs/index.html")


if __name__ == "__main__":
    build_site()
