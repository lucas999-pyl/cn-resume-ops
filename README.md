# CN-Resume-Ops v4.0：中文全行业靶向简历与 JD 排雷 AI Skill

[![CI Regression & Gates](https://github.com/Lucas999-Pyl/cn-resume-ops/actions/workflows/ci.yml/badge.svg)](https://github.com/Lucas999-Pyl/cn-resume-ops/actions/workflows/ci.yml)
![22 细分行业规则包](https://img.shields.io/badge/深度行业覆盖-22%20个细分规则包-1D4ED8)
![8 套差异化版式](https://img.shields.io/badge/专业排版-8套骨架%20×%206色板%20×%20PDF%2BWord-0F766E)
![100% 本地隐私](https://img.shields.io/badge/隐私安全-100%25本地不上传-059669)
![MIT 开源](https://img.shields.io/badge/开源协议-MIT-334155)

> **🌐 [不想装 Skill？作者自费在线免费体验版（支持 22 行业 + 8 套版式 + 6 配色 + PDF/Word 导出，单 IP 每天免费 5 次）](https://cn-resume-ops-web.cn-resume-ops.workers.dev/)**
> **👀 [5 大行业全链路实测静态展示（旧简历 + 目标 JD ⟶ 排雷作战看板 + 定制 PDF + 脱敏版）](https://lucas999-pyl.github.io/cn-resume-ops/)**

专为**中国国内全行业求职环境**打造的开源 **AI Agent Skill**：拿着你已有的旧简历（PDF / Word / Markdown / 手机截图 / Canva 扫描件）或全经历主档案 + 一条具体岗位 JD → **按需加载 22 个细分行业内行规则包之一 → 五维匹配诊断（值不值得投）→ 扒出国内 JD 暗坑并区分提问轮次 → 7 项代码级门禁盯死 AI 绝不编造数据或隐性拔高 → 输出 8 套差异化专业版式 × 6 配色 × 中英双语的 ATS PDF 与 Word (`.docx`)、多渠道沟通话术、5 道短板拷打题与求职台账 `tracker.csv`**。

---

## 架构闭环

```mermaid
flowchart LR
    A["现有简历 / 主档案<br/>(PDF/DOCX/MD/截图/扫描件)"] --> B["extract_resume.py<br/>文本提取 + 扫描件自动转PNG"]
    J["目标岗位 JD<br/>(BOSS/网申/邮件/猎头)"] --> C["Agent 按需加载 22 行业包之一<br/>五维评分 + JD排雷 + 零编造改写"]
    B --> C
    C --> D["render_pdf.py / render_docx.py<br/>8套骨架 · 6配色 · 中英双语 · PDF+Word"]
    C --> E["render_report.py<br/>SVG雷达图 · ATS词表 · 多渠道话术"]
    C --> F["update_tracker.py<br/>原子去重求职台账 tracker.csv"]
    D & E & J --> G["verify_resume.py<br/>页数/ATS/零编造/同量纲换算/JD原文门禁"]
    D -.本地可视化微调.-> H["studio.py<br/>零依赖本地预览 · 切8版式/6色 · 导PDF/Word"]
```

---

## 为什么必须用确定性代码门禁 + 细分内行规则包，而不是直接裸聊大模型？

| 能力维度 | 普通 AI 对话 / 市面收费改简历 | **CN-Resume-Ops v3.0（开源免费）** |
| :--- | :--- | :--- |
| **隐私安全** | 需上传简历到第三方云端服务器 | **100% 本地运行**，简历绝不离开你的电脑 |
| **防胡编与防吹牛** | 经常瞎编数据、把“熟悉”吹成“精通” | **7 项代码级反作弊门禁**：拦截假公司/假年份/假指标/隐性拔高/假 JD 引文，智能放行同量纲合法换算（如 `62%→81%` 推导 `+19%`） |
| **ATS 机器 X 光透视** | 只改文字，不管原 PDF 是纯图还是双栏乱序 | **`ats_xray.py` + 网页端即时体检**：直接还原北森/Moka 机器解析你原 PDF 的真实分数与碎行/空白症状，前后量化对比一目了然 |
| **多岗批量横向 PK** | 投 10 家公司开 10 个聊天窗，彻底没法比 | **`render_batch_hub.py` 一键生成《多岗位横向 PK 决策总览室》**：自动分三榜（优先死磕/谨慎摸底/止损劝退），附外部公司背调与 `tracker.csv` 台账 |
| **多行业深度适配** | 只会写互联网 STAR 套话，跨行全翻车 | **6 大类 22 个深度细分行业规则包 (`packs/`)** 按需单包加载（不污染上下文），覆盖 95%+ 国内求职岗位，内置内行 6 秒审阅信号、正反改写范例与行业专属 JD 暗坑 |
| **真实输入兼容** | 遇到扫描件 PDF / 手机截图直接报错 | **自动识别纯图片 PDF 转 PNG + 直读简历截图**，配合全经历主档案模板 (`examples/master_profile_template.md`) 按岗裁剪 |
| **专业排版交付** | 撑成 1.3 页或千篇一律换皮模板 | **8 套真正不同骨架的专业版式 × 6 套主色板 × 中英双语 (`zh`/`en`) × 1–2 页自适应 × PDF + Word (`.docx`) 双格式交付**，100% ATS 可选中 |
| **全链路求职辅助** | 照搬欧美 Cover Letter 或只说“建议跳过” | **国内 JD 暗坑排雷 + 真实薪资穿透与劳动法红线 + 原简历常识自检 + 高胜率替代赛道导航 + 真实干货深挖追问（支持增量补录重算）+ 多渠道话术 + 一键脱敏版** |

---

## 22 个深度细分行业规则包（按需加载 1 个，零上下文膨胀）

| 行业大类 | 覆盖细分岗位与规则包 (`packs/`) |
| :--- | :--- |
| **一、互联网与泛科技** | `tech_backend_infra`（后端/架构/运维/测开/安全）· `tech_ai_algorithm`（大模型/Agent/算法）· `tech_frontend_mobile`（前端/客户端/小程序）· `product_data_pm`（产品经理/商业化/数分） |
| **二、运营、内容与设计** | `newmedia_brand_pr`（新媒体/私域/品牌PR）· `ecommerce_crossborder`（国内电商/直播投流/亚马逊TikTok跨境）· `design_ui_visual`（UI/UX/视觉/平面/工业设计）· `game_media_video`（游戏策划/编导后期/MCN） |
| **三、商业、增长与职能** | `sales_ka_bd`（政企KA/SaaS大客/渠道招投标）· `customer_success_ops`（客户成功CSM/实施/商家运营）· `hr_admin_org`（招聘/HRBP/薪酬OD/行政总助）· `consulting_strategy_vc`（管顾MBB/战投FA/行研战略） |
| **四、金融、财法与合规** | `finance_audit_tax`（财务总账/FP&A/四大审计/税务）· `banking_securities_ins`（银行管培/券商投行/风控精算）· `legal_compliance_ip`（企业法务/律所/数据合规/知产） |
| **五、硬科技、制造与工程** | `hardware_auto_chip`（芯片IC/嵌入式/新能源车智驾/机器人）· `supply_chain_mfg`（供应链/采购/PMC/物流/IE质量）· `civil_arch_energy`（土木建筑/机电造价/能源化工） |
| **六、体制、医教与外企** | `soe_gov_campus`（国企央企/事业单位/校招管培）· `medical_pharma_bio`（三甲规培/药企MSL/CRA/生医研发）· `academic_edu_teacher`（高校教职/博士后/K12留学教培）· `mnc_bilingual_overseas`（外企全英文/海外求职） |

## 8 套差异化专业排版骨架 × 6 套商务色板 × 中英双语

| 版式骨架 (`--theme`) | 视觉结构特征 | 推荐适用人群 |
| :--- | :--- | :--- |
| **`tech`** | 现代单栏 + 顶部色条底线 + 清晰胶囊技术标签 | 互联网研发 / AI 算法 / 产品 / 通用首选 |
| **`classic`** | 居中姓名头 + 传统衬线字体 + 经典双横线分节 | 金融投行 / 管顾 / 外企 / 法务 / 传统名企 |
| **`minimal`** | 浅色圆角头卡片 + 左侧粗色竖杠分节，留白清爽 | 新媒体运营 / 品牌市场 / UI 视觉设计 / 校招 |
| **`sidebar`** | **现代左 30% / 右 70% 双栏布局**（保持 ATS 线性 DOM） | 产品 / 交互设计 / 前端全栈 / 跨境电商 |
| **`executive`** | **深色顶部通栏旗帜 Banner** + 高管摘要区 | 总监 / 负责人 / 政企 KA 销售 / 战略管理 |
| **`formal`** | **国企/央企/银行全边框经典表格** + 一寸照 + 政治面貌 | 国企 / 央企 / 银行校招社招 / 事业单位 |
| **`academic`** | **学术衬线体 + 教育置顶 + 论文专利悬挂缩进** | 科研院所 / 博士后 / 高校教职 / 三甲医学博士 |
| **`compact`** | **高密度紧致单页排版**，信息量提升约 25% | 5 年+ 资深技术 / 芯片硬件 / 追求一页装全的候选人 |

*(任意骨架均支持 `--accent blue|slate|teal|navy|burgundy|indigo` 切换 6 套主色板、支持 `--lang zh|en` 中英双语自动切换、支持 `--pages 1|2` 与 `render_docx.py` 同步输出 Word `.docx`。)*

---

## 1 分钟快速安装（面向 AI Agent 用户）

### 第 1 步：一键安装 Skill（已通过官方 `skills` CLI 实测）
```bash
npx skills add Lucas999-Pyl/cn-resume-ops -g -y
```
*(或手动克隆/下载 ZIP 后复制到对应工具的 skills 目录：`~/.gemini/config/skills/`、`~/.claude/skills/`、`.cursor/skills/`、`~/.codex/skills/`)*

### 第 2 步：安装 Python 依赖（清华源，任意目录可直接复制运行）
> 前置要求：Python 3.9+（Windows 安装时请勾选 `Add Python to PATH`）。

```bash
pip install pymupdf python-docx playwright -i https://pypi.tuna.tsinghua.edu.cn/simple
```
*(若你是克隆了本仓库在项目目录内，可运行 `python scripts/doctor.py --smoke` 做 3 秒全自动验机；脚本会自动复用本机已安装的 Chrome / Edge，通常无需额外下载浏览器。)*

### 第 3 步：直接开始用
对着你的 AI Agent（Antigravity / Claude Code / Cursor / Codex）说：
> “用 `cn-resume-ops` 分析我桌面上的 `我的简历.pdf`（支持 Word/截图/扫描件）和下面这条目标岗位 JD，生成定制简历 PDF/Word 和排雷作战看板。”

---

## 常用命令行与自部署 Web 版

- **启动本地可视化微调器**：`python scripts/studio.py tailored_resume.json`（支持 8 版式 / 6 配色 / 中英切换 / 一键导 PDF & Word）
- **一键切换 8 套版式 + 6 套主色 + 中英双语**：
  ```bash
  python scripts/render_pdf.py tailored_resume.json --out out.pdf --theme sidebar --accent teal
  python scripts/render_pdf.py tailored_resume.json --out out_en.pdf --theme classic --accent navy --lang en
  ```
- **同步导出 ATS / 猎头友好 Word (`.docx`)**：
  ```bash
  python scripts/render_docx.py tailored_resume.json --out out.docx --theme tech --accent blue
  ```
- **开启 2 页资深/学术模式 / 证件照 / 一键脱敏**：
  ```bash
  python scripts/render_pdf.py tailored_resume.json --out out.pdf --pages 2 --photo "证件照.jpg"
  python scripts/render_pdf.py tailored_resume.json --out anon.pdf --anonymize
  ```
- **原 PDF 机器视角 ATS X 光体检对比**：
  ```bash
  python scripts/ats_xray.py "原简历.pdf" --after "定制简历.pdf" --html ats_xray_compare.html
  ```
- **一键汇总多岗位横向 PK 决策总览室**：
  ```bash
  python scripts/render_batch_hub.py output --out output/batch_pk_dashboard.html
  ```
- **全量回归与反作弊自测**：
  ```bash
  python benchmark/run_benchmark.py
  python benchmark/test_negative_gates.py
  ```
- **想一键自部署公开在线体验版（Cloudflare Workers + KV 限额 + 阿里云百炼，也兼容 Vercel）？** 详见 [web/DEPLOY.md](web/DEPLOY.md)。

---

## License
本项目采用 [MIT License](LICENSE) 开源，欢迎 Star、提 Issue 或贡献新行业规则包与版式模板！
