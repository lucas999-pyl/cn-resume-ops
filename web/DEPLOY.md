# CN-Resume-Ops 公益在线体验版部署指南（Vercel + Upstash Redis + 阿里云百炼）

本目录 `web/` 是面向**不装 Skill 的普通求职者**的零门槛在线网页版：用户直接上传 PDF/DOCX 简历 + 粘贴 JD → 一键调用你的阿里云百炼 API（默认性价比最高的 `qwen-plus`）→ 服务端自动跑 7 项零编造门禁与自修 → 返回《求职作战看板》与定制 ATS PDF。

> **安全红线**：百炼 API Key 只填在 Vercel 后台环境变量中，**绝对不要**写进任何代码文件或提交到 GitHub！

---

## 为什么选 `qwen-plus`？（百炼主力模型性价比实测对比）

按单次简历分析（输入 ~2,000 Token + 输出 ~2,000 Token）测算：

| 百炼模型 ID | 输入 / 输出（元/百万Token） | 单次成本 | 跑满 500 次/天总费用 | 适用评价 |
| :--- | :--- | :--- | :--- | :--- |
| **`qwen-plus`（默认推荐）** | **0.80 / 2.00** | **~0.56 分** | **约 ¥2.8 / 天** | **性价比断层第一**：中文 JD 排雷准、JSON 模式极稳、响应快（6-10秒不超时） |
| `qwen-turbo` / `qwen-flash` | 0.30 / 0.60 | ~0.18 分 | 约 ¥0.9 / 天 | 极速最省钱，复杂暗坑推理略逊于 `qwen-plus` |
| `deepseek-v3` | 4.00 / 16.00 | ~4.0 分 | 约 ¥20 / 天 | 贵 6–8 倍，适合高付费场景 |
| `deepseek-r1` | 4.00 / 16.00 | ~6–8 分 | 约 ¥30+ / 天 | 思考链路长，易触发 Vercel 函数超时 |

*(随时可在 Vercel 环境变量里修改 `BAILIAN_MODEL` 秒切模型，无需改代码。)*

---

## 3 分钟保姆级上线步骤

### 第 1 步：在 Upstash 创建免费 Redis（用于精准限额：单 IP 5次/天 + 全站 500次/天）
1. 打开 https://console.upstash.com/ 用 GitHub 登录，点击 **Create Database**（免费档即可，区域选 **Singapore** 或 **Tokyo** 延迟最低）。
2. 创建完成后，进入数据库详情页的 **REST API** 区域，复制以下两个值备用：
   - `UPSTASH_REDIS_REST_URL`
   - `UPSTASH_REDIS_REST_TOKEN`

### 第 2 步：在阿里云百炼控制台设好安全消费封顶
1. 登录阿里云百炼控制台，复制你的 API Key（`sk-...`）。
2. **强烈建议**：在百炼控制台「费用/配额管理」中给该 Key 或账号设置月度消费预警/封顶（例如 **¥30/月**），作为第二道硬件级安全阀。

### 第 3 步：一键导入 Vercel 部署
1. 打开 https://vercel.com/new ，用 GitHub 登录后选择仓库 **`Lucas999-Pyl/cn-resume-ops`**。
2. **关键一步**：将 **Root Directory** 点 Edit 改为 **`web`**，Framework Preset 选 **Other**。
3. 展开 **Environment Variables**，填入以下环境变量：

| 变量名 | 示例值 | 说明 |
| :--- | :--- | :--- |
| `BAILIAN_API_KEY` | `sk-xxxxxxxx` | **必填**：你的阿里云百炼 API Key（仅存服务端） |
| `BAILIAN_MODEL` | `qwen-plus` | 可选：默认 `qwen-plus`（可改 `qwen-turbo` / `deepseek-v3`） |
| `PER_IP_DAILY_LIMIT` | `5` | 可选：单 IP 每日免费次数（默认 `5`） |
| `GLOBAL_DAILY_LIMIT` | `500` | 可选：全站每日总熔断次数（默认 `500`） |
| `UPSTASH_REDIS_REST_URL` | `https://xxx.upstash.io` | **强烈推荐**：Upstash REST 地址（持久化限额） |
| `UPSTASH_REDIS_REST_TOKEN` | `AXxx...` | **强烈推荐**：Upstash REST Token |
| `QUOTA_SALT` | `任意随机字符串` | 可选：IP 哈希加盐 |

4. 点击 **Deploy**，约 30 秒即可拿到上线网址（例如 `https://cn-resume-ops.vercel.app`，绑定你自己的域名国内访问更稳）！
5. **自定义视频引流文案**：在 `web/public/index.html` 顶部修改 `CREATOR_CONFIG` 中的标题/引导语即可。
