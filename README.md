# CN-Resume-Ops：中文求职靶向简历与 JD 排雷 AI Skill

[![CI Regression & Gates](https://github.com/Lucas999-Pyl/cn-resume-ops/actions/workflows/ci.yml/badge.svg)](https://github.com/Lucas999-Pyl/cn-resume-ops/actions/workflows/ci.yml)
![100% 本地隐私](https://img.shields.io/badge/隐私安全-100%25本地不上传-059669)
![MIT 开源](https://img.shields.io/badge/开源协议-MIT-1D4ED8)
![跨行业压测](https://img.shields.io/badge/跨行业回归-6%2F6通过·7%2F7反作弊拦截-0F766E)
![多Agent通用](https://img.shields.io/badge/兼容-Antigravity%20|%20Claude%20Code%20|%20Cursor%20|%20Codex-334155)

> **👉 [点击在线体验交互式《求职作战看板》与 4 套单页模板 Live Demo](https://lucas999-pyl.github.io/cn-resume-ops/)**（无需安装，打开即玩）

灵感来自 GitHub 爆火海外项目 `career-ops`，专为**中国国内求职环境（BOSS直聘 / 校招 / 社招 / 国企银行 / 大小厂）**深度本土化重构：不用手写 `cv.md`、严格单页 A4 中文 ATS PDF、代码级零编造与防隐性拔高门禁、国内 JD 暗坑排雷、本地可视化 Studio 微调器。

---

## 架构闭环

```mermaid
flowchart LR
    A["现有简历<br/>(.pdf / .docx / .md)"] --> B["extract_resume.py<br/>含页眉/表格/文本框提取"]
    J["目标岗位 JD<br/>(BOSS直聘 / 官网)"] --> C["Agent 匹配体检<br/>五维评分 + JD暗坑 + 零编造改写"]
    B --> C
    C --> D["render_pdf.py<br/>4套主题 · 校/社招 · 证件照 · 脱敏"]
    C --> E["render_report.py<br/>SVG雷达图 · 备战打卡 · 一键复制话术"]
    C --> F["update_tracker.py<br/>原子去重求职台账 tracker.csv"]
    D & E & J --> G["verify_resume.py<br/>单页/ATS/零编造/防拔高/JD原文门禁"]
    D -.可视化手动微调.-> H["studio.py<br/>零依赖本地 Web 实时预览导 PDF"]
```

---

## 为什么比市面上 99 元收费改简历工具更硬核？

| 对比维度 | 市面 99 元收费改简历 / 普通 AI 对话 | **CN-Resume-Ops（开源免费）** |
| :--- | :--- | :--- |
| **隐私安全** | 需上传简历到第三方云端服务器 | **100% 本地运行**，简历绝不离开你的电脑 |
| **防胡编与防吹牛** | 经常瞎编数字、把“熟悉”吹成“精通” | **7 项代码级反作弊门禁**：拦截虚假公司/年份/指标、隐性拔高词及 AI 脑补假 JD 暗坑 |
| **排版交付** | 只给纯文字或撑成 2 页的丑模板 | **严格 1 页 A4 中文商务 PDF**（4 套主题含国企经典表格、校/社招切换、可选一寸证件照） |
| **可视化微调** | 改一句话要重新对话或手改代码 | 内置 **`studio.py` 本地可视化微调器**，浏览器改字/换皮肤/传照片实时导 PDF |
| **国内招聘实战** | 照搬欧美 Cover Letter | **国内 JD 暗坑排雷（区分技术面/HR谈薪面）+ BOSS直聘全链路话术 + 备战打卡看板** |
| **发帖求助隐私** | 手动打码截丑图 | `--anonymize` **一键全量脱敏**（姓名/手机/公司/学校/照片全抹除），直接发小红书/牛客 |

---

## 成品实拍预览

### 1. 4 套严格单页 A4 中文 ATS 模板 + 一键脱敏版
| 社招深海蓝（`tech`） | 国企银行经典表格（`formal` + 一寸照） | 校招教育置顶（`minimal`） | 一键脱敏求助版（`--anonymize`） |
| :---: | :---: | :---: | :---: |
| ![tech](examples/preview_tech.png) | ![formal](examples/preview_formal.png) | ![campus](examples/preview_campus.png) | ![anon](examples/preview_anonymized.png) |

### 2. 离线交互式「求职作战看板」（SVG 五维雷达图 + 暗坑排雷 + 备战打卡 + 打印背题）
![report](examples/preview_report.png)

---

## 1 分钟保姆级安装（小白友好）

### 第 1 步：一键安装 Skill（已通过官方 `skills` CLI 实测验证）
```bash
npx skills add Lucas999-Pyl/cn-resume-ops -g -y
```
*(或手动克隆/下载 ZIP 后复制到对应工具的 skills 目录：`~/.gemini/config/skills/`、`~/.claude/skills/`、`.cursor/skills/`、`~/.codex/skills/`)*

### 第 2 步：安装 Python 依赖并 3 秒验机（清华源，国内秒下）
> 前置要求：Python 3.9+（Windows 安装时请勾选 `Add Python to PATH`）。

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
python scripts/doctor.py --smoke
```
*(脚本会自动检测本机已安装的 Chrome / Edge 浏览器，通常无需额外下载；若提示缺浏览器再运行 `playwright install chromium`。)*

### 第 3 步：直接开始用
对着 AI 说：
> “用 `cn-resume-ops` 分析我桌面上的 `我的简历.docx` 和下面这条 BOSS直聘 JD，生成定制一页简历和排雷作战看板。”

---

## 本地可视化 Studio 与常用快捷命令

生成 `tailored_resume.json` 后，如果你不想手改 JSON，一条命令启动**零依赖本地可视化微调器**：
```bash
python scripts/studio.py examples/sample_campus_resume.json
```
浏览器自动打开 `http://127.0.0.1:8765`，左边改字/切换 4 套主题/上传一寸证件照，右边实时看单页 A4 效果，点一下直接导出正式 PDF 或脱敏 PDF！

其他命令行快捷操作：
- **一键切换 4 套皮肤**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --theme formal`（可选 `tech` / `classic` / `minimal` / `formal`）
- **附带一寸证件照**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --photo "证件照.jpg"`
- **一键脱敏分享版**：`python scripts/render_pdf.py tailored_resume.json --out anon.pdf --anonymize`
- **全量回归与反作弊自测**：
  ```bash
  python benchmark/run_benchmark.py
  python benchmark/test_negative_gates.py
  ```

---

## License
本项目采用 [MIT License](LICENSE) 开源，欢迎 Star、提 Issue 或贡献新行业模板！
