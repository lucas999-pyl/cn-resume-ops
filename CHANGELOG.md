# Changelog

All notable changes to **CN-Resume-Ops** will be documented in this file.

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
