# 🤖 AstrBot 对话语音原理（外行也能看懂版）

> 写给对技术感兴趣、但不想啃代码和论文的朋友。
> 2026-06-07

---

## 一、对话语音是怎么跑起来的？

先讲一个大白话版的总览。一个完整的「文字→语音→QQ里播放出来」流程分 4 步：

```
用户打字 "你好"
   ↓
LLM 大模型生成回复文字 "你好呀，今天天气不错！"
   ↓
TTS 引擎把文字变成音频文件（.mp3 / .wav）
   ↓
QQ 平台把音频发给用户，用户点开播放
```

每一层都有很多选择。下面逐一拆开来讲。

---

## 二、QQ 官方机器人支持语音吗？怎么发的？

### 结论：支持，但有条件。

QQ 开放平台（[bot.q.qq.com](https://bot.q.qq.com)）的 v2 版本 API 提供了**富媒体消息（Rich Media）**机制，机器人可以发图片、视频、音频（语音）和文件。

### 发语音的 API 流程

QQ 官方 API 发语音分两步（推荐方式）：

**第 1 步：上传音频文件**
```
POST /v2/users/{openid}/files    （私聊）
POST /v2/groups/{group_openid}/files  （群聊）

参数：
  file_type = 3     ← 3 代表语音
  url = "https://你的服务器/audio.mp3"   ← 音频文件的公网 URL
  srv_send_msg = false   ← false：只上传不发，拿到 file_info 供后续用
```
QQ 返回：
```json
{
  "file_uuid": "xxx",
  "file_info": "xxx",   ← 这个很关键，发给用户的消息里要用
  "ttl": 86400          ← 有效期（秒），过期要重新上传
}
```

**第 2 步：发消息给用户/群**
```
POST /v2/users/{openid}/messages    （私聊）
POST /v2/groups/{group_openid}/messages  （群聊）

消息体：
{
  "msg_type": 7,        ← 7 代表富媒体消息
  "media": { "file_info": "xxx" }   ← 就是上一步拿到的 file_info
}
```

### 支持的音频格式

QQ 官方 API 明确支持的语音格式：

| 格式 | 说明 |
|------|------|
| **MP3** | 最推荐，兼容性最好 |
| WAV | 无损，文件大 |
| SILK | QQ 原生语音格式 |
| FLAC | 无损压缩 |

### 限制条件（重要！）

| 限制项 | 数值 |
|--------|------|
| 音频文件大小 | 建议 ≤ 20MB |
| 音频时长 | 建议 ≤ 5 分钟 |
| 主动消息频次（群聊） | 每月 4 条/群 |
| 被动消息频次（群聊） | 5 分钟内可回复 5 次 |
| 主动消息频次（私聊） | 每月 4 条/用户 |
| 被动消息频次（私聊） | 60 分钟内可回复 5 次 |

> ⚠️ **关键提示**：群聊里的被动回复只有 **5 分钟窗口**，超时就发不了了！这就是为什么语音生成必须快——VoxCPM 的 ~0.3 RTF（实时率的 0.3 倍）意味着合成 10 秒语音只要 3 秒，这很重要。

### 接收语音消息

QQ 机器人可以**接收**用户发来的语音消息。API 会推送语音文件 URL 给机器人后台，机器人下载后用 STT（语音识别）转成文字，再交给大模型去理解。

---

## 三、AstrBot 支持语音吗？怎么做的？

### 结论：原生支持，相当全面。

AstrBot（[github.com/AstrBotDevs/AstrBot](https://github.com/AstrBotDevs/AstrBot)）是一个多平台聊天机器人框架，它**内置了完整的语音链路**。

### AstrBot 的语音架构

```
         接收语音                          发送语音
    ┌──────────────┐                 ┌──────────────┐
    │  QQ/微信/飞书  │                 │  LLM 回复文本  │
    │  用户发语音    │                 │              │
    └──────┬───────┘                 └──────┬───────┘
           │                               │
           ▼                               ▼
    ┌──────────────┐                 ┌──────────────┐
    │  平台适配层    │                 │  TTS 引擎选择  │
    │  下载语音文件  │                 │  (见下方列表)  │
    └──────┬───────┘                 └──────┬───────┘
           │                               │
           ▼                               ▼
    ┌──────────────┐                 ┌──────────────┐
    │  STT 引擎     │                 │  生成 .mp3    │
    │  转成文字     │                 │  / .wav 文件  │
    └──────┬───────┘                 └──────┬───────┘
           │                               │
           ▼                               ▼
    ┌──────────────┐                 ┌──────────────┐
    │  LLM 模型     │                 │  平台适配层    │
    │  理解+回复    │                 │  上传+发送    │
    └──────────────┘                 └──────────────┘
```

### AstrBot 内置支持的 TTS 服务（文字→语音）

| TTS 服务 | 类型 | 免费？ | 特点 |
|----------|------|--------|------|
| **Edge TTS** | 在线 API | ✅ 免费 | 微软的，中文不错，延迟低 |
| **OpenAI TTS** | 在线 API | ❌ 付费 | 质量高，多语言 |
| **Gemini TTS** | 在线 API | 部分免费 | Google 的，效果好 |
| **FishAudio** | 在线 API | 部分免费 | 国内团队，中文好 |
| **GPT-Sovits** | 本地部署 | ✅ 开源 | 可以克隆任何声音，需要 GPU |
| **GPT-Sovits-Inference** | 本地部署 | ✅ 开源 | 仅推理模式，更轻量 |
| **Azure TTS** | 在线 API | ❌ 付费 | 微软云服务，企业级 |
| **Minimax TTS** | 在线 API | ❌ 付费 | 国内厂商，声音自然 |
| **火山引擎 TTS** | 在线 API | ❌ 付费 | 字节跳动 |
| **阿里云百炼 TTS** | 在线 API | ❌ 付费 | 阿里 |
| **Xiaomi MiMo TTS** | 在线 API | — | 小米 |

### AstrBot 内置支持的 STT 服务（语音→文字）

| STT 服务 | 说明 |
|----------|------|
| **OpenAI Whisper** | 开源，本地部署或 API |
| **SenseVoice** | 阿里达摩院，中文好 |
| **Xiaomi MiMo Omni** | 小米多模态 |

### 官方 QQ 平台适配器的语音支持

根据 AstrBot 文档，**QQ 官方机器人（WebSocket 方式）** 对语音消息的支持：

| 方向 | 是否支持 |
|------|----------|
| 接收用户语音 | ✅ 是 |
| 发送语音给用户 | ✅ 是 |
| 接收图片/视频/文件 | ✅ 是 |
| 发送图片/视频/文件 | ✅ 是 |

**工作原理**：AstrBot 的 QQ 平台适配器内部封装了 QQ 官方 API 的富媒体上传+发送流程。插件只需调用 `context.reply()` 时带上音频文件路径，适配器自动完成上传→获取 file_info→发送消息。

---

## 四、VoxCPM 是怎么搞定「特定角色声音」的？

### VoxCPM 是什么？

VoxCPM 是**智谱（OpenBMB/清华）** 团队开源的语音合成（TTS）模型，最新版 VoxCPM2 有 **20 亿参数**，在 200 万小时多语种音频上训练。

- 项目地址：https://github.com/OpenBMB/VoxCPM
- 在线体验：https://huggingface.co/spaces/OpenBMB/VoxCPM-Demo
- 协议：Apache 2.0，免费商用

### 核心原理（通俗版）

传统的 TTS 系统像一个「拼接工人」：把文字切成小片段，每个片段对应一个预先录好的声音单元，然后拼起来。这样虽然快，但声音容易不自然。

VoxCPM 完全不同——它是一个**端到端的扩散自回归模型**（别被术语吓到，看下面解释）：

```
传统方式：文字 → 切成碎片 → 匹配声音库 → 拼接 → 输出
             ↑ 离散的，割裂的

VoxCPM：  文字 → 连续声学空间 → 逐步「降噪」→ 自然的连续波形
             ↑ 端到端，连续的，自然的
```

打个比方：传统方式是用乐高积木拼一个圆形——总会有棱角。VoxCPM 是直接用粘土塑形，圆滑自然。

### 三步处理流程

VoxCPM2 内部有 4 个阶段，用大白话说：

1. **LocEnc（位置编码）**：把文本分析成「什么地方该用什么语调」的规划图
2. **TSLM（文本→语义语言模型）**：理解文字意思，决定整体语气
3. **RALM（参考音频语言模型）**：如果给了参考声音，这一步负责提取音色特征（音高、音色、说话习惯）
4. **LocDiT（位置扩散 Transformer）**：最后一步，根据前面的规划「绘制」出 48kHz 高保真声音波形

### 三种声音「定制」方式

VoxCPM2 提供了三种由浅入深的声音定制方法：

#### 方式 1：音色设计 ⭐ 最酷的功能

**不需要任何参考音频**，直接用自然语言描述想要的声音：

```python
from voxcpm import VoxCPM

model = VoxCPM.from_pretrained("openbmb/VoxCPM2")

# 用括号描述声音特征
wav = model.generate(
    text="(年轻女性，声音温柔甜美，略带微笑)你好，欢迎使用VoxCPM2！"
)
```

支持的描述维度：性别、年龄、音色（温柔/清亮/低沉…）、情绪（开心/悲伤/严肃…）、语速（快/慢/正常…）

#### 方式 2：可控声音克隆

上传一小段参考音频 + 叠加风格指令：

```python
wav = model.generate(
    text="这是VoxCPM2生成的克隆语音。",
    reference_wav_path="path/to/voice.wav",  # 要克隆谁的声音
)

# 还可以加上风格控制
wav = model.generate(
    text="(稍快一点，欢快的语气)这是带风格控制的克隆语音。",
    reference_wav_path="path/to/voice.wav",
)
```

#### 方式 3：极致克隆（最高还原度）

给模型一段参考音频**及其精确文字稿**，让模型接着往下续写语音——就像让模型「听了一段录音后，用同样的声音继续说话」：

```python
wav = model.generate(
    text="这是使用VoxCPM2的极致克隆演示。",
    prompt_wav_path="path/to/voice.wav",       # 参考音频
    prompt_text="参考音频的文本转录。",          # 这段录音说了什么
    reference_wav_path="path/to/voice.wav",     # 再次传入增强相似度
)
```

### 微调：让模型变成「特定角色」专家

如果 5-10 分钟克隆还不够像，VoxCPM 支持 **LoRA 微调**：

```
用 5-10 分钟的角色音频 → LoRA 训练 → 得到该角色的专属声音模型
```

这意味着：收集一个动漫角色、虚拟主播、或者你自己的足够语音样本，就能训练出一个「专属声音模型」——以后用这个模型生成任何文字，听起来都是那个角色的声音。

### 性能数据

| 指标 | 数值 |
|------|------|
| 模型大小 | 2B 参数 |
| 显存占用 | ~8 GB（4090） |
| 合成速度（RTF） | ~0.30（标准）、~0.13（nano-vllm 加速） |
| 输出采样率 | 48kHz |
| 支持语言 | 30 种 + 9 种中国方言 |

> RTF 0.3 的意思是：合成 10 秒语音只需要 3 秒。用 nano-vllm 加速后，10 秒语音只要 1.3 秒。

### 生产部署

VoxCPM 支持 **vLLM-Omni** 部署（官方 vLLM 项目的多模态扩展），提供 **OpenAI 兼容的 TTS API**：

```bash
# 启动服务
vllm serve openbmb/VoxCPM2 --omni --port 8000

# 调用（和 OpenAI TTS API 一个格式）
curl http://localhost:8000/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"model":"openbmb/VoxCPM2","input":"你好！","voice":"default"}' \
  --output out.wav
```

---

## 五、AstrBot 语音插件方案设计

### 方案目标

做一个 AstrBot 插件，让机器人能用**指定的角色声音**回复用户的文字消息。

### 技术架构

```
┌─────────────────────────────────────────────────────┐
│                    AstrBot 核心                       │
│  ┌──────────┐    ┌──────────┐    ┌──────────────┐  │
│  │ QQ 适配器  │    │ 消息路由  │    │ 插件管理器   │  │
│  └─────┬────┘    └─────┬────┘    └──────┬───────┘  │
│        │               │               │           │
└────────┼───────────────┼───────────────┼───────────┘
         │               │               │
         ▼               ▼               ▼
┌─────────────────────────────────────────────────────┐
│               🎙️ 语音插件  (本文方案)                 │
│                                                     │
│  ┌─────────────┐   ┌──────────────┐                │
│  │  TTS 引擎选择 │   │  角色音色管理  │                │
│  │  (可切换)    │   │  (配置/切换)  │                │
│  └──────┬──────┘   └──────┬───────┘                │
│         │                 │                         │
│         └────────┬────────┘                         │
│                  ▼                                   │
│  ┌──────────────────────────────┐                   │
│  │        语音缓存层             │                   │
│  │  (相同文字不重复生成 TTS)      │                   │
│  └──────────────┬───────────────┘                   │
│                  │                                   │
└──────────────────┼───────────────────────────────────┘
                   │
    ┌──────────────┼──────────────┐
    ▼              ▼              ▼
┌────────┐  ┌──────────┐  ┌──────────┐
│VoxCPM  │  │ GPT-Sovits│  │Edge TTS  │
│(本地)  │  │ (本地)    │  │ (在线)   │
└────────┘  └──────────┘  └──────────┘
```

### 推荐的实现路径（分阶段）

#### 阶段 1：MVP（最小可行版本）—— 1-2 天

**目标**：让机器人能把 LLM 回复转成语音发出去

技术选型：
- **TTS 引擎**：Edge TTS（免费，不需要 GPU，延迟低，中文好）
- **语音格式**：MP3，16kHz 采样率，符合 QQ API 要求
- **触发方式**：命令触发，如 `/voice 开启` / `/voice 关闭`

核心代码结构：
```python
# 伪代码示意
class VoicePlugin:
    def __init__(self, context):
        self.context = context
        self.tts_engine = EdgeTTS()
        self.enabled = False
    
    async def on_message(self, event):
        if not self.enabled:
            return
        
        # 1. 获取 LLM 返回的文字
        text = event.llm_response
        
        # 2. 用 TTS 引擎生成语音
        audio_path = await self.tts_engine.synthesize(text)
        
        # 3. 通过平台适配器发送语音
        # （AstrBot 的 context 支持直接发送音频）
        await event.reply_voice(audio_path)
```

#### 阶段 2：角色音色——3-5 天

**目标**：支持特定角色的声音

技术选型：
- **TTS 引擎**：VoxCPM2（音色设计 + 声音克隆）
- **部署方式**：本地 GPU 服务器 / vLLM-Omni 服务
- **角色管理**：配置文件定义多个角色音色

```python
# 角色配置
characters = {
    "小美": {
        "engine": "voxcpm",
        "style_desc": "年轻女性，温柔甜美，略微活泼",
        "reference_audio": "voices/xiaomei.wav",  # 可选参考音频
    },
    "大叔": {
        "engine": "voxcpm",
        "style_desc": "中年男性，低沉稳重，语速稍慢",
        "reference_audio": "voices/dashu.wav",
    },
    "默认": {
        "engine": "edge_tts",
        "voice": "zh-CN-XiaoxiaoNeural",
    }
}
```

#### 阶段 3：生产优化——持续迭代

- **语音缓存**：同一段文字不重复合成，直接用缓存的音频
- **流式合成**：利用 VoxCPM 的流式 API，边生成边发送（需要 QQ API 支持分片，待确认）
- **智能切换**：短文本用 EdgeTTS（秒回），长文本用 VoxCPM（音质好）
- **多角色群聊**：不同群用不同角色声音

### 技术难点 & 解决方案

| 难点 | 解决方案 |
|------|----------|
| VoxCPM 需要 GPU（~8GB 显存），国内部署成本高 | 1) 阶段一先用免费的 EdgeTTS；2) 用云端 GPU 按量付费（如 AutoDL、恒源云）；3) 用 ModelScope 的在线 API |
| QQ 群聊被动消息只有 5 分钟窗口，TTS 合成可能超时 | 1) RTF 0.13 下合成很快；2) 先用文字回复，语音作为「追发」；3) 短文本优先策略 |
| 主动消息每月只 4 条/群，不够用 | 用被动回复模式（用户 @ 机器人的 5 分钟内回复不限额），语音作为被动回复的一部分 |
| 音频文件太大，上传慢 | 用 MP3 格式，采样率 16kHz，码率 64-128kbps，10 秒语音约 80-160KB |

### 关键建议

1. **不要一上来就搞 VoxCPM**。EdgeTTS 是免费的，中文质量够用，先跑通整个链路再说。
2. **VoxCPM 的杀手级功能是「音色设计」**——说你想要什么样的声音，它就能给你。这是其他 TTS 没有的。
3. **LoRA 微调**可以让 VoxCPM 变成一个特定角色的「专属声优」，但需要收集 5-10 分钟高质量语音素材。
4. **考虑 vLLM-Omni 部署**——如果要做成服务供多人使用，vLLM-Omni 提供的 OpenAI 兼容 API 是最规范的方式，也方便 AstrBot 对接。

---

## 附录：关键链接汇总

| 项目 | 链接 |
|------|------|
| QQ 机器人官方文档 | https://bot.q.qq.com/wiki/ |
| QQ 机器人发消息 API | https://bot.q.qq.com/wiki/develop/api-v2/server-inter/message/send-receive/send.html |
| QQ 机器人富媒体 API | https://bot.q.qq.com/wiki/develop/api-v2/server-inter/message/send-receive/rich-media.html |
| AstrBot 官网 | https://astrbot.app/ |
| AstrBot GitHub | https://github.com/AstrBotDevs/AstrBot |
| AstrBot QQ 平台文档 | https://docs.astrbot.app/platform/qqofficial/websockets.html |
| VoxCPM GitHub | https://github.com/OpenBMB/VoxCPM |
| VoxCPM 在线体验 | https://huggingface.co/spaces/OpenBMB/VoxCPM-Demo |
| VoxCPM 文档 | https://voxcpm.readthedocs.io/zh-cn/latest/ |
| VoxCPM 模型下载 | https://huggingface.co/openbmb/VoxCPM2 |
| nano-vllm-voxcpm 加速推理 | https://github.com/a710128/nanovllm-voxcpm |
| vLLM-Omni 生产部署 | https://github.com/vllm-project/vllm-omni |

---

*这份文档会持续更新。有疑问或补充随时提。*
