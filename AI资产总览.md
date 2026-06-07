# 🗂 AI 资产总览

> 最后更新：2026-05-30  
> 服务器：8.210.50.220（阿里云轻量）

---

## 一、AI 模型供应商（API Key 持有）

| 供应商 | Base URL | 模型 | 用途 |
|--------|----------|------|------|
| **DeepSeek** | `api.deepseek.com` | deepseek-v4-pro, deepseek-chat, deepseek-v4-flash | 主力：OpenClaw 对话、InkOS 写书/审计 |
| **硅基流动 SiliconFlow** | `api.siliconflow.cn/v1` | Kimi-K2.6（识图） | AstrBot 识图、OpenClaw 备用 |
| **阿里云 ModelStudio** | `coding.dashscope.aliyuncs.com/v1` | qwen3.5-plus, glm-5, kimi-k2.5 等 | OpenClaw 备用（无 key，需 auth profile） |
| **阿里云 DashScope Intl** | `dashscope-intl.aliyuncs.com` | qwen3.5-plus | ~~已移除 key~~（停了，别用） |
| **Moonshot Kimi** | `kimi.moonshot.cn` | kimi 联网搜索 | AstrBot 联网搜索插件（独立 key `sk-L7yr...`） |
| **Tavily** | `tavily.com` | web search API | InkOS 市场雷达联网搜索 |
| **天勤 TqSdk** | `tqsdk.com` | 期货行情数据 | OptionSniper |

---

## 二、项目

### 🦞 OpenClaw（AI Agent 平台）
- **路径**：`/home/admin/.openclaw/` · 主会话模型 `deepseek-v4-pro`
- **WebChat**：当前通道
- **通道已接入**：企微 WebSocket ✅ / QQ 机器人 ✅ / 微信 ✅

### 📖 InkOS（AI 小说生产线）v1.4.1
- **项目**：`/home/admin/inkos-demo/demo-novel/`
- **书**：《灵境行者》— 玄幻/番茄平台/100 章/第 1 章已完成
- **域名**：`https://inkos.tsukigakure.com/`（独立子域名）, `https://tsukigakure.com/inkos/`（主域路径）
- **模型路由**：writer/auditor/reviser → DeepSeek, 其余 → 默认 DeepSeek
- **后台**：守护进程（每 15 分钟写稿）+ 雷达（每 6 小时市场扫描）
- **状态**：第 1 章 done，daemon 运行中

### 🤖 AstrBot（多平台聊天机器人）v4.25.1
- **路径**：`/home/admin/astrbot/` · Docker 部署
- **域名**：`tsukigakure.com` → 反代 localhost:6185
- **QQ 机器人**：棱镜prism-测试中（AppID 102683627）
- **LLM**：DeepSeek v4-flash/pro + 硅基流动 Kimi-K2.6（识图）
- **9 个插件**：Kimi 搜索、AgentMemory、天气、提醒、环境感知、主动聊天、分段回复、LivingMemory、人格绑定

### 📊 OptionSniper（期货期权异动监控）
- **路径**：`/home/admin/.openclaw/workspace/optionsniper/` · 约 3,000 行 Python
- **数据源**：天勤 TqSdk（快期仿真 18872856668）
- **自选**：UR609 + lh2609
- **能力**：3 规则异动检测 → 5 因子评分 → 4 种期权策略 → 企微推送
- **状态**：暂停（PID 不在了，需要时重启）

### 🎮 AVG 游戏项目
- **路径**：`/home/admin/.openclaw/workspace/games/avg-project-100k/`
- **内容**：视觉小说/AVG 游戏项目（打包存档）

---

## 三、基础设施

| 组件 | 说明 | 端口 |
|------|------|------|
| **Caddy** | HTTPS 反代 + 自动证书 | 80/443 |
| **SearXNG** | 隐私搜索引擎（250 引擎） | 8080 |
| **Docker** | astrbot + searxng 两个容器 | - |

**域名都解析到 8.210.50.220：**
- `tsukigakure.com` → AstrBot 主站（6185）
- `inkos.tsukigakure.com` → InkOS Studio（4567）
- `proactive.tsukigakure.com` → 主动聊天（10.255.0.2:4100）
- `memory.tsukigakure.com` → 记忆服务（10.255.0.2:8888）

---

## 四、API Key 速查

| 用途 | Key 前缀 | 备注 |
|------|---------|------|
| DeepSeek | `sk-ab664f...` | 主力，多处复用 |
| SiliconFlow | `sk-suznjh...` | 识图备用 |
| Kimi 搜索 | `sk-L7yrh9...` | AstrBot 联网搜索专用 |
| Tavily | `tvly-dev-2wR4gy...` | InkOS 雷达联网搜索 |
| DashScope Intl | `sk-760693...` | ⚠️ 已停用，勿用 |

---

## 五、费用预估

| 服务 | 模式 | 月费（估） |
|------|------|-----------|
| DeepSeek API | 按量付费 | 主力消耗，看使用量 |
| SiliconFlow | 按量付费 | 偶用识图，极低 |
| Tavily | 免费层 1000 次/月 | **$0** |
| 天勤 TqSdk | 仿真免费 | **$0** |
| 阿里云 ECS | 包月 | 固定 |

---

## 六、注意事项

1. **DeepSeek 一个 key 到处用**：OpenClaw + InkOS（全局+项目+.env）+ AstrBot 都指同一个 key。如果改 key 需要同步更新所有地方
2. **DashScope Intl 已断**：之前 InkOS 全局配了阿里云，已切 DeepSeek，key 也从 OpenClaw config 移除了
3. **OptionSniper 暂停中**：需要时 `cd optionsniper && python main.py` 即可恢复
4. **InkOS 守护进程**：如果服务器重启需要手动 `cd ~/inkos-demo/demo-novel && nohup inkos up &` 和 `nohup inkos studio --port 4567 &`
