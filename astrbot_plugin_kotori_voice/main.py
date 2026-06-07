from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
from astrbot.api import logger
from astrbot.api.event.filter import on_llm_response
from astrbot.api.message_components import Record, Plain
from astrbot.core.message.message_event_result import MessageChain
from astrbot.core.provider.entities import LLMResponse

import aiohttp
import os
import tempfile
import asyncio

# ===== 配置（按需修改）=====
TTS_API = "https://uu644366-7808804f0022.westd.seetacloud.com:8443"
DEFAULT_VOICE = "kotori_jp"
# ==========================

@register("astrbot_plugin_kotori_voice", "AstrBot Community",
          "Kotori日语语音回复插件——将LLM输出转为Kotori日语语音并发送", "1.0.0")
class KotoriVoicePlugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)
        self.enabled = True
        self.api_url = TTS_API
        self.voice = DEFAULT_VOICE
        self.cache: dict[str, str] = {}
        self._pending: set[str] = set()

    async def initialize(self):
        logger.info(f"[KotoriVoice] 插件加载，API: {self.api_url}")
        try:
            async with aiohttp.ClientSession() as s:
                async with s.get(f"{self.api_url}/health",
                                 timeout=aiohttp.ClientTimeout(total=5)) as r:
                    if r.status == 200:
                        logger.info(f"[KotoriVoice] TTS服务正常: {await r.json()}")
                    else:
                        logger.warning(f"[KotoriVoice] TTS异常 HTTP {r.status}")
        except Exception as e:
            logger.warning(f"[KotoriVoice] TTS不可达: {e}")

    @on_llm_response()
    async def on_llm_response(self, event: AstrMessageEvent, response: LLMResponse):
        """LLM 回复后，异步生成语音并发送"""
        if not self.enabled:
            return

        text = self._extract_text(response)
        if not text or len(text.strip()) < 2:
            return

        logger.info(f"[KotoriVoice] 获取LLM回复: {text[:60]}...")
        # 不阻塞文字回复，后台异步合成+发送
        asyncio.create_task(self._generate_and_send(event, text))

    async def _generate_and_send(self, event: AstrMessageEvent, text: str):
        """后台：调TTS API → 保存音频 → 发送"""
        if text in self._pending:
            return

        # 缓存命中
        if text in self.cache and os.path.exists(self.cache[text]):
            logger.info(f"[KotoriVoice] 缓存命中")
            await self._send_audio(event, self.cache[text])
            return

        self._pending.add(text)
        try:
            audio_path = await self._call_tts(text)
            if audio_path:
                self.cache[text] = audio_path
                await self._send_audio(event, audio_path)
        except Exception as e:
            logger.error(f"[KotoriVoice] 失败: {e}")
        finally:
            self._pending.discard(text)

    async def _call_tts(self, text: str) -> str | None:
        """调 TTS API 获取音频"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.api_url}/v1/audio/speech",
                    json={"input": text, "voice": self.voice},
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as r:
                    if r.status != 200:
                        logger.error(f"[KotoriVoice] TTS返回 {r.status}")
                        return None
                    data = await r.read()
                    if len(data) < 100:
                        logger.error(f"[KotoriVoice] 音频过小: {len(data)}B")
                        return None

                    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                    tmp.write(data)
                    tmp.close()
                    logger.info(f"[KotoriVoice] 语音: {len(data)}B -> {tmp.name}")
                    return tmp.name
        except asyncio.TimeoutError:
            logger.error("[KotoriVoice] TTS超时")
        except Exception as e:
            logger.error(f"[KotoriVoice] TTS异常: {e}")
        return None

    async def _send_audio(self, event: AstrMessageEvent, audio_path: str):
        """将音频文件发送到聊天"""
        try:
            record = Record.fromFileSystem(audio_path)
            chain = MessageChain()
            chain.chain.append(record)
            await event.send(chain)
            logger.info(f"[KotoriVoice] 语音已发送")
        except Exception as e:
            logger.error(f"[KotoriVoice] 发送失败: {e}")

    def _extract_text(self, response: LLMResponse) -> str:
        """从 LLMResponse 提取纯文本"""
        if response.result_chain is None:
            return ""
        texts = []
        for comp in response.result_chain.chain:
            if hasattr(comp, 'text'):
                texts.append(str(comp.text))
        return "".join(texts)

    async def terminate(self):
        logger.info("[KotoriVoice] 插件卸载")
