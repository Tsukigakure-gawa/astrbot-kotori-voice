# 🎙️ VoxCPM2 TTS 服务部署记录

> 2026-06-07 | AutoDL RTX 5090 | Kotori 语音克隆

## 一、环境概览

| 项目 | 详情 |
|------|------|
| 实例 ID | `pro-7808804f0022` |
| GPU | NVIDIA RTX 5090 (32GB) |
| 区域 | 西北B区 (west-D) |
| SSH | `ssh -p 25244 root@connect.westd.seetacloud.com` |
| 应用镜像 | VoxCPM2_TTS v1.1 |
| 模型 | VoxCPM2 (4.7GB, 已下载到 `/root/models/VoxCPM2/`) |
| TTS 方案 | 标准 voxcpm 包 (无需 flash_attn) |
| API 服务 | FastAPI @ 端口 6008 |
| AutoDL API Token | 已配置，可远程管理实例 |

## 二、已完成的工作

### ✅ VoxCPM2 推理
- 标准 voxcpm 包安装成功，纯 PyTorch 推理
- 模型加载后首次预热 ~60s，后续推理 RTF ~0.3-0.6
- 合成 6 秒语音约 1-4 秒（普通/高质量）

### ✅ 音色克隆测试
- 参考音频：`/root/voice/Kotori_black(vocal)/Kotori(vocal)_3.wav` (9.9s)
- 基础克隆 ✅
- 带风格控制（活泼、语速等）✅
- 高质量模式（cfg=3.0, timesteps=20）✅

### ✅ HTTP API 服务
- 代码位置：`/root/tts_server.py`
- 端口：6008
- 接口：
  - `GET /health` — 健康检查
  - `GET /v1/voices` — 可用音色列表
  - `POST /v1/audio/speech` — 文本转语音
- 支持音频缓存（相同文字不重复合成）
- 启动命令：`nohup /root/miniconda3/bin/python3 /root/tts_server.py > /tmp/tts_server.log 2>&1 &`

## 三、API 使用示例

```bash
# 健康检查
curl http://<AUTODL_PROXY_URL>:8443/health

# 列出音色
curl http://<AUTODL_PROXY_URL>:8443/v1/voices

# Kotori 语音合成
curl -X POST http://<AUTODL_PROXY_URL>:8443/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"input":"欧尼酱！今天也要加油哦！","voice":"kotori"}' \
  -o output.wav

# 音色设计模式（不需要参考音频）
curl -X POST http://<AUTODL_PROXY_URL>:8443/v1/audio/speech \
  -H "Content-Type: application/json" \
  -d '{"input":"你好，很高兴认识你！","voice":"default"}' \
  -o output.wav
```

## 四、音色配置

配置文件在 `/root/tts_server.py` 的 `VOICES` 字典中：

```python
VOICES = {
    'kotori': {           # 快速模式
        'reference_audio': '/root/voice/Kotori_black(vocal)/Kotori(vocal)_3.wav',
        'style_hint': '少女音，活泼可爱，元气满满',
        'cfg_value': 2.0,       # 音色还原度 (1-5)
        'inference_timesteps': 10,  # 质量 (5-30)
    },
    'kotori_hq': {        # 高质量模式
        'reference_audio': '同上',
        'cfg_value': 3.0,
        'inference_timesteps': 20,
    },
    'default': {          # 音色设计（无参考音频）
        'style_hint': '年轻女性，温柔自然',
    },
}
```

### 添加新角色

1. 上传参考音频到 `/root/voice/`
2. 在 `VOICES` 字典中添加配置
3. 重启服务：`kill $(lsof -t -i:6008) && nohup python3 /root/tts_server.py > /tmp/tts_server.log 2>&1 &`

## 五、公网访问

⚠️ **外网 URL 需在 AutoDL 控制台查看**

在 [AutoDL 控制台](https://www.autodl.com) → 实例列表 → 点击实例 → 查看「自定义服务」或实例详情，找到端口 6008 对应的公网代理地址（格式类似 `xxx.xxx.autodl.com:8443`）。

## 六、对接 AstrBot

AstrBot 原生支持 OpenAI TTS 协议。但本服务的接口略有不同（使用 `voice` 而非 `model` 来选择音色）。

### 方案 A：AstrBot 直接配置

如果 AstrBot 支持自定义 TTS API，配置：
- API 地址：`http://<AUTODL_PROXY_URL>:8443/v1/audio/speech`
- 参数：`{"input": "{text}", "voice": "kotori"}`

### 方案 B：写 AstrBot 插件

插件在 LLM 回复后调用 TTS API，然后通过消息平台发送语音。

## 七、日常运维

```bash
# SSH 进入
ssh -p 25244 root@connect.westd.seetacloud.com

# 查看服务状态
curl http://localhost:6008/health

# 查看日志
tail -f /tmp/tts_server.log

# 重启服务
kill $(lsof -t -i:6008)
nohup /root/miniconda3/bin/python3 /root/tts_server.py > /tmp/tts_server.log 2>&1 &

# 查看 GPU 使用
nvidia-smi

# 查看实例状态（通过 API）
curl -X POST https://www.autodl.art/api/v1/adl_dev/dev/instance/pro/list \
  -H "Authorization: <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"page_index":1,"page_size":1}'

# 关机实例
curl -X POST https://www.autodl.art/api/v1/adl_dev/dev/instance/pro/power_off \
  -H "Authorization: <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"instance_uuid":"pro-7808804f0022"}'
```

## 八、已知问题

- flash_attn 预编译包不支持 RTX 5090 (Blackwell 架构 sm_12.0)，导致 nano-vllm 加速不可用
- 替代方案：标准 voxcpm 包使用 PyTorch SDPA，已确认可用，RTF ~0.3-0.6
- AutoDL snapshot API (`/api/v1/adl_dev/dev/instance/pro/snapshot`) 返回 404，公网代理地址需从控制台获取

## 九、测试音频

| 文件 | 说明 |
|------|------|
| `outputs/kotori_api.wav` | API 合成: "欧尼酱！今天也要加油哦！" (kotori) |
| `kotor_clone_basic.wav` | 基础克隆测试 |
| `kotor_clone_styled.wav` | 带风格控制的克隆 |
| `kotor_clone_hq.wav` | 高质量克隆 |

（部分文件在服务器 `/root/outputs/` 和 `/tmp/` 目录下）
