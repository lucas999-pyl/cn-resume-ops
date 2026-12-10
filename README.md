# CN-Resume-Ops：中文求职靶向简历与 JD 排雷 Skill

![100% 本地隐私](https://img.shields.io/badge/隐私安全-100%25本地不上传-059669)
![零订阅费](https://img.shields.io/badge/费用-完全开源免费·MIT-1D4ED8)
![跨行业压测](https://img.shields.io/badge/跨行业验收-6%2F6通过·6%2F6反作弊拦截-0F766E)
![多Agent通用](https://img.shields.io/badge/兼容-Antigravity%20|%20Claude%20Code%20|%20Cursor%20|%20Codex-334155)

> 灵感来自 GitHub 爆火开源项目 `career-ops`，专为**中国国内求职环境（BOSS直聘 / 校招 / 社招 / 国企 / 大小厂）**深度本土化重构，历经 2 轮 6 位专家对抗式审核与 6 大行业（运营 / 销售 / 金融校招 / 设计 / 财务 / 研发）12 项正反向压测打磨。
>
> 开源地址：[github.com/Lucas999-Pyl/cn-resume-ops](https://github.com/Lucas999-Pyl/cn-resume-ops)

## 为什么比市面上 99 元收费改简历工具更硬核？

| 对比维度 | 市面 99 元收费改简历 / 普通 AI 对话 | **CN-Resume-Ops（开源免费）** |
| :--- | :--- | :--- |
| **隐私安全** | 需上传简历到第三方云端服务器 | **100% 本地运行**，简历绝不离开你的电脑 |
| **防胡编吹牛** | 经常瞎编数据、把“熟悉”吹成“精通” | **代码级零编造 + 防隐性拔高门禁**，拦截虚构公司/年份/指标与夸大词 |
| **排版交付** | 只给纯文字或撑成 2 页的丑模板 | **严格 1 页 A4 中文商务 PDF**（社招/校招自动切换、可选一寸证件照、3 套主题） |
| **国内招考适配** | 照搬欧美 Cover Letter | **国内 JD 暗坑排雷（分面试轮次）+ BOSS直聘全链路话术 + 备战打卡看板** |
| **隐私分享求助** | 需自己手动打码截图 | `--anonymize` **一键全量脱敏**（姓名/手机/公司/学校/照片全隐去），直接发小红书/牛客 |

---

## 成品实拍预览

### 1. 严格单页 A4 中文 ATS 简历（社招 / 校招 / 脱敏一键切换）
| 社招版（`tech` 主题） | 校招/应届生版（教育置顶·`minimal`） | 一键脱敏版（发小红书/牛客求助） |
| :---: | :---: | :---: |
| ![tech](examples/preview_tech.png) | ![campus](examples/preview_campus.png) | ![anon](examples/preview_anonymized.png) |

### 2. 离线交互式「求职作战看板」（SVG 五维雷达图 + 暗坑排雷 + 备战打卡 + 打印背题）
![report](examples/preview_report.png)

---

## 1 分钟保姆级安装（小白友好）

### 第 1 步：安装 Python 依赖（使用国内清华源，秒下不卡）
> 前置要求：Python 3.9+（Windows 安装 Python 时请勾选 `Add Python to PATH`）。

```bash
pip install pymupdf python-docx playwright -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 第 2 步：一键环境体检 + 冒烟测试（3 秒确认环境可用）
```bash
python scripts/doctor.py --smoke
```
*(自动检测本机 Chrome / Edge 浏览器并试跑一次单页 PDF 生成；若未装浏览器再执行 `playwright install chromium`。)*

### 第 3 步：挂载到你的 AI 工具（二选一）
- **一键 CLI 安装（支持主流 Agent Skills 标准）**：
  ```bash
  npx skills add Lucas999-Pyl/cn-resume-ops -g -y
  ```
- **或手动下载 ZIP / `git clone` 后复制到对应目录**：
  - **Antigravity**：`~/.gemini/config/skills/cn-resume-ops/`（或项目内 `.agents/skills/cn-resume-ops/`）
  - **Claude Code**：`~/.claude/skills/cn-resume-ops/`
  - **Cursor**：项目根目录 `.cursor/skills/cn-resume-ops/`
  - **Codex**：`~/.codex/skills/cn-resume-ops/`

### 第 4 步：直接开始用
对着 AI 说：
> “用 `cn-resume-ops` 分析我桌面上的 `我的简历.docx` 和下面这条 BOSS直聘 JD，生成定制一页简历和排雷作战看板。”

---

## 常用快捷命令
- **一键切换主题**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --theme classic`（可选 `classic` / `tech` / `minimal`）
- **附带一寸证件照**（国企/传统行业/校招）：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --photo "你的证件照.jpg"`
- **一键脱敏分享版**（自动打码并隐藏证件照）：`python scripts/render_pdf.py tailored_resume.json --out anon.pdf --anonymize`
