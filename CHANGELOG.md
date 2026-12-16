# Changelog

All notable changes to **CN-Resume-Ops** will be documented in this file.

## [v2.0.0] - 2026-12-16
### Added
- **零安装纯浏览器网页工作台 (`docs/studio.html`)**：不用装 Python/CLI 也能跑完完整 `CN-Resume-Ops` 核心闭环（100% 本地浏览器运行，简历零上传）：① 贴旧简历 + 目标 JD + 选行业规则包，一键生成专属靶向分析 Prompt 发给任意大模型（DeepSeek/Kimi/豆包/ChatGPT/Claude）；② 粘回 AI 结果，浏览器本地直接运行 7 项代码级零编造 & JD 引文防脑补门禁（支持一键演示抓包 AI 造假）；③ 渲染交互式《求职作战看板》与靶向定制 ATS PDF（附可选微调与一键脱敏）。
- **5 大行业按需规则包 (`packs/`) + 全经历主档案模板 (`examples/master_profile_template.md`)**：按目标岗位仅按需加载对应 1 个行业包（互联网研发 / 运营新媒体设计 / 销售政企BD / 财务法务工程 / 国企银行医疗科研），不污染大模型上下文。
- **双页资深/学术模式 (`--pages 1|2` / `max_pages`) 与自定义扩展模块 (`custom_sections`)**：支持论文、发明专利、科研课题、执业证书、作品集等非标模块；2 页模式自动附带舒适页边距、防孤立标题断页控制与页码页脚（`第 X 页 / 共 Y 页`）。
- **扫描件 PDF 与图片简历无缝兜底 (`scripts/extract_resume.py`)**：自动识别纯图片/Canva 导出 PDF 并渲染高清 PNG 页面（`--images-dir` + `[IMAGE_ONLY_PDF]` 标记），同时原生接收 `.png/.jpg/.webp` 简历截图（`[IMAGE_RESUME]`），交由多模态 Agent 视觉转写。
- **多渠道话术 (`outreach_messages`) 与智能同量纲衍生换算核验**：`verify_resume.py` 与 `render_report.py` 支持 BOSS直聘 / 邮件自荐 / 网申开放题等多渠道话术；零编造门禁自动识别基于原简历同量纲数字换算的衍生指标（如 `180人/120人 -> 150%`）避免误杀，同时仍 100% 拦截凭空捏造的数字。
- **扩充至 7 大行业基准回归 + 图片/扫描件兜底自检**：新增 Case 07（医学博士/三甲医院 2 页科研简历 + 论文专利模块 + 衍生换算 + 多渠道话术），回归 7/7 通过、反作弊对抗 7/7 全拦截。

## [v1.1.0] - 2026-12-16
### Added
- **本地可视化微调器 `scripts/studio.py`**：零第三方 Web 框架依赖，一条命令在浏览器中可视化修改简历、实时预览单页 A4 排版、上传一寸证件照并一键导出正式/脱敏 PDF。
- **国企/央企/银行经典表格式模板 (`--theme formal`)**：新增第 4 套深蓝灰表格式单页中文模板，完美支持一寸证件照与政治面貌字段。
- **JD 原文引用防脑补核验 (`--jd`)**：`verify_resume.py` 新增 `--jd` 参数，自动核验所有 `red_flags[].quote` 均真实出自目标 JD 原文；同步扩展至 7 项对抗攻击测试。
- **GitHub Pages 在线交互体验页 (`docs/`)**：访客无需安装即可在线体验交互式《求职作战看板》与 4 套单页中文模板切换。
- **GitHub Actions 持续集成 (`.github/workflows/ci.yml`)**：每次推送自动执行环境冒烟、6 行业跨领域回归与 7 项反作弊对抗拦截测试。

### Fixed
- 修复 `benchmark/run_benchmark.py` 与 `benchmark/test_negative_gates.py` 跨平台路径兼容性（Windows / macOS / Linux 全兼容）。
- 修复 `formal` 模板奇数项基础信息时自动跨列合并，消除多余占位符。

## [v1.0.0] - 2026-12-10
### Added
- 首发 `cn-resume-ops` 中文求职靶向简历与 JD 排雷 AI Skill（兼容 `npx skills add` 标准）。
- 核心脚本套件：`extract_resume.py`、`render_pdf.py`（3 套主题 + 校/社招切换 + 一寸证件照 + 深度脱敏）、`render_report.py`（内联 SVG 五维雷达图 + `localStorage` 备战打卡 + 打印背题）、`verify_resume.py`（零编造与防隐性拔高门禁）、`update_tracker.py`（原子去重防公式注入）、`doctor.py`。
- 6 大真实行业（运营 / 销售 / 银行校招 / 设计 / 财务 / 后端）全链路压测与反作弊对抗测试。
