# 🎙️ AstrBot × VoxCPM2 Kotori 语音克隆方案

AstrBot 插件：中文文字回复 + Kotori 日语语音回复。

## 架构

```
用户消息 → AstrBot (Kotori人格, 中文输出)
              ├→ 中文文字回复（用户看到）
              └→ KotoriVoice 插件
                   ├→ 清洗（去括号、去动作描述）
                   ├→ 翻译（中文→日语, MyMemory API）
                   └→ VoxCPM2 TTS (Kotori音色, RTX 5090)
                        └→ 日语语音 → QQ用户
```

## 文件结构

```
├── astrbot_plugin_kotori_voice/   # AstrBot 插件
│   ├── main.py                    # 插件主逻辑
│   ├── metadata.yaml              # 插件元信息
│   └── requirements.txt           # 依赖
├── docs/
│   ├── astrbot-voice-explained.md # 语音原理科普
│   └── tts-deployment-record.md   # TTS部署记录
└── outputs/                       # 测试音频样本
```

## 快速开始

### 1. TTS 服务（需单独部署）

GPU 服务器上部署 VoxCPM2 TTS API：
- 模型：VoxCPM2 2B (OpenBMB)
- GPU：RTX 5090 32GB
- 接口：`POST /v1/audio/speech`
- 音色：`kotori_jp`（Kotori日语音色克隆）

### 2. 安装插件

```bash
# 复制到 AstrBot 插件目录
cp -r astrbot_plugin_kotori_voice /path/to/AstrBot/data/plugins/

# Docker 部署则重启容器
docker restart astrbot
```

### 3. TTS API 配置

插件默认使用 `https://uu644366-7808804f0022.westd.seetacloud.com:8443`，
如需修改，编辑 `main.py` 顶部的 `TTS_API` 变量。

### 4. 工作原理

1. LLM 以 Kotori 人格回复中文文字
2. 插件拦截 → 清洗文本（去掉心理描写、动作指示）
3. 翻译成日语（MyMemory 免费 API）
4. 调用 VoxCPM2 TTS 生成 Kotori 语音
5. 通过消息平台发送语音

## 技术栈

- **TTS**: VoxCPM2 (2B参数, 48kHz, 零样本音色克隆)
- **翻译**: MyMemory API (免费)
- **框架**: AstrBot Star Plugin (on_llm_response hook)
- **推理**: PyTorch SDPA (RTX 5090, RTF ~0.3-0.6)
- **API**: FastAPI + uvicorn
