---
name: cn-resume-ops
description: 中国本土化求职靶向简历与 JD 排雷技能。读取用户现有中文简历（PDF/Word/Markdown/文本）与目标岗位 JD（BOSS直聘/拉勾/大厂官网），严守“零编造与防隐性拔高”契约，按岗位独立归档输出：(1) 1-5分五维匹配体检与国内JD暗坑排雷报告（区分一面/HR面提问轮次）；(2) 严格控在一页A4、ATS可选中文字的中文商务定制版PDF简历（支持社招/校招模式与脱敏模式）；(3) BOSS直聘全链路话术包（开场白+已读不回捞人+防压薪）；(4) 5道针对简历短板的面试拷打题与STAR框架；(5) 自动求职台账 tracker.csv。
---

# CN-Resume-Ops：中文求职靶向简历与排雷工作流

本 Skill 将本地 AI Agent（Antigravity / Claude Code / Cursor / Codex）转化为**中文求职参谋与单页 PDF 简历工坊**，专为中国国内招聘环境深度适配。

> **路径约定**：下文中的 `<SKILL_DIR>` 指本 `SKILL.md` 所在的绝对目录路径。执行脚本时**必须**使用双引号包裹路径以兼容中文和空格。

## 核心铁律（不可违背）

1. **零编造与防隐性拔高契约（Zero-Hallucination & Anti-Inflation）**：
   - **严禁捏造**：禁止虚构原简历不存在的公司名、职位、在职起止年份、学历、技术栈或量化数据。
   - **严禁隐性拔高**：
     - 禁止把“了解 / 熟悉 / 熟练”升级为 **`精通`**；
     - 禁止把“参与 / 核心开发”升级为 **`主导`** 或 **`独立负责`**；
     - 禁止擅自篡改指标口径（如把 `平均响应` 偷偷改成 `P50/P99`）；
     - 禁止把“会写简单前端联调”吹成 **`全栈交付能力`**。
   - **严禁在正式 PDF 中留草稿占位符**：若某条经历缺量化数据，PDF 正文必须写成**自然、诚实、可直接投递的定性表述**（绝不输出 `[待补充]` 黄色块防止用户误投社死），将“建议补齐的数据”统一收敛在诊断报告的「待补强项」中提醒用户。
2. **禁止信息复读与篇幅失衡**：
   - **严格模块分工**：「核心优势」限 2 行（定位 + 核心栈 + 1 组最硬数据）；「工作经历」写**职责边界、业务规模与团队协作**；「核心项目」写**技术攻坚、选型与量化结果**，禁止同一项目在工作经历和项目经历中重复铺陈细节。每条 bullet 控制在 **≤2 行**。
3. **按岗位独立归档 + 规范中文命名**：
   - 每次分析输出到独立子目录 `output/<公司名>_<岗位名>_<YYYYMMDD>/`，避免多岗位投递互相覆盖；
   - 正式 PDF 命名为 `<姓名>-<目标岗位>-<公司名>.pdf`（直接可用于 BOSS直聘/邮箱附件投递）。

---

## 标准执行流程（5 步闭环）

### 第 1 步：解析原始简历并准备归档目录
将原始简历提取为纯文本并保存到本次岗位归档目录 `<OUT_DIR>`（如 `output/某科技公司_AI_Agent工程师_20261210`）：
```bash
python "<SKILL_DIR>/scripts/extract_resume.py" "<原始简历路径>" --out "<OUT_DIR>/raw_resume.txt"
```
若用户直接粘贴了简历文本，写入 `<OUT_DIR>/raw_resume.txt`。同时将目标 JD 保存至 `<OUT_DIR>/target_jd.txt`。

### 第 2 步：五维匹配体检与国内 JD 暗坑排雷
- **五维加权评分（1.0–5.0）**：核心技能命中率(30%)、业务与项目契合度(25%)、职级/年限匹配(20%)、量化成果稀缺度(15%)、硬性门槛合规度(10%)。综合 `< 3.5` 时必须建议谨慎投递/跳过。
- **国内 JD 暗坑雷达**：仅在 JD 原文出现明确线索时触发，必须标明 **`ask_stage`（建议提问轮次：`业务/技术面` 或 `HR面/谈薪环节`）**——**严禁建议求职者在技术一面问薪资结构或加班调休**！反问话术必须采用“正向切入 + 借业务问边界”的高情商表达。

### 第 3 步：生成结构化 JSON（严格遵循字段类型）
1. `<OUT_DIR>/tailored_resume.json`：
   - `theme` (`string`): `"classic"`（商务黑灰）| `"tech"`（深海蓝）| `"minimal"`（雅致青灰）| `"formal"`（国企/银行经典表格式）
   - `candidate_type` (`string`): `"experienced"`（社招：经历优先）| `"campus"`（校招/应届生：教育背景自动置顶，工作经历自动改为“实习经历”）
   - `basic` (`object`): `{name, target_role, years_of_exp, education_brief, phone, email, city, status, links: string[]}`（社招务必填写 `years_of_exp` 与 `education_brief` 方便 HR 前 6 秒初筛；可选 `age`、`expected_salary`、`political_status`、`photo`；未提供照片路径时严禁虚构 `photo`）
   - `summary` (`string`): 严格 ≤2 行，严禁隐性拔高
   - `experience` (`array`): `[{company, role, period, location, bullets: string[]}]`
   - `projects` (`array`): `[{name, role, period, tech_stack: string, bullets: string[]}]`
   - `skills` (`array`): `[{category: string, items: string}]`（外语能力单独归类或放教育/其他，不混入后端框架）
   - `education` (`array`): `[{school, degree, major, period, honors: string}]`
2. `<OUT_DIR>/report_data.json`：
   - `meta`: `{candidate_name, target_company, target_role, generated_at}`
   - `overall_score` (`number`), `verdict` (`string`), `verdict_reason` (`string`)
   - `dimensions`: `[{name, weight, score, comment}]`
   - `red_flags`: `[{level: "high"|"medium"|"info", ask_stage: "业务/技术面"|"HR面/谈薪环节", quote, risk, verify_question}]`
   - `gaps_and_placeholders`: `[{gap, action}]`
   - `diff_highlights`: `[{section, before, after, why}]`
   - `boss_messages`: 3 条严格 **≤120 字** 的开场白 `[{style, message}]`（按收件人区分：**发给 HR ≤80 字 / 发给技术 Leader ≤100 字 / 极简破冰 ≤60 字**；严禁出现 `定制简历`、`符合贵司要求` 等穿帮/油腻词）
   - `extra_scripts`: `[{scene, message}]`（附赠 1 条“24小时已读不回体面捞人话术” + 1 条“防压薪期望薪资应答话术”）
   - `interview_qa`: 5 道针对简历短板的拷打题 `[{question, trap, star_outline}]`

### 第 4 步：渲染单页中文 PDF、交互报告并更新求职台账
```bash
python "<SKILL_DIR>/scripts/render_pdf.py" "<OUT_DIR>/tailored_resume.json" --out "<OUT_DIR>/<姓名>-<目标岗位>-<公司名>.pdf"
python "<SKILL_DIR>/scripts/render_report.py" "<OUT_DIR>/report_data.json" --html "<OUT_DIR>/job_fit_report.html" --md "<OUT_DIR>/job_fit_report.md"
python "<SKILL_DIR>/scripts/update_tracker.py" --report "<OUT_DIR>/report_data.json" --pdf "<OUT_DIR>/<姓名>-<目标岗位>-<公司名>.pdf" --tracker "output/tracker.csv"
```
*(如需发小红书/牛客请人帮看简历，可加 `--anonymize` 额外渲染脱敏预览版；可用 `--theme classic|tech|minimal|formal` 一键切换皮肤；用户想手动微调措辞或换证件照，可提示运行 `python "<SKILL_DIR>/scripts/studio.py" "<OUT_DIR>/tailored_resume.json"` 打开本地可视化微调器。)*

### 第 5 步：自动化质检与视觉验收（强制阻断门禁）
```bash
python "<SKILL_DIR>/scripts/verify_resume.py" --pdf "<OUT_DIR>/<姓名>-<目标岗位>-<公司名>.pdf" --json "<OUT_DIR>/tailored_resume.json" --raw "<OUT_DIR>/raw_resume.txt" --report "<OUT_DIR>/report_data.json" --jd "<OUT_DIR>/target_jd.txt" --preview "<OUT_DIR>/resume_preview.png"
```
必须返回退出码 `0`（严格 1 页、ATS 可提取、无残留符号、无草稿占位符、无虚假事实/隐性拔高、JD 暗坑引文均出自原文、BOSS 话术 ≤120 字且无穿帮词），并用图像查看工具确认 `resume_preview.png` 视觉无瑕疵后再交付用户。
