import csv
import json
import os
import subprocess
import sys
import fitz
import docx
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(ROOT, "benchmark")
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import render_pdf as _rp
PY = sys.executable


def setup_utf8():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def make_synthetic_id_photo(path: str):
    """Create a realistic clean blue-background 1-inch ID photo placeholder JPG for testing."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = Image.new("RGB", (295, 413), (59, 130, 206))
    draw = ImageDraw.Draw(img)
    # Subtle studio silhouette
    draw.ellipse((98, 72, 197, 186), fill=(241, 214, 192))
    draw.pieslice((35, 210, 260, 440), 180, 360, fill=(30, 41, 59))
    draw.polygon([(125, 225), (170, 225), (147, 290)], fill=(255, 255, 255))
    img.save(path, "JPEG", quality=92)


def make_docx_resume(path: str, header_text: str, body_paragraphs: list, table_rows: list):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = header_text
    for p in body_paragraphs:
        d.add_paragraph(p)
    if table_rows:
        tbl = d.add_table(rows=len(table_rows), cols=len(table_rows[0]))
        for r_i, row in enumerate(table_rows):
            for c_i, val in enumerate(row):
                tbl.rows[r_i].cells[c_i].text = val
    d.save(path)


def make_pdf_resume(path: str, text_lines: list):
    """Create a realistic text-based Chinese PDF resume via Chrome/Playwright for round-trip PDF extraction test."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    from playwright.sync_api import sync_playwright
    html_body = "".join(f"<p style='margin:6px 0;font-size:11pt;'>{l}</p>" for l in text_lines)
    html = f"<html><body style='font-family:Microsoft YaHei,sans-serif;padding:24px;'>{html_body}</body></html>"
    with sync_playwright() as p:
        exe = _rp.find_browser_executable()
        kw = {"headless": True}
        if exe:
            kw["executable_path"] = exe
        b = p.chromium.launch(**kw)
        pg = b.new_page()
        pg.set_content(html)
        pg.pdf(path=path, format="A4")
        b.close()


def build_cases():
    os.makedirs(BENCH, exist_ok=True)
    photo_path = os.path.join(BENCH, "sample_id_photo.jpg")
    make_synthetic_id_photo(photo_path)

    # Case 1: 新媒体运营 (.docx with header + table!)
    c1_docx = os.path.join(BENCH, "c01_ops_raw.docx")
    make_docx_resume(
        c1_docx,
        "苏婉 | 手机：137-0011-2233 | 邮箱：suwan_ops@example.com | 上海",
        [
            "求职意向：新媒体内容运营 / 小红书增长运营（2年经验，在职随时到岗）",
            "工作经历",
            "2024.04 - 至今  悦己美妆（上海）有限公司  小红书内容运营",
            "负责品牌小红书官号与矩阵号日常选题、图文排版与达人投放，累计产出 12 篇万赞爆文，单篇最高点赞 3.4 万，账号半年涨粉 2.8 万。",
            "优化封面点击率与评论区置顶钩子，将笔记平均点击率（CTR）从 4.1% 提升至 8.2%，私域引流成本降低 35%。",
            "2023.06 - 2024.03  青橙传媒有限公司  新媒体运营专员",
            "负责 3 个母婴与家居垂类账号的选题策划与数据复盘，执行 40+ 次 KOC 置换合作，投放平均 ROI 达 3.2。",
            "专业技能：熟练使用剪映、Canva、秀米、千瓜数据、灰豚数据、Excel 数据透视表；熟悉小红书社区规则与违禁词避坑。",
        ],
        [
            ["教育背景", "2019.09 - 2023.06", "上海师范大学", "新闻学 · 本科"],
            ["在校荣誉", "校级一等奖学金", "大学生广告艺术大赛省二等奖", "英语 CET-6"],
        ],
    )

    # Case 4: UI/UX Designer (.pdf real input!)
    c4_pdf = os.path.join(BENCH, "c04_design_raw.pdf")
    make_pdf_resume(
        c4_pdf,
        [
            "陆知行 | UI/UX 交互设计师 | 136-0099-7788 | luzhixing_ux@example.com | 深圳",
            "教育背景：2018.09 - 2022.06  广州美术学院  数字媒体艺术  本科",
            "工作经历：",
            "2023.05 - 至今  轻舟出行科技有限公司  高级 UI/UX 设计师",
            "负责 App 端首页、下单链路与会员中心改版，重构 12 个核心交互流程，推动下单转化率提升 14%，客诉率下降 22%。",
            "搭建并维护团队 Figma Design System 组件库，沉淀 180 个标准化组件，设计交付效率提升 40%。",
            "2022.07 - 2023.04  微光互娱有限公司  UI 设计师",
            "参与社交 App 日常活动页与图标体系设计，配合前端完成 iOS/Android 双端切图标注与走查。",
            "专业技能：熟练使用 Figma、Sketch、MasterGo、Photoshop、After Effects；了解基础 HTML/CSS 规范。",
        ],
    )

    cases = [
        {
            "id": "c01_newmedia_docx",
            "domain": "新媒体/小红书运营 (.docx)",
            "raw_file": c1_docx,
            "photo": None,
            "resume": {
                "theme": "minimal",
                "candidate_type": "experienced",
                "basic": {
                    "name": "苏婉",
                    "target_role": "小红书增长运营",
                    "years_of_exp": "2年经验",
                    "education_brief": "统招本科·新闻学",
                    "city": "上海",
                    "status": "在职（随时到岗）",
                    "phone": "137-0011-2233",
                    "email": "suwan_ops@example.com",
                    "links": [],
                },
                "summary": "2 年消费品牌小红书内容与达人投放经验，累计产出 **12 篇万赞爆文**（单篇最高 **3.4 万赞**），半年实现官号涨粉 **2.8 万**，擅长封面 CTR 优化与 KOC 矩阵投放。",
                "experience": [
                    {
                        "company": "悦己美妆（上海）有限公司",
                        "role": "小红书内容运营",
                        "period": "2024.04 - 至今",
                        "location": "上海",
                        "bullets": [
                            "负责品牌小红书官号与矩阵号选题策划、图文排版及达人建联，累计产出 **12 篇万赞爆文**，单篇最高点赞 **3.4 万**，半年涨粉 **2.8 万**。",
                            "通过 A/B 封面测试与评论区置顶钩子优化，将笔记平均点击率（CTR）从 **4.1% 提升至 8.2%**，私域引流成本降低 **35%**。",
                        ],
                    },
                    {
                        "company": "青橙传媒有限公司",
                        "role": "新媒体运营专员",
                        "period": "2023.06 - 2024.03",
                        "location": "上海",
                        "bullets": [
                            "负责 3 个母婴及家居垂类账号选题与数据复盘，落地 **40+ 次** KOC 置换合作，投放平均 ROI 达 **3.2**。",
                        ],
                    },
                ],
                "projects": [],
                "skills": [
                    {"category": "内容与数据工具", "items": "熟练使用剪映、Canva、秀米、千瓜数据、灰豚数据、Excel 数据透视表"},
                    {"category": "平台与合规", "items": "熟悉小红书社区推荐机制、爆文拆解与违禁词避坑；英语 CET-6"},
                ],
                "education": [
                    {"school": "上海师范大学", "degree": "本科", "major": "新闻学", "period": "2019.09 - 2023.06", "honors": "校级一等奖学金 · 大学生广告艺术大赛省二等奖"}
                ],
            },
            "report": {
                "meta": {"candidate_name": "苏婉", "target_company": "星芒消费品牌", "target_role": "小红书增长运营", "generated_at": "2026-12-10"},
                "overall_score": 4.4,
                "verdict": "强烈建议投递",
                "verdict_reason": "美妆消费品小红书爆文、CTR 翻倍与 KOC 投放经验高度匹配，建议直接投递并在 HR 面核实绩效底薪比例。",
                "dimensions": [
                    {"name": "核心技能命中率", "weight": "30%", "score": 4.5, "comment": "爆文选题、千瓜/灰豚分析、KOC 投放全命中。"},
                    {"name": "业务场景契合度", "weight": "25%", "score": 4.6, "comment": "同属美妆消费品小红书增长赛道。"},
                    {"name": "职级年限匹配", "weight": "20%", "score": 4.2, "comment": "2 年经验完全符合专员/资深专员要求。"},
                    {"name": "量化成果稀缺度", "weight": "15%", "score": 4.4, "comment": "12 篇万赞、CTR 4.1%→8.2%、引流降本 35% 数据扎实。"},
                    {"name": "硬性门槛合规度", "weight": "10%", "score": 4.3, "comment": "本科、上海同城、随时到岗。"},
                ],
                "red_flags": [
                    {"level": "medium", "ask_stage": "HR面/谈薪环节", "quote": "底薪+高额提成，需随时响应热点", "risk": "底薪可能偏低且周末追热点易隐性加班。", "verify_question": "想确认下咱们岗位的固定底薪与提成考核口径，以及周末热点值班是否有调休安排？"}
                ],
                "gaps_and_placeholders": [{"gap": "缺少聚光付费投流百万级消耗经验", "action": "面试时诚实说明过往以自然流+KOC置换为主，重点展示低成本拉新能力。"}],
                "diff_highlights": [{"section": "核心优势", "before": "无摘要", "after": "首屏直出 12 篇万赞与 CTR 翻倍数据", "why": "运营岗 HR 6 秒必看爆文与转化硬数据。"}],
                "boss_messages": [
                    {"style": "发给 HR", "message": "您好，在上海看小红书增长运营机会。2 年消费品经验，累计 12 篇万赞爆文，CTR 从 4.1% 做到 8.2%，随时可到岗，方便发份简历您看看吗？"},
                    {"style": "发给业务负责人", "message": "您好，看到咱们在招小红书增长。我刚操盘美妆号半年涨粉 2.8 万、引流成本降 35%，也做过 40+ 次 KOC 投放（ROI 3.2），方便聊聊打法吗？"},
                    {"style": "极简破冰", "message": "您好！上海 2 年小红书运营，有 12 篇万赞与美妆增长实绩，方便发简历了解一下吗？"},
                ],
                "extra_scripts": [
                    {"scene": "已读不回 24h 捞人", "message": "您好，补充下我整理过美妆赛道 12 篇万赞爆文复盘表，如果岗位还在推进欢迎交流~"},
                ],
                "interview_qa": [
                    {"question": "你的 CTR 从 4.1% 提到 8.2%，具体改了封面哪几个要素？", "trap": "验证爆文是不是运气。", "star_outline": "拆解标题痛点前置、对比图构图与评论区置顶提问三步迭代。", "follow_up": "如果投流后 CTR 掉回 4% 怎么排查？", "red_line": "只讲真实 A/B 测过的变量。"}
                ],
            },
        },
        {
            "id": "c02_sales_photo",
            "domain": "B2B大客户销售 (一寸照+4年)",
            "raw_file": os.path.join(BENCH, "c02_sales_raw.txt"),
            "raw_text": """周明轩
男 | 29岁 | 135-8899-6655 | zhoumx_sales@example.com | 北京 | 4年B2B大客户销售经验
教育背景：2015.09 - 2019.06 首都经济贸易大学 市场营销 本科
工作经历：
2022.05 - 至今  华信企服科技有限公司  政企大客户经理（北京）
1. 负责华北区制造业与政务客户 SaaS 数字化解决方案开拓，2025 年度完成回款 680 万元，年度业绩完成率 132%，团队排名第 1。
2. 独立维护 35 家 KA 核心客户，平均客单价 45 万元，年度续费率保持在 91% 以上，成功推动 6 家老客户增购二期模块。
3. 协同售前顾问完成 18 次招投标方案宣讲与高层商务谈判，缩短大单成交周期约 20%。
2020.06 - 2022.04  智联云数科技有限公司  客户经理
1. 负责中小企业 CRM 产品电销与面访转化，连续 4 个季度超额完成业绩目标，累计签约客户 85 家，回款 210 万元。
2. 建立线索分级跟进表，将商机到签约转化率从 12% 提升至 19%。
专业技能：熟悉 SPIN 顾问式销售、政企招投标全流程、CRM（纷享销客/Salesforce）、商务谈判与大客户关系维护；持有 C1 驾照，适应高频出差。""",
            "photo": photo_path,
            "resume": {
                "theme": "classic",
                "candidate_type": "experienced",
                "basic": {
                    "name": "周明轩",
                    "target_role": "政企大客户经理（KA）",
                    "years_of_exp": "4年经验",
                    "education_brief": "统招本科·市场营销",
                    "age": "29岁",
                    "city": "北京",
                    "phone": "135-8899-6655",
                    "email": "zhoumx_sales@example.com",
                    "links": [],
                },
                "summary": "4 年 B2B 政企与 SaaS 大客户销售经验，2025 年回款 **680 万元**（完成率 **132%**，团队第 1）；深耕华北区 **35 家 KA 客户**，续费率 **91%+**，熟悉招投标与高层谈判。",
                "experience": [
                    {
                        "company": "华信企服科技有限公司",
                        "role": "政企大客户经理",
                        "period": "2022.05 - 至今",
                        "location": "北京",
                        "bullets": [
                            "负责华北区制造业与政务客户数字化方案开拓，2025 年度实现回款 **680 万元**、业绩完成率 **132%**，位列团队第 1。",
                            "独立维护 **35 家** KA 核心客户，平均客单价 **45 万元**，年度续费率 **91%+**，推动 **6 家**老客户完成二期模块增购。",
                            "协同售前完成 **18 次**招投标宣讲与高层商务谈判，将大单成交周期缩短约 **20%**。",
                        ],
                    },
                    {
                        "company": "智联云数科技有限公司",
                        "role": "客户经理",
                        "period": "2020.06 - 2022.04",
                        "location": "北京",
                        "bullets": [
                            "负责中小企业 CRM 客户开拓与面访转化，连续 **4 个季度**超额达标，累计签约 **85 家**、回款 **210 万元**。",
                            "梳理线索分级跟进机制，将商机到签约转化率从 **12% 提升至 19%**。",
                        ],
                    },
                ],
                "projects": [],
                "skills": [
                    {"category": "销售与商务能力", "items": "熟悉 SPIN 顾问式销售、政企招投标全流程、高层商务谈判与 KA 客户增购管理"},
                    {"category": "工具与条件", "items": "熟练使用纷享销客 / Salesforce CRM；持有 C1 驾照，适应华北高频出差"},
                ],
                "education": [
                    {"school": "首都经济贸易大学", "degree": "本科", "major": "市场营销", "period": "2015.09 - 2019.06", "honors": ""}
                ],
            },
            "report": {
                "meta": {"candidate_name": "周明轩", "target_company": "华东数智集团", "target_role": "政企大客户经理", "generated_at": "2026-12-10"},
                "overall_score": 4.5,
                "verdict": "强烈建议投递",
                "verdict_reason": "680 万年度回款、91% 续费率与招投标全流程经验高度契合政企 KA 岗，建议直接投递。",
                "dimensions": [
                    {"name": "核心技能命中率", "weight": "30%", "score": 4.6, "comment": "SPIN、招投标、KA 续费增购全命中。"},
                    {"name": "业务场景契合度", "weight": "25%", "score": 4.5, "comment": "政企与制造业客户资源可直接迁移。"},
                    {"name": "职级年限匹配", "weight": "20%", "score": 4.4, "comment": "4 年经验匹配资深 KA 经理定级。"},
                    {"name": "量化成果稀缺度", "weight": "15%", "score": 4.7, "comment": "680万回款/132%完成率极具说服力。"},
                    {"name": "硬性门槛合规度", "weight": "10%", "score": 4.2, "comment": "本科、北京、适应出差。"},
                ],
                "red_flags": [],
                "gaps_and_placeholders": [],
                "diff_highlights": [{"section": "版式与证件照", "before": "纯文本", "after": "商务黑灰经典模板 + 右上角标准一寸证件照", "why": "政企/传统大客户岗更看重稳重商务形象。"}],
                "boss_messages": [
                    {"style": "发给 HR", "message": "您好，北京 4 年政企 SaaS 大客户经验，去年回款 680 万（完成率 132%），熟悉招投标与 KA 续费增购，方便发份简历交流吗？"},
                ],
                "extra_scripts": [],
                "interview_qa": [
                    {"question": "拆解一单你谈过最难的 45 万以上政企大单，关键破局点在哪？", "trap": "辨别业绩是不是靠公司品牌躺赢。", "star_outline": "讲清决策链地图、阻挠角色破冰与招投标控标细节。", "follow_up": "如果对手报价低 20% 你怎么稳住客户？", "red_line": "不泄露原公司涉密客户底价。"}
                ],
            },
        },
        {
            "id": "c03_campus_soe",
            "domain": "国企/银行校招管培生 (教育置顶+党员+证件照)",
            "raw_file": os.path.join(BENCH, "c03_campus_raw.txt"),
            "raw_text": """赵清扬
中共党员 | 139-1122-3344 | zhaoqy_fin@example.com | 南京
教育背景：
2024.09 - 2027.06 南京大学 金融学 硕士（GPA 3.85/4.0，专业前 8%，国家奖学金）
2020.09 - 2024.06 苏州大学 经济学 本科（GPA 3.78/4.0，校三好学生）
实习经历：
2026.06 - 2026.09 江苏省某国有商业银行总行 公司金融部实习生
参与 8 家制造业授信企业尽职调查，协助整理财务报表与授信报告 12 份，累计支持授信额度审批 1.5 亿元。
2025.07 - 2025.09 华泰证券研究所 宏观研究实习生
独立完成 3 篇行业周报数据清洗与图表制作，使用 Wind 与 Python 处理宏观经济指标。
资格证书：通过 CFA 二级、证券从业资格、银行从业资格、英语 CET-6（615 分）。""",
            "photo": photo_path,
            "resume": {
                "theme": "classic",
                "candidate_type": "campus",
                "basic": {
                    "name": "赵清扬",
                    "target_role": "总行金融管培生（2027届校招）",
                    "education_brief": "2027届金融硕士",
                    "political_status": "中共党员",
                    "city": "南京",
                    "phone": "139-1122-3344",
                    "email": "zhaoqy_fin@example.com",
                    "links": [],
                },
                "summary": "南京大学 2027 届金融硕士（**中共党员**，专业前 8%），已通过 **CFA 二级**与银行/证券从业资格；具备国有行总行公司金融尽调与头部券商宏观研究双实习经历。",
                "education": [
                    {"school": "南京大学", "degree": "硕士", "major": "金融学", "period": "2024.09 - 2027.06", "honors": "GPA 3.85/4.0（专业前 8%） · 国家奖学金"},
                    {"school": "苏州大学", "degree": "本科", "major": "经济学", "period": "2020.09 - 2024.06", "honors": "GPA 3.78/4.0 · 校三好学生"},
                ],
                "experience": [
                    {
                        "company": "江苏省某国有商业银行总行",
                        "role": "公司金融部实习生",
                        "period": "2026.06 - 2026.09",
                        "location": "南京",
                        "bullets": [
                            "参与 **8 家**制造业授信企业尽职调查，协助完成财务分析与授信报告 **12 份**，支持授信额度审批 **1.5 亿元**。",
                        ],
                    },
                    {
                        "company": "华泰证券研究所",
                        "role": "宏观研究实习生",
                        "period": "2025.07 - 2025.09",
                        "location": "南京",
                        "bullets": [
                            "使用 Wind 与 Python 清洗宏观经济指标数据，独立完成 **3 篇**行业周报核心图表制作与逻辑梳理。",
                        ],
                    },
                ],
                "projects": [],
                "skills": [
                    {"category": "资格证书", "items": "通过 CFA 二级、证券从业资格、银行从业资格、英语 CET-6（615 分）"},
                    {"category": "数据与办公", "items": "熟练使用 Wind、Excel 财务建模与 Python 数据处理"},
                ],
            },
            "report": {
                "meta": {"candidate_name": "赵清扬", "target_company": "某股份制银行总行", "target_role": "金融管培生", "generated_at": "2026-12-10"},
                "overall_score": 4.6,
                "verdict": "强烈建议投递",
                "verdict_reason": "985 金融硕士 + 中共党员 + 国有总行对公尽调实习 + CFA 二级，银行总行管培生第一梯队画像。",
                "dimensions": [
                    {"name": "核心技能命中率", "weight": "30%", "score": 4.6, "comment": "财报分析、Wind、CFA二级全命中。"},
                    {"name": "业务场景契合度", "weight": "25%", "score": 4.7, "comment": "总行公司金融尽调与行研实习高度对口。"},
                    {"name": "职级年限匹配", "weight": "20%", "score": 4.5, "comment": "2027届应届硕士完全契合校招窗口。"},
                    {"name": "量化成果稀缺度", "weight": "15%", "score": 4.5, "comment": "12份授信报告、1.5亿审批支持实据清晰。"},
                    {"name": "硬性门槛合规度", "weight": "10%", "score": 4.8, "comment": "名校硕士、中共党员、CET-6 615分。"},
                ],
                "red_flags": [],
                "gaps_and_placeholders": [],
                "diff_highlights": [{"section": "校招模式切换", "before": "无结构", "after": "教育背景置顶 + 实习经历命名 + 党员/证件照支持", "why": "完全贴合银行国企校招网申标准。"}],
                "boss_messages": [{"style": "校招内推直球", "message": "您好，南京大学 2027 届金融硕士（中共党员，CFA 二级），有国有总行公司金融尽调与华泰行研实习，想投总行管培生，方便发份简历吗？"}],
                "extra_scripts": [],
                "interview_qa": [{"question": "尽调制造业企业时，你最看重哪 3 个财务风险信号？", "trap": "测试是否真懂财报而非打杂。", "star_outline": "应收账款周转、经营现金流与短期偿债缺口结合真实案例讲透。", "follow_up": "如果利润表好看但现金流连续为负怎么判断？", "red_line": "不编造未参与过的信贷审批决策。"}],
            },
        },
        {
            "id": "c04_design_pdf_lowfit",
            "domain": "UI/UX设计师 (.pdf输入 + 低分劝退测试)",
            "raw_file": c4_pdf,
            "photo": None,
            "resume": {
                "theme": "minimal",
                "candidate_type": "experienced",
                "basic": {
                    "name": "陆知行",
                    "target_role": "高级 UI/UX 设计师",
                    "years_of_exp": "3年经验",
                    "education_brief": "统招本科·数字媒体艺术",
                    "city": "深圳",
                    "phone": "136-0099-7788",
                    "email": "luzhixing_ux@example.com",
                    "links": [],
                },
                "summary": "3 年移动端 UI/UX 与设计系统经验，曾重构 **12 个**核心下单流程推动转化率提升 **14%**，并沉淀 **180 个** Figma 标准组件提升交付效率 **40%**。",
                "experience": [
                    {
                        "company": "轻舟出行科技有限公司",
                        "role": "高级 UI/UX 设计师",
                        "period": "2023.05 - 至今",
                        "location": "深圳",
                        "bullets": [
                            "负责 App 首页、下单链路与会员中心改版，重构 **12 个**核心交互流程，推动下单转化率提升 **14%**、客诉率下降 **22%**。",
                            "搭建并维护 Figma Design System 组件库，沉淀 **180 个**标准化组件，设计交付效率提升 **40%**。",
                        ],
                    },
                    {
                        "company": "微光互娱有限公司",
                        "role": "UI 设计师",
                        "period": "2022.07 - 2023.04",
                        "location": "深圳",
                        "bullets": [
                            "参与社交 App 活动页与图标体系设计，协同研发完成 iOS/Android 双端切图标注与视觉走查。",
                        ],
                    },
                ],
                "projects": [],
                "skills": [
                    {"category": "设计与动效工具", "items": "熟练使用 Figma、Sketch、MasterGo、Photoshop、After Effects"},
                    {"category": "协作基础", "items": "熟悉移动端设计规范，了解基础 HTML/CSS 规范"},
                ],
                "education": [
                    {"school": "广州美术学院", "degree": "本科", "major": "数字媒体艺术", "period": "2018.09 - 2022.06", "honors": ""}
                ],
            },
            "report": {
                "meta": {"candidate_name": "陆知行", "target_company": "某3D工业软件公司", "target_role": "3D引擎视觉与WebGL设计师", "generated_at": "2026-12-10"},
                "overall_score": 2.6,
                "verdict": "谨慎投递/建议跳过",
                "verdict_reason": "目标岗位硬要求 Blender/C4D/Three.js 3D 建模与工业渲染，与你的移动端 2D UI/UX 核心栈错位严重，建议直接跳过节省精力。",
                "dimensions": [
                    {"name": "核心技能命中率", "weight": "30%", "score": 2.0, "comment": "缺少 Blender/C4D/Three.js 核心硬技能。"},
                    {"name": "业务场景契合度", "weight": "25%", "score": 2.2, "comment": "C端出行社交与工业3D跨度过大。"},
                    {"name": "职级年限匹配", "weight": "20%", "score": 3.5, "comment": "3 年年限达标但方向错位。"},
                    {"name": "量化成果稀缺度", "weight": "15%", "score": 3.2, "comment": "转化率+14%在2D产品里很强，但对3D岗权重低。"},
                    {"name": "硬性门槛合规度", "weight": "10%", "score": 3.0, "comment": "本科与深圳同城符合。"},
                ],
                "red_flags": [],
                "gaps_and_placeholders": [{"gap": "缺少 3D 建模与 WebGL 作品集", "action": "不建议硬投该岗，建议转投出行/电商/SaaS 移动端交互岗。"}],
                "diff_highlights": [{"section": "投递止损决策", "before": "盲目海投", "after": "明确给出 2.6 分劝退结论", "why": "帮求职者避开无效投递。"}],
                "boss_messages": [{"style": "试探沟通", "message": "您好，深圳 3 年移动端 UI/UX 经验（Figma 组件库与核心链路改版），想确认该岗是否必须具备 3D 建模能力，谢谢！"}],
                "extra_scripts": [],
                "interview_qa": [{"question": "你的作品集里没有 3D 项目，怎么证明你能胜任 WebGL 视觉？", "trap": "硬技能硬拒题。", "star_outline": "坦诚 3D 并非强项，反问岗位中 2D 界面与 3D 资产的真实占比。", "follow_up": "无", "red_line": "绝不把别人做的 3D 渲染图塞进作品集。"}],
            },
        },
        {
            "id": "c05_finance_pure_cn",
            "domain": "财务会计/税务专员 (纯中文无英文技术栈)",
            "raw_file": os.path.join(BENCH, "c05_finance_raw.txt"),
            "raw_text": """林静怡
135-6677-8899 | linjy_acc@example.com | 成都 | 3年财务会计经验
教育背景：2018.09 - 2022.06 西南财经大学 会计学 本科
专业资格：中级会计师、初级会计师
工作经历：
2023.04 - 至今  锦城精密制造有限公司  总账与税务会计（成都）
1. 负责全盘账务处理与月度结账，月均审核并编制会计凭证 600 张，年度审计零重大调整，核算差错率控制在 0.1% 以内。
2. 负责增值税、企业所得税纳税申报及出口退税工作，2025 年规范申报完成出口退税 120 万元，无税务逾期或行政处罚。
3. 协助财务经理上线用友 U8 成本核算模块，将月结关账周期从 7 天缩短至 4 天。
2022.07 - 2023.03  蓉城商贸有限公司  出纳兼往来会计
1. 负责日常银企对账、费用报销审核及应收应付台账管理，清理历史超期应收账款 85 万元。
专业技能：熟练使用用友 U8、金蝶云星空、电子税务局申报系统、Excel 函数与透视表。""",
            "photo": None,
            "resume": {
                "theme": "classic",
                "candidate_type": "experienced",
                "basic": {
                    "name": "林静怡",
                    "target_role": "总账 / 税务会计",
                    "years_of_exp": "3年经验",
                    "education_brief": "统招本科·会计学",
                    "city": "成都",
                    "phone": "135-6677-8899",
                    "email": "linjy_acc@example.com",
                    "links": [],
                },
                "summary": "西南财经大学会计本科，持有**中级会计师**；3 年制造业全盘总账与税务实战，月均处理 **600 张**凭证（差错率 **0.1% 内**），年度合规办理出口退税 **120 万元**。",
                "experience": [
                    {
                        "company": "锦城精密制造有限公司",
                        "role": "总账与税务会计",
                        "period": "2023.04 - 至今",
                        "location": "成都",
                        "bullets": [
                            "负责制造业全盘账务与月度结账，月均编制审核凭证 **600 张**，年度审计零重大调整，核算差错率控制在 **0.1%** 以内。",
                            "负责增值税、企业所得税申报及出口退税全流程，2025 年合规完成出口退税 **120 万元**，保持零逾期零处罚记录。",
                            "协助上线用友 U8 成本核算模块，推动月度关账周期从 **7 天缩短至 4 天**。",
                        ],
                    },
                    {
                        "company": "蓉城商贸有限公司",
                        "role": "出纳兼往来会计",
                        "period": "2022.07 - 2023.03",
                        "location": "成都",
                        "bullets": [
                            "负责银企对账、费用报销审核与往来账管理，推动清理历史超期应收账款 **85 万元**。",
                        ],
                    },
                ],
                "projects": [],
                "skills": [
                    {"category": "资格证书", "items": "中级会计师、初级会计师"},
                    {"category": "财务软件", "items": "熟练使用用友 U8、金蝶云星空、电子税务局系统及 Excel 高级函数与透视表"},
                ],
                "education": [
                    {"school": "西南财经大学", "degree": "本科", "major": "会计学", "period": "2018.09 - 2022.06", "honors": ""}
                ],
            },
            "report": {
                "meta": {"candidate_name": "林静怡", "target_company": "川西新能源制造集团", "target_role": "税务总账会计", "generated_at": "2026-12-10"},
                "overall_score": 4.6,
                "verdict": "强烈建议投递",
                "verdict_reason": "西财科班 + 中级会计师 + 制造业出口退税与用友 U8 月结提速实战，硬核匹配。",
                "dimensions": [
                    {"name": "核心技能命中率", "weight": "30%", "score": 4.7, "comment": "中级证、全盘账、出口退税、用友U8全命中。"},
                    {"name": "业务场景契合度", "weight": "25%", "score": 4.6, "comment": "制造业成本与税务场景高度同源。"},
                    {"name": "职级年限匹配", "weight": "20%", "score": 4.5, "comment": "3 年经验匹配专员/主管梯队。"},
                    {"name": "量化成果稀缺度", "weight": "15%", "score": 4.4, "comment": "120万退税、月结7天→4天数据扎实。"},
                    {"name": "硬性门槛合规度", "weight": "10%", "score": 4.8, "comment": "科班本科+中级证+成都同城。"},
                ],
                "red_flags": [],
                "gaps_and_placeholders": [],
                "diff_highlights": [{"section": "纯中文职能校验", "before": "零英文技术词", "after": "验证脚本无误报通过", "why": "覆盖非技术传统职能岗。"}],
                "boss_messages": [{"style": "发给财务负责人", "message": "您好，成都西财会计本科（中级会计师），3 年制造业全盘总账与 120 万出口退税经验，熟悉用友 U8，方便发份简历交流吗？"}],
                "extra_scripts": [],
                "interview_qa": [{"question": "制造业出口退税最容易触发税务预警的 2 个单证问题是什么？", "trap": "核验是否真操盘过退税。", "star_outline": "围绕报关单与发票品名数量比对、外汇核销时效结合实战回答。", "follow_up": "遇到上游供应商异常走逃发票怎么补救？", "red_line": "不夸大独立应对稽查的经历。"}],
            },
        },
        {
            "id": "c06_dense_stress_edge",
            "domain": "6年资深后端 (超密压测 + HTTP 500 + CSV注入防护)",
            "raw_file": os.path.join(BENCH, "c06_dense_raw.txt"),
            "raw_text": """陈浩然
138-7766-5544 | chenhr_arch@example.com | 广州 | 6年后端研发经验
教育背景：2014.09 - 2018.06 华南理工大学 软件工程 本科
工作经历：
2023.01 - 至今  +1智能云科技有限公司  高级后端工程师（广州）
1. 负责核心网关与计费中台稳定性治理，排查并修复多起上游超时导致的 HTTP 500 故障，将接口可用率稳定在 99.95%。
2. 优化分布式锁与缓存一致性机制，峰值并发支撑 8000 QPS，单机资源成本下降 28%。
3. 编写服务降级与熔断脚本，减少大促期间人工值守工单 60%。
2020.05 - 2022.12  南粤数科有限公司  后端开发工程师
1. 负责支付清结算系统核心对账模块重构，日均处理 150 万笔交易流水，对账耗时由 45 分钟降至 8 分钟。
2. 引入消息队列异步削峰，消除高峰期订单积压，提升整体吞吐量 3 倍。
2018.07 - 2020.04  珠江互动科技有限公司  Java 开发工程师
1. 负责用户中心与积分商城微服务开发，维护日活 30 万用户的签到与兑换接口。
2. 编写自动化回归测试用例，将核心接口发布缺陷率降低 40%。
专业技能：熟练掌握 Java、Go、Spring Cloud、MySQL、Redis、Kafka、Docker、Kubernetes。""",
            "photo": None,
            "resume": {
                "theme": "tech",
                "candidate_type": "experienced",
                "basic": {
                    "name": "陈浩然",
                    "target_role": "资深后端工程师",
                    "years_of_exp": "6年经验",
                    "education_brief": "统招本科·软件工程",
                    "city": "广州",
                    "phone": "138-7766-5544",
                    "email": "chenhr_arch@example.com",
                    "links": ["github.com/chenhr-demo"],
                },
                "summary": "6 年 Java / Go 高并发后端研发经验，熟悉网关治理、支付清结算与分布式缓存；支撑 **8000 QPS** 峰值并保持 **99.95%** 接口可用率，曾将日均 **150 万笔**对账耗时由 **45 分钟降至 8 分钟**。",
                "experience": [
                    {
                        "company": "+1智能云科技有限公司",
                        "role": "高级后端工程师",
                        "period": "2023.01 - 至今",
                        "location": "广州",
                        "bullets": [
                            "负责核心网关与计费中台稳定性治理，根治上游超时引发的 HTTP 500 故障，接口可用率稳定在 **99.95%**。",
                            "优化分布式锁与缓存一致性架构，支撑 **8000 QPS** 峰值流量，单机资源成本下降 **28%**。",
                            "落地自动熔断与降级策略，将大促期间人工值守工单减少 **60%**。",
                        ],
                    },
                    {
                        "company": "南粤数科有限公司",
                        "role": "后端开发工程师",
                        "period": "2020.05 - 2022.12",
                        "location": "广州",
                        "bullets": [
                            "重构支付清结算核心对账模块，日均处理 **150 万笔**交易流水，对账耗时由 **45 分钟降至 8 分钟**。",
                            "引入 Kafka 异步削峰填谷，消除高峰订单积压，系统吞吐量提升 **3 倍**。",
                        ],
                    },
                    {
                        "company": "珠江互动科技有限公司",
                        "role": "Java 开发工程师",
                        "period": "2018.07 - 2020.04",
                        "location": "广州",
                        "bullets": [
                            "负责用户中心与积分商城微服务开发，稳定承载日活 **30 万**用户签到与兑换业务。",
                            "补齐自动化回归用例，将核心接口发布缺陷率降低 **40%**。",
                        ],
                    },
                ],
                "projects": [],
                "skills": [
                    {"category": "后端与中间件", "items": "熟练掌握 Java、Go、Spring Cloud、MySQL、Redis、Kafka"},
                    {"category": "云原生部署", "items": "熟练掌握 Docker、Kubernetes 容器化部署与高可用治理"},
                ],
                "education": [
                    {"school": "华南理工大学", "degree": "本科", "major": "软件工程", "period": "2014.09 - 2018.06", "honors": ""}
                ],
            },
            "report": {
                "meta": {"candidate_name": "陈浩然", "target_company": "+1智能云生态伙伴", "target_role": "资深后端工程师", "generated_at": "2026-12-10"},
                "overall_score": 4.4,
                "verdict": "强烈建议投递",
                "verdict_reason": "6 年高并发网关与支付清结算实战高度契合资深后端岗，HTTP 500 治理与成本优化数据扎实。",
                "dimensions": [
                    {"name": "核心技能命中率", "weight": "30%", "score": 4.5, "comment": "Java/Go/Kafka/K8s 全命中。"},
                    {"name": "业务场景契合度", "weight": "25%", "score": 4.5, "comment": "网关与清结算高并发经验过硬。"},
                    {"name": "职级年限匹配", "weight": "20%", "score": 4.4, "comment": "6 年经验契合资深定级。"},
                    {"name": "量化成果稀缺度", "weight": "15%", "score": 4.3, "comment": "8000 QPS、99.95%可用率、降本28%。"},
                    {"name": "硬性门槛合规度", "weight": "10%", "score": 4.5, "comment": "985本科、广州同城。"},
                ],
                "red_flags": [],
                "gaps_and_placeholders": [],
                "diff_highlights": [{"section": "边界压测", "before": "HTTP 500 与 +1公司名", "after": "验证防误杀与CSV公式注入防护", "why": "端到端边界压测。"}],
                "boss_messages": [{"style": "发给技术总监", "message": "您好，广州 6 年 Java/Go 后端，负责过高可用网关（8000 QPS/99.95%）与日均 150 万笔支付对账重构，方便发份简历交流吗？"}],
                "extra_scripts": [],
                "interview_qa": [{"question": "日均 150 万笔对账从 45 分钟压到 8 分钟，核心瓶颈在哪？", "trap": "核验分片与索引设计。", "star_outline": "拆解按商户分片并行+内存哈希比对+游标分页。", "follow_up": "对账中途宕机怎么保证幂等续跑？", "red_line": "只讲真实上线过的方案。"}],
            },
        },
        {
            "id": "c07_medical_2page_academic",
            "domain": "医疗/科研学术 (2页A4+自定义论文专利+衍生换算+多渠道话术)",
            "raw_file": os.path.join(BENCH, "c07_medical_raw.txt"),
            "raw_text": """沈知微
中共党员 | 137-6408-9921 | shenzw.med@example.edu.cn | 上海 | 博士后即将出站
求职意向：临床科研副研究员 / 三甲医院专职科研岗
教育背景：
2019.09 - 2023.06 上海交通大学医学院 肿瘤学 医学博士（国家奖学金、上海市优秀毕业生）
2014.09 - 2019.06 浙江大学医学院 临床医学 医学学士（竺可桢奖学金提名）
工作与科研经历：
2023.07 - 至今 复旦大学附属某三甲医院（肿瘤研究所） 专职科研博士后（上海）
1. 围绕非小细胞肺癌免疫治疗耐药机制开展队列采集与多组学分析，年度临床入组目标 120 人，实际累计入组临床组织与外周血样本 180 人。
2. 独立设计并执行体内外功能验证实验，协同临床科室建立标准化生物样本库与随访电子病历队列，覆盖 3 家合作分中心。
3. 协助导师指导 4 名硕博研究生完成实验设计、生信绘图及英文论文润色，所在课题组年度考核优秀。
4. 负责科室月度文献精读会与科研伦理申报材料审校，累计协助完成 6 项临床研究伦理审批与注册登记。
2019.09 - 2023.06 上海交通大学医学院（分子医学重点实验室） 博士课题研究助理（上海）
1. 负责肝癌代谢重编程方向分子机制研究，搭建 CRISPR/Cas9 基因编辑稳转株筛选平台，支撑 2 项国自然面上项目结题。
2. 完成动物成瘤与药物联合治疗评价实验 12 批次，撰写标准化 SOP 规范实验室流式细胞术与免疫组化流程。
3. 协助维护实验室生物信息分析服务器与公共测序数据集，整理 15 套标准分析脚本供新入组研究生复用。
主持与参与科研项目：
2024.01 - 2026.12 国家自然科学基金青年科学基金项目（编号 8240XXXX） 项目主持人（资助经费 30 万元）
1. 探索肿瘤相关巨噬细胞代谢重编程介导 PD-1 耐药的调控轴，已完成单细胞测序建库与核心靶点小鼠体内验证。
2. 阶段性成果已整理成文投稿至国际主流肿瘤学期刊，并申请国家发明专利 1 项。
2023.09 - 2025.12 上海市卫健委临床多中心队列转化研究专项 核心执行骨干
1. 统筹 3 家合作医院临床基线数据清洗与生存分析（KM / Cox 回归），建立预测疗效的 6 基因特征评分模型（AUC 0.84）。
2. 负责跨院区样本冷链转运质控与随访失访率管控，保障多中心数据一致性。
代表性学术论文（第一/共一作者）：
1. Shen Z, Wang L, et al. Metabolic reprogramming of tumor-associated macrophages drives PD-1 blockade resistance in NSCLC. Journal of Hematology & Oncology, 2025, IF=14.8（JCR Q1，独立一作）.
2. Shen Z#, Li H#, et al. Single-cell transcriptomic landscape reveals immunosuppressive niches in hepatocellular carcinoma. Cancer Research, 2023, IF=12.5（JCR Q1，共同一作排第1）.
3. Shen Z, Chen Y, et al. Targeting lactate transport sensitizes solid tumors to immunotherapy. Oncogene, 2022, IF=8.0（JCR Q1，独立一作）.
4. Shen Z, Zhou M, et al. Multi-omics profiling identifies metabolic biomarkers for early recurrence in liver cancer. Clinical and Translational Medicine, 2021, IF=7.9（JCR Q1，独立一作）.
5. Li H#, Shen Z#, et al. Spatial transcriptomics reveals myeloid-T cell crosstalk in solid tumors. Nature Communications, 2024, IF=14.7（JCR Q1，共一第二）.
发明专利与学术荣誉：
1. 国家发明专利：《一种用于预测肺癌免疫治疗疗效的生物标志物组合及试剂盒》（实审阶段，第二发明人）。
2. 2024 年中国肿瘤学大会（CCO）青年优秀论文壁报汇报奖；担任 Frontiers in Oncology 审稿人。
专业技能与资质：
CRISPR/Cas9、ChIP-seq、Co-IP、多色流式细胞术、原代细胞培养、PDX 动物模型；R（Seurat / DESeq2 / survival）、Python、SPSS、GraphPad Prism；持有执业医师资格证、GCP 药物临床试验质量管理规范证书、英语 CET-6（612分）。""",
            "photo": None,
            "resume": {
                "theme": "classic",
                "candidate_type": "experienced",
                "max_pages": 2,
                "basic": {
                    "name": "沈知微",
                    "target_role": "临床科研副研究员 / 三甲医院专职科研岗",
                    "years_of_exp": "博士后出站 · 6年科研",
                    "education_brief": "医学博士·肿瘤学",
                    "political_status": "中共党员",
                    "city": "上海",
                    "status": "博士后即将出站",
                    "phone": "137-6408-9921",
                    "email": "shenzw.med@example.edu.cn",
                    "links": [],
                },
                "summary": "肿瘤学医学博士、临床医学博士后（中共党员），深耕单细胞多组学与免疫微环境耐药机制；第一/共一发表 **SCI 论文 5 篇**（单篇最高 IF **14.8**），主持国家自然科学基金青年项目 **1 项**（30 万元）。",
                "experience": [
                    {
                        "company": "复旦大学附属某三甲医院（肿瘤研究所）",
                        "role": "专职科研博士后",
                        "period": "2023.07 - 至今",
                        "location": "上海",
                        "bullets": [
                            "围绕非小细胞肺癌免疫治疗耐药机制推进队列建设与多组学研究，年度临床入组达成 **180 人**（较目标 120 人完成率达 **150%**）。",
                            "独立设计并执行体内外功能验证实验，协同临床科室搭建覆盖 **3 家**合作分中心的标准化生物样本库与随访电子病历队列。",
                            "协助导师指导 **4 名**硕博研究生完成实验设计、生信绘图及英文论文润色，所在课题组年度考核优秀。",
                            "负责科室文献精读会与科研伦理申报材料审校，累计协助完成 **6 项**临床研究伦理审批与临床试验注册登记。",
                        ],
                    },
                    {
                        "company": "上海交通大学医学院（分子医学重点实验室）",
                        "role": "博士课题研究助理",
                        "period": "2019.09 - 2023.06",
                        "location": "上海",
                        "bullets": [
                            "开展肝癌代谢重编程分子机制研究，搭建 CRISPR/Cas9 基因编辑稳转株筛选平台，支撑 **2 项**国自然面上项目顺利结题。",
                            "完成动物成瘤与药物联合治疗评价实验 **12 批次**，撰写标准化 SOP 规范实验室多色流式细胞术与免疫组化流程。",
                            "协助维护实验室生物信息分析服务器与公共测序数据集，沉淀 **15 套**标准分析脚本供新入组研究生复用。",
                        ],
                    },
                ],
                "projects": [
                    {
                        "name": "国家自然科学基金青年科学基金项目（编号 8240XXXX）",
                        "role": "项目主持人",
                        "period": "2024.01 - 2026.12",
                        "tech_stack": "资助经费 30 万元",
                        "bullets": [
                            "系统解析肿瘤相关巨噬细胞代谢重编程介导 PD-1 耐药的分子调控轴，已完成单细胞测序建库与核心靶点小鼠体内功能验证。",
                            "阶段性成果已整理成文投稿至国际主流肿瘤学期刊，并同步申请国家发明专利 **1 项**。",
                        ],
                    },
                    {
                        "name": "上海市卫健委临床多中心队列转化研究专项",
                        "role": "核心执行骨干",
                        "period": "2023.09 - 2025.12",
                        "tech_stack": "多中心队列 · R/Seurat · Cox 回归",
                        "bullets": [
                            "统筹 **3 家**合作医院临床基线数据清洗与生存分析（KM / Cox 回归），构建预测免疫疗效的 6 基因特征评分模型（AUC **0.84**）。",
                            "负责跨院区样本冷链转运质控与随访失访率管控，保障多中心队列数据一致性与可复现性。",
                        ],
                    },
                ],
                "skills": [
                    {"category": "分子与细胞实验", "items": "熟练掌握 CRISPR/Cas9、ChIP-seq、Co-IP、多色流式细胞术、原代细胞培养与 PDX 动物模型"},
                    {"category": "生物信息与统计", "items": "熟练使用 R（Seurat / DESeq2 / survival）、Python、SPSS、GraphPad Prism"},
                    {"category": "临床与语言资质", "items": "持有执业医师资格证、GCP 药物临床试验质量管理规范证书、英语 CET-6（612 分）"},
                ],
                "education": [
                    {"school": "上海交通大学医学院", "degree": "医学博士", "major": "肿瘤学", "period": "2019.09 - 2023.06", "honors": "国家奖学金 · 上海市优秀毕业生"},
                    {"school": "浙江大学医学院", "degree": "医学学士", "major": "临床医学", "period": "2014.09 - 2019.06", "honors": "竺可桢奖学金提名"},
                ],
                "custom_sections": [
                    {
                        "title": "代表性学术论文（第一 / 共一作者）",
                        "items": [
                            "**Shen Z**, Wang L, et al. Metabolic reprogramming of tumor-associated macrophages drives PD-1 blockade resistance in NSCLC. Journal of Hematology & Oncology, 2025, IF=14.8（JCR Q1，独立一作）.",
                            "**Shen Z**#, Li H#, et al. Single-cell transcriptomic landscape reveals immunosuppressive niches in hepatocellular carcinoma. Cancer Research, 2023, IF=12.5（JCR Q1，共同一作排第1）.",
                            "**Shen Z**, Chen Y, et al. Targeting lactate transport sensitizes solid tumors to immunotherapy. Oncogene, 2022, IF=8.0（JCR Q1，独立一作）.",
                            "**Shen Z**, Zhou M, et al. Multi-omics profiling identifies metabolic biomarkers for early recurrence in liver cancer. Clinical and Translational Medicine, 2021, IF=7.9（JCR Q1，独立一作）.",
                            "Li H#, **Shen Z**#, et al. Spatial transcriptomics reveals myeloid-T cell crosstalk in solid tumors. Nature Communications, 2024, IF=14.7（JCR Q1，共一第二）.",
                        ],
                    },
                    {
                        "title": "发明专利与学术荣誉",
                        "items": [
                            "国家发明专利：《一种用于预测肺癌免疫治疗疗效的生物标志物组合及试剂盒》（实审阶段，第二发明人）。",
                            "2024 年中国肿瘤学大会（CCO）青年优秀论文壁报汇报奖；担任 Frontiers in Oncology 审稿人。",
                        ],
                    },
                ],
            },
            "report": {
                "meta": {"candidate_name": "沈知微", "target_company": "某三甲医院肿瘤转化研究中心", "target_role": "临床科研副研究员", "generated_at": "2026-12-16"},
                "overall_score": 4.7,
                "verdict": "强烈建议投递",
                "verdict_reason": "国自然青年项目主持 + 5 篇一作/共一 Q1 SCI（最高 IF 14.8）+ 执业医师与多中心队列实战，完全满足三甲医院副研究员引进标准。",
                "dimensions": [
                    {"name": "核心技能命中率", "weight": "30%", "score": 4.8, "comment": "单细胞多组学、湿实验与临床转化队列全栈命中。"},
                    {"name": "业务场景契合度", "weight": "25%", "score": 4.7, "comment": "肿瘤免疫耐药研究与临床多中心队列高度贴合科室方向。"},
                    {"name": "职级年限匹配", "weight": "20%", "score": 4.6, "comment": "博士后出站+国自然青基符合副研申报条件。"},
                    {"name": "量化成果稀缺度", "weight": "15%", "score": 4.8, "comment": "5 篇 Q1 SCI（IF 14.8/14.7/12.5）稀缺度极高。"},
                    {"name": "硬性门槛合规度", "weight": "10%", "score": 4.5, "comment": "医学博士、执业医师证、GCP 资质齐全。"},
                ],
                "red_flags": [],
                "gaps_and_placeholders": [],
                "diff_highlights": [{"section": "2页学术版式 + 自定义论文模块", "before": "纯文本堆砌", "after": "双页 A4 学术排版 + 独立 SCI 论文与发明专利板块", "why": "科研/三甲医院评审专家必查代表作清单与国自然立项编号，2 页布局更利于从容展示。"}],
                "outreach_messages": [
                    {"channel": "邮件自荐", "style": "课题组 PI / 人事处正式邮件", "message": "尊敬的课题组负责人/人事处老师：您好！我是沈知微，上海交通大学医学院肿瘤学博士，目前在复旦附属三甲医院从事临床科研博士后工作。近 5 年聚焦单细胞多组学与肿瘤免疫耐药机制，以第一/共一作者发表 JCR Q1 SCI 论文 5 篇（单篇最高 IF 14.8），主持国自然青年项目 1 项并持有执业医师证与 GCP 证书。冒昧致信，希望能应聘贵中心临床科研副研究员岗位，附件为个人简历及代表作清单，期待您的指教与面试机会！"},
                    {"channel": "网申开放题", "style": "未来 3 年科研规划简述", "message": "拟依托中心临床肿瘤队列优势，延续国自然青年项目方向，重点推进免疫耐药生物标志物多中心验证与机制转化研究，力争 3 年内申报国自然面上项目并产出 2-3 篇高影响力临床转化论文。"},
                ],
                "extra_scripts": [],
                "interview_qa": [{"question": "如果加入本院后首年暂无现成临床队列样本，你的课题推进方案是什么？", "trap": "考察独立建队与跨科室协作能力。", "star_outline": "结合过往搭建 3 家分中心生物样本库与 6 项伦理审批的真实经验，先依托公共单细胞数据与回顾性蜡块切入，同步推进前瞻性伦理与入组。", "follow_up": "申请国自然面上项目的核心创新点怎么与青基做区分？", "red_line": "不夸大尚在 Under Review 稿件的录用确定性。"}],
            },
        },
    ]

    for c in cases:
        if "raw_text" in c and not os.path.exists(c["raw_file"]):
            with open(c["raw_file"], "w", encoding="utf-8") as f:
                f.write(c["raw_text"])
    return cases


def run_image_pdf_fallback_check() -> bool:
    """Verify v2.0 scanned image-only PDF -> PNG fallback and direct image resume handling."""
    from PIL import Image, ImageDraw
    import tempfile

    with tempfile.TemporaryDirectory() as tmpd:
        img_p = os.path.join(tmpd, "scan_page.png")
        pdf_p = os.path.join(tmpd, "scanned_only.pdf")
        out_imgs = os.path.join(tmpd, "rendered_pages")

        im = Image.new("RGB", (600, 850), (255, 255, 255))
        draw = ImageDraw.Draw(im)
        draw.rectangle([40, 40, 560, 120], fill=(30, 58, 95))
        draw.text((60, 70), "Scanned Resume Image Only", fill=(255, 255, 255))
        im.save(img_p)

        doc = fitz.open()
        pg = doc.new_page(width=595, height=842)
        pg.insert_image(fitz.Rect(20, 20, 575, 822), filename=img_p)
        doc.save(pdf_p)
        doc.close()

        r_pdf = subprocess.run(
            [PY, os.path.join(SCRIPTS, "extract_resume.py"), pdf_p, "--images-dir", out_imgs],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        pdf_ok = (
            r_pdf.returncode == 0
            and "[IMAGE_ONLY_PDF]" in r_pdf.stdout
            and os.path.isfile(os.path.join(out_imgs, "page_1.png"))
        )

        r_img = subprocess.run(
            [PY, os.path.join(SCRIPTS, "extract_resume.py"), img_p],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        img_ok = r_img.returncode == 0 and "[IMAGE_RESUME]" in r_img.stdout
        print(f"[{'PASS' if (pdf_ok and img_ok) else 'FAIL'}] V2_IMAGE_FALLBACK (scanned_pdf={pdf_ok}, direct_image={img_ok})")
        if not pdf_ok:
            print("   PDF OUT:", r_pdf.stdout, r_pdf.stderr)
        if not img_ok:
            print("   IMG OUT:", r_img.stdout, r_img.stderr)
        return pdf_ok and img_ok


def run_benchmark():
    setup_utf8()
    cases = build_cases()
    tracker_csv = os.path.join(BENCH, "bench_tracker.csv")
    if os.path.exists(tracker_csv):
        os.remove(tracker_csv)

    summary = []
    for c in cases:
        cid = c["id"]
        cdir = os.path.join(BENCH, cid)
        os.makedirs(cdir, exist_ok=True)
        raw_out = os.path.join(cdir, "raw.txt")
        res_json = os.path.join(cdir, "tailored_resume.json")
        rep_json = os.path.join(cdir, "report_data.json")
        pdf_out = os.path.join(cdir, f"{cid}.pdf")
        anon_pdf = os.path.join(cdir, f"{cid}_anon.pdf")
        html_out = os.path.join(cdir, "report.html")
        md_out = os.path.join(cdir, "report.md")
        prev_png = os.path.join(cdir, "preview.png")

        with open(res_json, "w", encoding="utf-8") as f:
            json.dump(c["resume"], f, ensure_ascii=False, indent=2)
        with open(rep_json, "w", encoding="utf-8") as f:
            json.dump(c["report"], f, ensure_ascii=False, indent=2)

        gates = {}
        notes = []

        # G1: Extract
        r1 = subprocess.run([PY, os.path.join(SCRIPTS, "extract_resume.py"), c["raw_file"], "--out", raw_out], capture_output=True, text=True, encoding="utf-8", errors="replace")
        gates["G1_EXTRACT"] = r1.returncode == 0 and os.path.isfile(raw_out)
        if not gates["G1_EXTRACT"]:
            notes.append(f"G1: {r1.stderr.strip()}")

        # G2+G3: Render PDF
        cmd_pdf = [PY, os.path.join(SCRIPTS, "render_pdf.py"), res_json, "--out", pdf_out]
        if c.get("photo"):
            cmd_pdf += ["--photo", c["photo"]]
        r2 = subprocess.run(cmd_pdf, capture_output=True, text=True, encoding="utf-8", errors="replace")
        gates["G2_RENDER"] = r2.returncode == 0 and os.path.isfile(pdf_out)
        if not gates["G2_RENDER"]:
            notes.append(f"G2: {r2.stdout.strip()} {r2.stderr.strip()}")

        # Render Report
        r3 = subprocess.run([PY, os.path.join(SCRIPTS, "render_report.py"), rep_json, "--html", html_out, "--md", md_out], capture_output=True, text=True, encoding="utf-8", errors="replace")
        gates["G6_REPORT"] = r3.returncode == 0 and os.path.isfile(html_out) and os.path.isfile(md_out)
        if not gates["G6_REPORT"]:
            notes.append(f"G6: {r3.stderr.strip()}")

        # G3+G4+G5+G7: Verify Gate
        r4 = subprocess.run([PY, os.path.join(SCRIPTS, "verify_resume.py"), "--pdf", pdf_out, "--json", res_json, "--raw", raw_out, "--report", rep_json, "--preview", prev_png], capture_output=True, text=True, encoding="utf-8", errors="replace")
        gates["G4_VERIFY_GATE"] = r4.returncode == 0
        if not gates["G4_VERIFY_GATE"]:
            notes.append("G4_VERIFY: " + " | ".join(l for l in r4.stdout.splitlines() if "[FAIL]" in l or "[WARN]" in l))

        # G8: Anonymize Gate (0 leak + 0 images across ALL pages!)
        r5 = subprocess.run([PY, os.path.join(SCRIPTS, "render_pdf.py"), res_json, "--out", anon_pdf, "--anonymize"] + (["--photo", c["photo"]] if c.get("photo") else []), capture_output=True, text=True, encoding="utf-8", errors="replace")
        anon_ok = False
        if r5.returncode == 0 and os.path.isfile(anon_pdf):
            with fitz.open(anon_pdf) as adoc:
                atxt = "\n".join(pg.get_text() for pg in adoc)
                aimgs = sum(len(pg.get_images()) for pg in adoc)
                real_name = c["resume"]["basic"]["name"]
                real_phone = c["resume"]["basic"]["phone"]
                anon_ok = (real_name not in atxt) and (real_phone not in atxt) and (aimgs == 0)
                if not anon_ok:
                    notes.append(f"G8_ANON_LEAK: name_in={real_name in atxt}, phone_in={real_phone in atxt}, imgs={aimgs}")
        gates["G8_ANONYMIZE"] = anon_ok

        # G9: Tracker Upsert + CSV injection check
        r6 = subprocess.run([PY, os.path.join(SCRIPTS, "update_tracker.py"), "--report", rep_json, "--pdf", pdf_out, "--tracker", tracker_csv], capture_output=True, text=True, encoding="utf-8", errors="replace")
        gates["G9_TRACKER"] = r6.returncode == 0

        passed = all(gates.values())
        summary.append({"id": cid, "domain": c["domain"], "passed": passed, "gates": gates, "notes": notes})
        status_str = "PASS" if passed else "FAIL"
        print(f"[{status_str}] {cid:28s} ({c['domain']})")
        for n in notes:
            print(f"       -> {n}")

    # Verify tracker CSV integrity across all cases + scanned image PDF fallback
    raw_csv = open(tracker_csv, "rb").read()
    bom_cnt = raw_csv.count(b"\xef\xbb\xbf")
    csv_txt = raw_csv.decode("utf-8-sig")
    csv_lines = [l for l in csv_txt.splitlines() if l.strip()]
    formula_escaped = "'+1智能云生态伙伴" in csv_txt
    tracker_ok = (bom_cnt == 1) and (len(csv_lines) - 1 == len(cases)) and formula_escaped
    print("\n=== TRACKER & IMAGE FALLBACK GLOBAL CHECK ===")
    print(f"BOM count={bom_cnt} (expect 1) | Rows={len(csv_lines)-1} (expect {len(cases)}) | Formula escaped={formula_escaped}")
    img_fallback_ok = run_image_pdf_fallback_check()

    pass_cnt = sum(1 for x in summary if x["passed"])
    print(f"\n=== BENCHMARK PASS RATE: {pass_cnt}/{len(cases)} ({pass_cnt/len(cases)*100:.1f}%) ===")
    with open(os.path.join(BENCH, "benchmark_results.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    if pass_cnt < len(cases) or not tracker_ok or not img_fallback_ok:
        sys.exit(1)


if __name__ == "__main__":
    run_benchmark()
