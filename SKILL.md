---
name: cn-resume-ops
description: 中国本土化全行业求职靶向简历与 JD 排雷技能（v3.0）。支持 PDF/Word/Markdown/图片/扫描件简历及全经历主档案（Master Profile），按需加载 6 大类 22 个深度细分行业规则包（仅读 1 个不污染上下文），严守“零编造与防隐性拔高”契约，按岗位独立归档输出：(1) 1-5分五维匹配体检、ATS关键词映射与国内JD暗坑排雷报告；(2) 8套差异化骨架×6套主色板×中英双语的 1-2 页 ATS PDF 与 Word(.docx) 简历（支持证件照/自定义模块/一键脱敏）；(3) 多渠道求职话术包（BOSS直聘/邮件自荐/网申开放题/猎头沟通）；(4) 5道面试拷打题；(5) 求职台账 tracker.csv。
---

# CN-Resume-Ops v3.0：中文全行业靶向简历与排雷工作流

本 Skill 将本地 AI Agent（Antigravity / Claude Code / Cursor / Codex）转化为**中国全行业求职参谋与 ATS PDF / Word 简历工坊**。

> **路径约定**：`<SKILL_DIR>` 指本 `SKILL.md` 所在的绝对目录。执行脚本时**必须**用双引号包裹路径以兼容中文与空格。

## 核心铁律（不可违背）

1. **零编造与防隐性拔高契约（Zero-Hallucination & Anti-Inflation）**：
   - **严禁捏造**：禁止虚构原简历不存在的公司名、职位、在职起止年份、学历、证书、论文、技术栈或量化数据。允许基于原简历同量纲数字做合法换算（如 `680万 / 500万 → 完成率 136%` 或 `62% → 81%（+19%）`），但严禁无中生有。
   - **严禁隐性拔高**：禁止把“了解/熟悉/熟练”升级为 **`精通`**；禁止把“参与/协助”升级为 **`主导`**（仅原简历具备明确负责人/牵头/核心设计依据时除外）；禁止擅自改指标口径（如平均耗时改 **`P50/P99`**）；禁止虚构 **`全栈/架构师/技术专家/百万级`**。
   - **正式交付零草稿占位符**：缺失量化数据时，简历正文写自然诚实的定性表述（绝不输出 `[待补充]` 块），待补强数据统一收敛在诊断报告中提醒用户。

2. **按需加载 1 个细分行业规则包（22 行业全覆盖，绝不污染上下文）**：
   - 根据目标岗位所属细方向，**仅读取对应的 1 个 `.md` 文件**，切勿一次性全读：
     | 行业大类 | 细方向与规则包（`<SKILL_DIR>/packs/...`） | 推荐骨架 (`theme`) | 默认页数 |
     |---|---|---|---|
     | **一、互联网与泛科技** | `tech_backend_infra.md`（后端/架构/运维/SRE/测开/安全）<br>`tech_ai_algorithm.md`（AI/大模型/Agent/算法/数据科学）<br>`tech_frontend_mobile.md`（前端/客户端/小程序/跨端）<br>`product_data_pm.md`（产品经理/商业化/数据/战略分析） | `tech` / `compact` / `sidebar` | 1 页（5年+ 可 2 页） |
     | **二、运营、内容与设计** | `newmedia_brand_pr.md`（新媒体/内容/私域/品牌/公关）<br>`ecommerce_crossborder.md`（国内电商/直播投流/亚马逊/TikTok跨境）<br>`design_ui_visual.md`（UI/UX/交互/视觉/平面/工业设计）<br>`game_media_video.md`（游戏策划/编导/后期剪辑/MCN制作） | `minimal` / `sidebar` / `tech` | 1 页 |
     | **三、商业、增长与职能** | `sales_ka_bd.md`（政企KA/SaaS大客/地推渠道/招投标销售）<br>`customer_success_ops.md`（客户成功CSM/售后实施/商家运营）<br>`hr_admin_org.md`（招聘/HRBP/薪酬绩效/OD/行政总助）<br>`consulting_strategy_vc.md`（管顾MBB/战投FA/行研/企业战略） | `executive` / `classic` / `tech` | 1 页（高管可 2 页） |
     | **四、金融、财法与合规** | `finance_audit_tax.md`（财务/总账/FP&A/四大审计/税务内控）<br>`banking_securities_ins.md`（银行管培/柜员客户经理/券商投行/风控精算）<br>`legal_compliance_ip.md`（企业法务/律所非诉诉讼/数据合规/知识产权） | `classic` / `formal` / `executive` | 1 页（资深可 2 页） |
     | **五、硬科技、制造与工程** | `hardware_auto_chip.md`（芯片IC/嵌入式/新能源车三电智驾/机器人）<br>`supply_chain_mfg.md`（供应链/采购/计划PMC/物流/IE/质量QA/生产管理）<br>`civil_arch_energy.md`（土木建筑/机电造价/能源电力/化工环保） | `tech` / `classic` / `compact` | 1 页（资深可 2 页） |
     | **六、体制、医教与外企** | `soe_gov_campus.md`（国企/央企/事业单位/校招管培/党政综合）<br>`medical_pharma_bio.md`（三甲医生规培/药企MSL/CRA/生物医药研发）<br>`academic_edu_teacher.md`（高校教职/博士后/科研院所/K12与留学教培）<br>`mnc_bilingual_overseas.md`（外企双语/全英文/海外求职/海归，设 `lang: "en"`） | `formal` / `academic` / `classic` | 1 页（科研/医学/高管可 2 页） |
   - 若用户提供的是全经历主档案（参考 `<SKILL_DIR>/examples/master_profile_template.md`），先按目标 JD 裁剪保留最相关的经历与项目，再进入写作。

3. **禁止复读 + 独立归档 + 规范命名**：
   - 模块分工：「核心优势」≤2 行；「工作经历」写职责边界与业务规模；「核心项目」写攻坚方法与量化结果；每条 bullet 控制在 **≤2 行**。
   - 独立归档到 `output/<公司名>_<岗位名>_<YYYYMMDD>/`，正式 PDF 命名为 `<姓名>-<目标岗位>-<公司名>.pdf`。

---

## 标准执行流程（5 步闭环）

### 第 1 步：解析原始简历 + ATS 机器 X 光透视体检（兼容 PDF / DOCX / 图片 / 扫描件）
```bash
python "<SKILL_DIR>/scripts/extract_resume.py" "<原始简历路径>" --out "<OUT_DIR>/raw_resume.txt" --images-dir "<OUT_DIR>/resume_pages"
```
- 若原始简历是 `.pdf`，顺手运行 ATS 机器 X 光体检（改造完后加 `--after` 输出前后对比）：
  `python "<SKILL_DIR>/scripts/ats_xray.py" "<原始简历.pdf>" --after "<OUT_DIR>/<姓名>-<目标岗位>-<公司名>.pdf" --html "<OUT_DIR>/ats_xray_compare.html"`
- **若输出 `[IMAGE_ONLY_PDF]` 或 `[IMAGE_RESUME]`**：说明原简历是纯图片/扫描件/Canva 导出图，脚本已自动转为高清 PNG 落盘；请直接用视觉读取工具查看这些图片，将其中的完整真实信息转写并保存到 `<OUT_DIR>/raw_resume.txt` 后继续流程。
- 若用户直接粘贴文本或上传 JD 截图，同样先落盘到 `<OUT_DIR>/raw_resume.txt` 与 `<OUT_DIR>/target_jd.txt`。

### 第 2 步：五维匹配体检、国内 JD 暗坑排雷、薪资穿透与常识自检
- **五维加权评分（1.0–5.0）**：核心技能/资质命中率(30%)、业务与项目契合度(25%)、职级/年限匹配(20%)、量化成果稀缺度(15%)、硬性门槛合规度(10%)。综合 `< 3.5` 时必须建议谨慎投递或跳过。
- **国内 JD 暗坑雷达 + 薪资穿透与劳动法红线**：仅引用 JD 原文明确线索，标明 **`ask_stage`**（`业务/技术面` 或 `HR面/谈薪环节`）。同时在 `salary_and_offer_audit` 中做**实发固定底薪穿透测算**（如绩效占 40% 则直接算出 60% 固定底薪真实区间）、**劳动法/试用期合规红线核查**（如 3 年以上合同试用期法定上限 6 个月、试用期薪资不低于转正 80%），并给出明确的 **Offer 接/拒底线**。
- **原简历硬伤与逻辑常识自检（`sanity_checks`）**：可先运行 `python "<SKILL_DIR>/scripts/resume_sanity.py" "<OUT_DIR>/tailored_resume.json"` 检查空窗期/时间倒挂/模糊机构名（如“某银行/某公司”），同时结合行业常识核查机构地理/职级/指标合理性（如“国有大行总行不在某省”“多 Agent 端到端要求 P99 < 2s 违背工程常识”）。
- **高胜率替代赛道导航（`career_pivots`）+ 真实干货深挖追问（`evidence_prompts`）**：当匹配分 `< 4.0` 或存在高危暗坑时，必须给出 2–3 条高胜率替代赛道、具体目标岗位名与 BOSS/官网检索关键词；同时针对候选人**已有经历**提出 2–3 个具体回忆追问，引导用户补出真实但遗漏的数据或技术动作（绝不替用户编造）。
- **可选：目标公司外部公开背调（仅本地具备联网能力的 Agent）**：当目标公司为非头部/陌生公司且明确给出了公司全称时，执行 1 次联网检索核查公开裁员、欠薪、外包壳或融资/业务口碑，将**真实查到的线索**写入 `report_data.json` 的 `company_intel` 字段（`{summary, signals:[{source, type:"positive|warning|risk", detail, url}], verify_checklist}`）；查无公开负面时诚实写「未查到明显公开负面舆情」，严禁编造谣言。

### 第 3 步：生成结构化 JSON
1. `<OUT_DIR>/tailored_resume.json`：
   - `theme`（**8 套差异化骨架**）:
     - `"tech"`（现代单栏·色条底线，研发/AI/产品默认）
     - `"classic"`（经典居中+衬线双线，金融/咨询/外企/传统商务）
     - `"minimal"`（浅底头卡片+左侧竖杠，运营/新媒体/品牌/设计）
     - `"sidebar"`（现代左 30% / 右 70% 双栏，ATS 安全 DOM 顺序，产品/设计/跨境/全栈）
     - `"executive"`（深色顶部通栏 Banner，高管/总监/KA 销售/战略）
     - `"formal"`（国企/央企/银行全边框经典表格，原生带一寸照与政治面貌）
     - `"academic"`（学术衬线+教育置顶+论文悬挂缩进，高校/科研/医学博士）
     - `"compact"`（高密度单页压缩版，5 年+ 资深技术/硬科技塞进 1 页）
   - `accent`（可选，**6 套商务色板**）：`"blue"` | `"slate"` | `"teal"` | `"navy"` | `"burgundy"` | `"indigo"`（或自定义 `#RRGGBB`）
   - `lang`（可选，**中英双语**）：`"zh"`（默认中文） | `"en"`（外企/海归全英文自动切换英文标题与字体）
   - `candidate_type`: `"experienced"` | `"campus"`（校招自动教育置顶、“工作经历”改“实习经历”）
   - `max_pages`: `1`（默认，≤5 年及校招严控 1 页）或 `2`（资深专家/管理岗/医疗科研学术）
   - `basic`: `{name, target_role, years_of_exp, education_brief, phone, email, city, status, links: string[]}`（可选 `age`、`expected_salary`、`political_status`、`photo`；未提供照片时严禁虚构 `photo`）
   - `summary` (`string`), `experience` (`[{company, role, period, location, bullets}]`), `projects` (`[{name, role, period, tech_stack, bullets}]`), `skills` (`[{category, items}]`), `education` (`[{school, degree, major, period, honors}]`)
   - `custom_sections`（可选，多行业扩展）: `[{title: "代表论文 / 专利与软著 / 资格证书 / 作品集", items: string[]}]`
2. `<OUT_DIR>/report_data.json`：
   - `meta`: `{candidate_name, target_company, target_role, generated_at}`
   - `overall_score` (`number`), `verdict`, `verdict_reason`, `dimensions`, `jd_keyword_map` (`{matched: string[], highlighted: string[], missing_unfabricated: string[]}`), `red_flags` (`[{level, ask_stage, quote, risk, verify_question}]`), `salary_and_offer_audit` (`{claimed_range, estimated_fixed_base, hidden_deductions, labor_law_alert, offer_bottom_line}`), `sanity_checks` (`[{level, category, issue, fix}]`), `career_pivots` (`[{direction, why_fit, target_titles: string[], search_keywords: string[]}]`), `gaps_and_placeholders`, `evidence_prompts` (`[{target_bullet, recall_question, impact_if_true}]`), `diff_highlights`
   - `boss_messages`（可选，BOSS直聘 3 条开场白，**每条 ≤120 字**，严禁 `定制简历` 等穿帮词）
   - `outreach_messages`（可选，多渠道话术：`[{channel: "BOSS直聘"|"邮件自荐"|"网申开放题"|"内推私信"|"猎头沟通", style, message}]`）
   - `extra_scripts` (`[{scene, message}]`：已读不回捞人 + 防压薪应答)
   - `interview_qa`（5 道短板拷打题，含 `question`、`trap`、`star_outline`，推荐附 `follow_up` 与 `red_line`）

### 第 4 步：渲染 PDF / Word、交互报告并更新求职台账
```bash
python "<SKILL_DIR>/scripts/render_pdf.py" "<OUT_DIR>/tailored_resume.json" --out "<OUT_DIR>/<姓名>-<目标岗位>-<公司名>.pdf"
python "<SKILL_DIR>/scripts/render_report.py" "<OUT_DIR>/report_data.json" --html "<OUT_DIR>/job_fit_report.html" --md "<OUT_DIR>/job_fit_report.md"
python "<SKILL_DIR>/scripts/update_tracker.py" --report "<OUT_DIR>/report_data.json" --pdf "<OUT_DIR>/<姓名>-<目标岗位>-<公司名>.pdf" --tracker "output/tracker.csv"
```
- **可选同步导出 Word (`.docx`) 供猎头/二次微调**：
  `python "<SKILL_DIR>/scripts/render_docx.py" "<OUT_DIR>/tailored_resume.json" --out "<OUT_DIR>/<姓名>-<目标岗位>-<公司名>.docx"`
- *(常用参数：`--theme` 切 8 套骨架、`--accent` 切 6 套主色、`--lang zh|en` 切双语、`--pages 1|2` 控页数、`--photo` 贴证件照、`--anonymize` 生成脱敏分享版；本地可视化微调请运行 `python "<SKILL_DIR>/scripts/studio.py" "<OUT_DIR>/tailored_resume.json"`。)*

### 第 5 步：自动化质检与视觉验收（强制阻断门禁）
```bash
python "<SKILL_DIR>/scripts/verify_resume.py" --pdf "<OUT_DIR>/<姓名>-<目标岗位>-<公司名>.pdf" --json "<OUT_DIR>/tailored_resume.json" --raw "<OUT_DIR>/raw_resume.txt" --report "<OUT_DIR>/report_data.json" --jd "<OUT_DIR>/target_jd.txt" --preview "<OUT_DIR>/resume_preview.png"
```
必须返回退出码 `0`（页数合规、ATS 可提取、无残留符号与占位符、零编造/防拔高、算分一致、JD 暗坑引文真出自原文、话术合规），并用图像查看工具确认渲染预览图视觉无瑕疵后再交付。

---

## 高频实战快捷规则（避免踩坑与重复劳动）

1. **多岗位批量漏斗 PK 模式（1 份主档案 × N 条收藏 JD）**：
   - 当用户一次丢入多条 JD（如 3–10 个岗位）希望横向比选时：逐岗按上述流程独立归档到 `output/<公司>_<岗位>_<日期>/` 后，最后运行 1 条命令自动生成交互式横向 PK 决策总览页（按匹配分与高危暗坑自动分为「优先死磕 / 摸底面聊 / 止损劝退」三榜并直达各岗 PDF/Word/看板）：
     ```bash
     python "<SKILL_DIR>/scripts/render_batch_hub.py" "output" --out "output/batch_pk_dashboard.html"
     ```
2. **缺依赖自动引导**：若执行脚本报 `ModuleNotFoundError`（缺少 `pymupdf` / `python-docx` / `playwright`），直接提示用户运行：
   `pip install pymupdf python-docx playwright -i https://pypi.tuna.tsinghua.edu.cn/simple` 并用 `python "<SKILL_DIR>/scripts/doctor.py" --smoke` 验机。
3. **增量微调模式（用户补充真实经历或微调措辞）**：
   - 若用户在初版交付后补充了新真实数据（如“我其实还做过灰度发布，日均 5 万请求”）或要求压缩某条 bullet：**先将该新事实追加进 `<OUT_DIR>/raw_resume.txt`（保证事实底本同步）**，再仅增量修改 `<OUT_DIR>/tailored_resume.json` 后重跑第 4、5 步，切勿推倒重来浪费时间。
