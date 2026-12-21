# Changelog

All notable changes to **CN-Resume-Ops** will be documented in this file.

## [v3.5.0] - 2026-12-21
### Added
- **原简历 ATS 机器视角 X 光体检 (`scripts/ats_xray.py` + 网页端即时扫描)**：直接模拟北森/Moka/大厂网申系统的 PDF 文本块解析视角，定量打出 `0–100` ATS 分数，精准检测纯图片扫描件、多栏左右跳行乱序、Canva 碎行断字、尴尬 1.2 页尾页溢出与联系方式丢失，并支持 `--after` 生成改造前后对比 HTML。
- **多岗位批量横向 PK 决策总览看板 (`scripts/render_batch_hub.py`)**：自动汇总 `output/` 下多个岗位的分析报告与交付件，按五维分与高危暗坑自动划分「优先死磕 / 摸底面聊 / 止损劝退」三榜，支持一键筛选、直达各岗 PDF/Word/作战看板及导出横向 PK CSV。
- **目标公司外部公开背调雷达 (`company_intel`)**：`render_report.py` 与 `SKILL.md` 新增可选 `company_intel` 模块，支持具备联网能力的本地 Agent 自动核查陌生目标公司公开口碑/裁员/外包风险并附引用来源。

## [v3.0.0] - 2026-12-17
### Added
- **6 大类 × 22 个深度细分行业规则包 (`packs/*.md`)**：由原来的 5 个粗粒度包全面拆解扩容至 22 个正交细分内行包（覆盖后端/AI算法/前端客户端/产品数分/新媒体品牌/国内与跨境电商/UI视觉设计/游戏影视/政企KA销售/客户成功/HR行政/管顾战投/财务审计/银行券商保险/法务合规/芯片汽车硬件/供应链制造/土木能源/国企体制/医疗医药/科研教培/外企双语），仍按需单包加载，零上下文膨胀。
- **8 套真正不同骨架的专业 ATS 排版引擎 (`scripts/render_pdf.py`)**：在原有单栏与国企表格基础上，重磅新增 `sidebar`（左 30%/右 70% 现代双栏，保持 ATS 线性 DOM）、`executive`（深色通栏高管 Banner）、`academic`（学术衬线+教育置顶+论文悬挂缩进）、`compact`（高密度单页压缩版），并深度差异化 `classic`（居中衬线双线）与 `minimal`（浅色卡片+左侧色杠）。
- **6 套商务主色板 (`--accent`) + 中英双语模式 (`--lang zh|en`)**：所有 8 套版式均支持 `blue/slate/teal/navy/burgundy/indigo`（或自定义 `#RRGGBB`）自由组合，并原生支持外企/海归全英文简历自动切换英文标题与西文字体栈。
- **Word (`.docx`) 同步导出引擎 (`scripts/render_docx.py`)**：基于同一份 `tailored_resume.json` 导出猎头与网申友好的原生 `.docx`（支持 `**加粗**` 解析、右对齐时间制表位、主色边框、国企表格、证件照与 `--anonymize` 脱敏）。
- **本地 Studio (`scripts/studio.py`) 与 Cloudflare 在线体验版 (`web/`) 全面同步 v3.0**：支持 6 大类 22 行业分组选择、8 套差异化版式实时切换、6 色点选、中英双语切换以及浏览器端一键下载 Word 文档与 ATS PDF。

## [v2.0.0] - 2026-12-16
### Added
- **5 大行业按需规则包 (`packs/`) + 全经历主档案模板 (`examples/master_profile_template.md`)**：按目标岗位仅按需加载对应 1 个行业包（互联网研发 / 运营新媒体设计 / 销售政企BD / 财务法务工程 / 国企银行医疗科研），不污染大模型上下文。
- **双页资深/学术模式 (`--pages 1|2` / `max_pages`) 与自定义扩展模块 (`custom_sections`)**：支持论文、发明专利、科研课题、执业证书、作品集等非标模块；2 页模式自动附带舒适页边距、防孤立标题断页控制与页码页脚（`第 X 页 / 共 Y 页`）。
- **扫描件 PDF 与图片简历无缝兜底 (`scripts/extract_resume.py`)**：自动识别纯图片/Canva 导出 PDF 并渲染高清 PNG 页面（`--images-dir` + `[IMAGE_ONLY_PDF]` 标记），同时原生接收 `.png/.jpg/.webp` 简历截图（`[IMAGE_RESUME]`），交由多模态 Agent 视觉转写。
- **多渠道话术 (`outreach_messages`) 与智能同量纲衍生换算核验**：`verify_resume.py` 与 `render_report.py` 支持 BOSS直聘 / 邮件自荐 / 网申开放题等多渠道话术；零编造门禁自动识别基于原简历同量纲数字换算的衍生指标（如 `180人/120人 -> 150%`）避免误杀，同时仍 100% 拦截凭空捏造的数字。
- **可独立部署的公益在线体验版 (`web/`)**：原生支持 **Cloudflare Workers + KV**（免短信零外部数据库，单 IP 5次/天 + 全站 500次/天熔断，同时也兼容 Vercel）+ 阿里云百炼（默认性价比最优 `qwen-plus`）+ 服务端 7 项防幻觉门禁与自动自修，供不装 Skill 的普通求职者零门槛体验（详见 `web/DEPLOY.md`）。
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
