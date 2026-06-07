# 🎙️ AstrBot × VoxCPM2 Kotori 语音克隆方案

完整的 AstrBot 日语角色语音插件方案：从 VoxCPM2 音色克隆 → TTS API 部署 → AstrBot 插件对接。

## 架构

```
QQ 用户 → AstrBot (Kotori人格, 日语输出)
              ↓
         KotoriVoice 插件 (拦截 LLM 回复)
              ↓
         VoxCPM2 TTS API (GPU: RTX 5090)
              ↓
         Kotori 日语语音 → QQ 用户
```

## 文件结构

```
├── astrbot_plugin_kotori_voice/   # AstrBot 语音插件
│   ├── main.py                    # 插件主逻辑
│   ├── metadata.yaml              # 插件元信息
│   └── requirements.txt           # 依赖
├── docs/
│   ├── astrbot-voice-explained.md # 语音原理科普（外行友好）
│   └── tts-deployment-record.md   # TTS 服务部署记录
└── outputs/                       # 测试音频样本
```

## 快速开始

### 1. TTS 服务（已部署）

- GPU: RTX 5090 (AutoDL)
- API: `https://uu644366-7808804f0022.westd.seetacloud.com:8443`
- 音色: `kotori_jp` (五河琴里 日语)
- 接口: `POST /v1/audio/speech`

### 2. 安装插件

```bash
cp -r astrbot_plugin_kotori_voice /path/to/AstrBot/data/plugins/
```

在 AstrBot WebUI → 插件管理 → 启用 `Kotori语音回复`

### 3. 人格设定

在 Kotori 人格末尾添加日语输出指令：

```
## 🌐 言語設定（最重要）
- すべての返信は必ず日本語で。中国語禁止。
- 語尾に「にゃん」「だよ」を適度に。元気で可愛く。
- ⚫モード：ツンデレ司令官、🎀モード：甘えん坊妹
```

## 技术栈

- **TTS 引擎**: VoxCPM2 (OpenBMB, 2B参数)
- **推理框架**: voxcpm (PyTorch, SDPA)
- **API 服务**: FastAPI + uvicorn
- **GPU**: NVIDIA RTX 5090 32GB
- **音色克隆**: 零样本声音克隆 (reference audio: Kotori)
- **AstrBot 插件**: Star Plugin API, on_llm_response hook
