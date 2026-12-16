# CN-Resume-Ops v2.0：中文全行业靶向简历与 JD 排雷 AI Skill

[![CI Regression & Gates](https://github.com/Lucas999-Pyl/cn-resume-ops/actions/workflows/ci.yml/badge.svg)](https://github.com/Lucas999-Pyl/cn-resume-ops/actions/workflows/ci.yml)
![100% 本地隐私](https://img.shields.io/badge/隐私安全-100%25本地不上传-059669)
![MIT 开源](https://img.shields.io/badge/开源协议-MIT-1D4ED8)
![跨行业压测](https://img.shields.io/badge/跨行业回归-7%2F7通过·7%2F7反作弊拦截-0F766E)
![多Agent通用](https://img.shields.io/badge/兼容-Antigravity%20|%20Claude%20Code%20|%20Cursor%20|%20Codex-334155)

> **🚀 [零安装网页工作台（贴旧简历 + JD ⟶ 复制行业 Prompt ⟶ 浏览器本地跑防幻觉门禁 + 作战看板 + 定制 PDF）](https://lucas999-pyl.github.io/cn-resume-ops/studio.html)**
> **👀 [5 大行业全链路实测在线 Demo（原简历 + JD ⟶ 作战看板 + 定制 PDF + 脱敏版）](https://lucas999-pyl.github.io/cn-resume-ops/)**

**CN-Resume-Ops 不是“在线填表做简历模板工具”**，而是一套面向中国全行业求职环境的 **AI 靶向求职决策、JD 排雷与防幻觉改写引擎**：
拿着你的旧简历（支持 PDF/Word/Markdown/截图/扫描件）或全经历主档案 + 目标岗位 JD → **算五维匹配分决定该不该投 → 扒出国内 JD 暗坑并区分提问轮次 → 用 7 项代码门禁盯死 AI 绝不编造数字和拔高词 → 生成对应该岗位的 ATS PDF、多渠道沟通话术与 5 道短板拷打题**。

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
    J -.不想装环境？纯浏览器闭环.-> H["零安装网页工作台 (studio.html)<br/>生成Prompt → JS门禁抓造假 → 看板+PDF"]
```

---

## 两种用法：AI Agent 全自动 & 零安装纯浏览器工作台

### 方式一：完全不想装任何环境（搭配 DeepSeek / Kimi / ChatGPT 网页版，2 分钟上手）
直接打开 **[CN-Resume-Ops 零安装网页工作台](https://lucas999-pyl.github.io/cn-resume-ops/studio.html)**（100% 本地浏览器运行，绝不上传简历）：
1. **贴旧简历 + 贴目标 JD + 选行业规则包** → 一键复制内置零编造铁律的靶向分析 Prompt，发给任意常用大模型；
2. **把 AI 回复粘回第 2 步** → 浏览器本地直接运行 **7 项代码级防幻觉门禁**（抓出 AI 编造的公司名、年份、指标、隐性拔高词及假 JD 暗坑，内置“演示抓包 AI 造假”按钮）；
3. **一键进入第 3 步** → 查看交互式《求职作战看板》（SVG 五维雷达图、暗坑排雷、Diff 对比、话术复制、面试拷打题）并导出定制 ATS PDF（支持 4 套皮肤、1–2 页、一键脱敏与可选微调）。

### 方式二：接入本地 AI Agent 全自动靶向定制 + JD 排雷（1 分钟安装）

#### 第 1 步：一键安装 Skill（已通过官方 `skills` CLI 实测验证）
```bash
npx skills add Lucas999-Pyl/cn-resume-ops -g -y
```
*(或手动克隆/下载 ZIP 后复制到对应工具的 skills 目录：`~/.gemini/config/skills/`、`~/.claude/skills/`、`.cursor/skills/`、`~/.codex/skills/`)*

#### 第 2 步：安装 Python 依赖并 3 秒验机（清华源，国内秒下）
> 前置要求：Python 3.9+（Windows 安装时请勾选 `Add Python to PATH`）。

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
python scripts/doctor.py --smoke
```
*(脚本会自动检测本机已安装的 Chrome / Edge 浏览器，通常无需额外下载；若提示缺浏览器再运行 `playwright install chromium`。)*

#### 第 3 步：直接开始用
对着 AI 说：
> “用 `cn-resume-ops` 分析我桌面上的 `我的简历.pdf`（支持 Word/截图/扫描件）和下面这条目标岗位 JD，生成定制简历 PDF 和排雷作战看板。”

---

## v2.0 核心差异化能力（为什么不靠大语言模型裸跑）

| 能力维度 | 普通 AI 对话 / 市面收费改简历 | **CN-Resume-Ops v2.0（开源免费）** |
| :--- | :--- | :--- |
| **隐私安全** | 需上传简历到第三方云端服务器 | **100% 本地运行**（连在线 Studio 也是纯前端零上传） |
| **防胡编与防吹牛** | 经常编造数据、把“熟悉”吹成“精通” | **7 项代码级反作弊门禁**：拦截假公司/假年份/假指标/隐性拔高/假 JD 引文，并智能识别同量纲合法换算（如 `180/120 → 150%`） |
| **多行业深度适配** | 只会写互联网 STAR 套话 | **5 大模块化行业规则包 (`packs/`)** 按需加载，含医疗科研/财务法务/国企银行/运营设计/政企销售专属口径与 `custom_sections` 扩展模块 |
| **真实输入兼容** | 遇到扫描件 PDF / 手机截图直接报错 | **自动识别纯图片 PDF 转 PNG + 直读简历截图**，配合全经历主档案模板 (`examples/master_profile_template.md`) 按岗裁剪 |
| **专业排版交付** | 撑成难看的 1.3 页或不可选中文字的糊图 | **1 页严格自适应 / 2 页资深学术自动分页**（4 套主题含国企表格、校/社招切换、一寸证件照、页码页脚、100% ATS 可选中） |
| **全链路求职辅助** | 照搬欧美 Cover Letter | **国内 JD 暗坑排雷（区分技术面/HR谈薪面）+ 多渠道话术（BOSS/邮件自荐/网申开放题）+ 备战打卡看板 + 一键脱敏版** |

---

## 成品实拍预览

### 1. 4 套中文 ATS 模板 + 一键脱敏版（另支持 2 页学术/科研模式）
| 社招深海蓝（`tech`） | 国企银行经典表格（`formal` + 一寸照） | 校招教育置顶（`minimal`） | 一键脱敏求助版（`--anonymize`） |
| :---: | :---: | :---: | :---: |
| ![tech](examples/preview_tech.png) | ![formal](examples/preview_formal.png) | ![campus](examples/preview_campus.png) | ![anon](examples/preview_anonymized.png) |

### 2. 离线交互式「求职作战看板」（SVG 五维雷达图 + 暗坑排雷 + 备战打卡 + 打印背题）
![report](examples/preview_report.png)

---

## 常用命令行快捷操作

- **启动本地离线 Studio**：`python scripts/studio.py tailored_resume.json`
- **一键切换 4 套皮肤**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --theme formal`（可选 `tech` / `classic` / `minimal` / `formal`）
- **开启 2 页资深/学术模式**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --pages 2`
- **附带一寸证件照**：`python scripts/render_pdf.py tailored_resume.json --out out.pdf --photo "证件照.jpg"`
- **一键脱敏分享版**：`python scripts/render_pdf.py tailored_resume.json --out anon.pdf --anonymize`
- **全量回归与反作弊自测**：
  ```bash
  python benchmark/run_benchmark.py
  python benchmark/test_negative_gates.py
  ```

---

## License
本项目采用 [MIT License](LICENSE) 开源，欢迎 Star、提 Issue 或贡献新行业规则包与模板！
