# CN-Resume-Ops v2.0：中文全行业靶向简历与 JD 排雷 AI Skill

[![CI Regression & Gates](https://github.com/Lucas999-Pyl/cn-resume-ops/actions/workflows/ci.yml/badge.svg)](https://github.com/Lucas999-Pyl/cn-resume-ops/actions/workflows/ci.yml)
![100% 本地隐私](https://img.shields.io/badge/隐私安全-100%25本地不上传-059669)
![MIT 开源](https://img.shields.io/badge/开源协议-MIT-1D4ED8)
![跨行业压测](https://img.shields.io/badge/跨行业回归-7%2F7通过·7%2F7反作弊拦截-0F766E)
![多Agent通用](https://img.shields.io/badge/兼容-Antigravity%20|%20Claude%20Code%20|%20Cursor%20|%20Codex-334155)

> **👀 [5 大行业全链路实测在线演示（旧简历 + 目标 JD ⟶ 排雷作战看板 + 定制 PDF + 脱敏版）](https://lucas999-pyl.github.io/cn-resume-ops/)**
> **🌐 [不想装 Skill？在线公益体验版（直接传简历 + 贴 JD 体验，每人每天免费 5 次）](https://cn-resume-ops-web.cn-resume-ops.workers.dev/)**

专为**中国国内全行业求职环境**打造的开源 **AI Agent Skill**：拿着你已有的旧简历（PDF / Word / Markdown / 手机截图 / Canva 扫描件）或全经历主档案 + 一条具体岗位 JD → **五维匹配诊断（值不值得投）→ 扒出国内 JD 暗坑并区分提问轮次 → 7 项代码级门禁盯死 AI 绝不编造数据或隐性拔高 → 输出 1–2 页 ATS 中文 PDF、多渠道沟通话术、5 道短板拷打题与求职台账 `tracker.csv`**。

---

## 架构闭环

```mermaid
flowchart LR
    A["现有简历 / 主档案<br/>(PDF/DOCX/MD/截图/扫描件)"] --> B["extract_resume.py<br/>文本提取 + 扫描件自动转PNG"]
    J["目标岗位 JD<br/>(BOSS/网申/邮件)"] --> C["Agent 按需加载 1 个行业包<br/>五维评分 + JD排雷 + 零编造改写"]
    B --> C
    C --> D["render_pdf.py<br/>4套皮肤 · 1-2页 · 自定义模块 · 证件照 · 脱敏"]
    C --> E["render_report.py<br/>SVG雷达图 · 备战打卡 · 多渠道话术"]
    C --> F["update_tracker.py<br/>原子去重求职台账 tracker.csv"]
    D & E & J --> G["verify_resume.py<br/>页数/ATS/零编造/同量纲换算/JD原文门禁"]
    D -.本地可选微调.-> H["studio.py<br/>零依赖本地可视化预览导 PDF"]
```

---

## 为什么必须用确定性代码门禁，而不是直接裸聊大模型？

| 能力维度 | 普通 AI 对话 / 市面收费改简历 | **CN-Resume-Ops v2.0（开源免费）** |
| :--- | :--- | :--- |
| **隐私安全** | 需上传简历到第三方云端服务器 | **100% 本地运行**，简历绝不离开你的电脑 |
| **防胡编与防吹牛** | 经常瞎编数据、把“熟悉”吹成“精通” | **7 项代码级反作弊门禁**：拦截假公司/假年份/假指标/隐性拔高/假 JD 引文，并智能放行同量纲合法换算（如 `180/120 → 150%`） |
| **多行业深度适配** | 只会写互联网 STAR 套话 | **5 大模块化行业规则包 (`packs/`)** 按需加载，含医疗科研/财务法务/国企银行/运营设计/政企销售专属口径与 `custom_sections` 扩展模块 |
| **真实输入兼容** | 遇到扫描件 PDF / 手机截图直接报错 | **自动识别纯图片 PDF 转 PNG + 直读简历截图**，配合全经历主档案模板 (`examples/master_profile_template.md`) 按岗裁剪 |
| **专业排版交付** | 撑成难看的 1.3 页或不可选中文字的糊图 | **1 页严格自适应 / 2 页资深学术自动分页**（4 套主题含国企表格、校/社招切换、一寸证件照、页码页脚、100% ATS 可选中） |
| **全链路求职辅助** | 照搬欧美 Cover Letter | **国内 JD 暗坑排雷（区分业务/技术面与 HR 谈薪面）+ 多渠道话术（BOSS/邮件自荐/网申开放题）+ 备战打卡看板 + 一键脱敏版** |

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
*(若你是克隆了本仓库在项目目录内，也可运行 `python scripts/doctor.py --smoke` 做 3 秒全自动验机；脚本会自动复用本机已安装的 Chrome / Edge，通常无需额外下载浏览器。)*

### 第 3 步：直接开始用
对着你的 AI Agent（Antigravity / Claude Code / Cursor / Codex）说：
> “用 `cn-resume-ops` 分析我桌面上的 `我的简历.pdf`（支持 Word/截图/扫描件）和下面这条目标岗位 JD，生成定制简历 PDF 和排雷作战看板。”

---

## 成品实拍预览

### 1. 4 套中文 ATS 模板 + 一键脱敏版（另支持 2 页学术/科研模式）
| 社招深海蓝（`tech`） | 国企银行经典表格（`formal` + 一寸照） | 校招教育置顶（`minimal`） | 一键脱敏求助版（`--anonymize`） |
| :---: | :---: | :---: | :---: |
| ![tech](examples/preview_tech.png) | ![formal](examples/preview_formal.png) | ![campus](examples/preview_campus.png) | ![anon](examples/preview_anonymized.png) |

### 2. 离线交互式「求职作战看板」（SVG 五维雷达图 + 暗坑排雷 + 备战打卡 + 打印背题）
![report](examples/preview_report.png)

---

## 常用命令行与可选自部署 Web 版

- **启动本地可视化微调器**：`python scripts/studio.py tailored_resume.json`
- **一键切换 4 套皮肤**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --theme formal`（可选 `tech` / `classic` / `minimal` / `formal`）
- **开启 2 页资深/学术模式**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --pages 2`
- **附带一寸证件照**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --photo "证件照.jpg"`
- **一键脱敏分享版**：`python scripts/render_pdf.py tailored_resume.json --out anon.pdf --anonymize`
- **全量回归与反作弊自测**：
  ```bash
  python benchmark/run_benchmark.py
  python benchmark/test_negative_gates.py
  ```
- **想一键部署公开在线体验版（Cloudflare Workers + KV 限额 + 阿里云百炼，也兼容 Vercel）？** 详见 [web/DEPLOY.md](web/DEPLOY.md)。

---

## License
本项目采用 [MIT License](LICENSE) 开源，欢迎 Star、提 Issue 或贡献新行业规则包与模板！
