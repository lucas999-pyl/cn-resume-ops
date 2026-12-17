# CN-Resume-Ops v3.0 免费在线体验版部署指南（Cloudflare Workers + KV + 阿里云百炼）

本目录 `web/` 是面向**不装 Skill 的普通求职者**的零门槛在线网页版（支持 **22 个国内细分行业包 + 8 套差异化版式 × 6 配色 + 中英双语 + PDF / Word / 网申纯文本导出**）：
- **零短信注册、零第三方数据库（自带免费 Cloudflare KV）、零服务器费用**；
- 用户拖入 PDF/DOCX 简历 + 粘贴 JD → 一键调用你的阿里云百炼 API（默认最新高性价比 **`qwen3.8-flash`**，非思考 JSON 模式，500 次/天约 **¥3.5**、5,000 次/月硬封顶约 **¥35**，不会踩老版 `qwen-plus`/`qwen-flash` 2027 年初下线坑）→ 服务端自动跑 7 项零编造门禁与 1 次自动自修 → 直出《求职作战看板》与定制 ATS PDF；
- **三道精准限额防刷**：默认 **单 IP 每天 5 次** + **全站每天 500 次** + **全站每月 5,000 次总熔断**（北京时间重置），单月单 Key 方案保证每次成功调用仅消耗 1 次 KV 写入，完全处于 Cloudflare 免费档（10 万次读/天 + 1,000 次写/天）内。

> **安全红线**：百炼 API Key 只填在 Cloudflare 后台 Secret 中，**绝对不要**写进任何代码文件或提交到 GitHub！

---

## 3 分钟保姆级上线步骤（直接在你已登录的 Cloudflare 网页后台点几下即可）

### 第 1 步：创建 1 个免费 KV 空间（用于记录每日限额）
1. 在 Cloudflare 左侧菜单点击 **Storage & databases → Workers KV**；
2. 点击 **Create a namespace**，名称填 `cn-resume-ops-quota`，点 **Add** 完成创建。

### 第 2 步：连接 GitHub 仓库一键部署 Worker（前后端二合一）
1. 在 Cloudflare 左侧菜单点击 **Compute → Workers & Pages → Create application**（或首页卡片 **Ship something new → Create app**）；
2. 选择 **Import a repository**，授权并选中 **`Lucas999-Pyl/cn-resume-ops`**；
3. 填写项目配置：
   - **Project name**：`cn-resume-ops-web`
   - **Build command**：留空（不需要构建）
   - **Deploy command**：`npx wrangler deploy`
   - **Path / Root directory**（点击 Advanced / Path 展开）：填 **`web`**
4. 点击 **Save and Deploy**，约 30 秒完成首次部署，拿到在线地址（如 `https://cn-resume-ops-web.<你的子域>.workers.dev`）。

### 第 3 步：绑定 KV 并填入你的阿里云百炼 API Key（Secret）
进入刚建好的 Worker 详情页 → 点击顶部 **Settings**：
1. **绑定 KV（持久化每日限额）**：
   - 找到 **Bindings → Add binding → KV namespace**；
   - **Variable name** 填：`QUOTA_KV`（必须完全一致）；
   - **KV namespace** 选择第 1 步创建的 `cn-resume-ops-quota` → 点 **Save**。
2. **添加加密 Secret（阿里云百炼 Key）**：
   - 找到 **Variables and Secrets → Add**；
   - Type 选 **Secret**，Variable name 填 **`BAILIAN_API_KEY`**，Value 粘贴你的百炼 `sk-...` Key → 点 **Save**。
   - *(可选调整)*：如需更改模型或限额，在同页面添加 Plaintext 变量（或修改 `wrangler.toml`）覆盖默认值：
     - `BAILIAN_MODEL`（默认 `qwen3.8-flash`，非思考 JSON 模式）
     - `PER_IP_DAILY_LIMIT`（默认 `5`）
     - `GLOBAL_DAILY_LIMIT`（默认 `500`）
     - `MONTHLY_GLOBAL_LIMIT`（默认 `5000`，月度硬熔断控费）
3. **月度硬成本封顶说明**：百炼免费/按量账户暂不支持直接设月度消费封顶时，靠上述 `MONTHLY_GLOBAL_LIMIT` 即可在 Worker 侧实现硬性月度成本封顶（5,000 次约 ¥35/月）！

---

## 进阶提示（国内访问速度优化）
- Cloudflare 默认的 `*.workers.dev` 域名在国内部分宽带可能较慢；如果你有任意便宜域名（几十元/年），在 Cloudflare **Settings → Domains & Routes → Add Custom Domain** 绑定一个子域名（如 `resume.你的域名.com`），国内访客打开会丝滑很多。
- 如需在本地命令行部署，也可以在 `web/` 目录运行：
  ```bash
  npx wrangler login
  npx wrangler kv namespace create QUOTA_KV   # 把返回的 id 填入 wrangler.toml
  npx wrangler secret put BAILIAN_API_KEY
  npx wrangler deploy
  ```
