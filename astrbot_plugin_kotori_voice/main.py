from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
from astrbot.api import logger
from astrbot.api.event.filter import on_llm_response
from astrbot.api.message_components import Record, Plain
from astrbot.core.message.message_event_result import MessageChain
from astrbot.core.provider.entities import LLMResponse

import aiohttp
import os
import re
import tempfile
import asyncio
import urllib.parse

# ===== 配置 =====
TTS_API = "https://uu644366-7808804f0022.westd.seetacloud.com:8443"
DEFAULT_VOICE = "kotori_jp"
TRANSLATE_API = "https://api.mymemory.translated.net/get"
# ===============

# 括号匹配：中文括号、英文括号、方头括号
PAREN_RE = re.compile(r'[（(【［].*?[）)】］]')
# 星号动作描述
ACTION_RE = re.compile(r'\*[^*]+\*')
# 标记符号
MARKER_RE = re.compile(r'^[⚫🎀⚠️🔴🟢].*?\s', re.MULTILINE)


@register("astrbot_plugin_kotori_voice", "AstrBot Community",
          "拦截LLM回复→翻译成日语→Kotori语音发送。中文文字+日语语音。", "1.1.0")
class KotoriVoicePlugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)
        self.enabled = True
        self.api_url = TTS_API
        self.voice = DEFAULT_VOICE
        self.cache: dict[str, str] = {}
        self._pending: set[str] = set()

    async def initialize(self):
        logger.info(f"[KotoriVoice] v1.1 加载，TTS: {self.api_url}")
        try:
            async with aiohttp.ClientSession() as s:
                async with s.get(f"{self.api_url}/health",
                                 timeout=aiohttp.ClientTimeout(total=5)) as r:
                    if r.status == 200:
                        data = await r.json()
                        logger.info(f"[KotoriVoice] TTS正常: {data}")
                    else:
                        logger.warning(f"[KotoriVoice] TTS异常 HTTP {r.status}")
        except Exception as e:
            logger.warning(f"[KotoriVoice] TTS不可达: {e}")

    @on_llm_response()
    async def on_llm_response(self, event: AstrMessageEvent, response: LLMResponse):
        if not self.enabled:
            return

        text = self._extract_text(response)
        if not text or len(text.strip()) < 3:
            return

        logger.info(f"[KotoriVoice] LLM回复: {text[:60]}...")
        # 后台异步：清洗 → 翻译 → TTS → 发送
        asyncio.create_task(self._process_and_send(event, text))

    async def _process_and_send(self, event: AstrMessageEvent, text: str):
        """清洗中文回复 → 翻译日语 → TTS合成 → 发送语音"""
        try:
            # 1. 清洗：去掉括号内容、星号动作、标记
            cleaned = self._clean_text(text)
            if not cleaned or len(cleaned.strip()) < 2:
                logger.info(f"[KotoriVoice] 清洗后无有效内容")
                return

            logger.info(f"[KotoriVoice] 清洗后: {cleaned[:60]}...")

            # 2. 翻译：中文 → 日语
            japanese = await self._translate_zh_to_ja(cleaned)
            if not japanese:
                logger.warning("[KotoriVoice] 翻译失败，跳过语音")
                return

            logger.info(f"[KotoriVoice] 日语: {japanese[:60]}...")

            # 3. TTS 合成 + 发送
            cache_key = f"ja_{japanese}"
            if cache_key in self._pending:
                return

            if cache_key in self.cache and os.path.exists(self.cache[cache_key]):
                await self._send_audio(event, self.cache[cache_key])
                return

            self._pending.add(cache_key)
            try:
                audio_path = await self._call_tts(japanese)
                if audio_path:
                    self.cache[cache_key] = audio_path
                    await self._send_audio(event, audio_path)
            finally:
                self._pending.discard(cache_key)

        except Exception as e:
            logger.error(f"[KotoriVoice] 处理失败: {e}")

    def _clean_text(self, text: str) -> str:
        """清洗文本：去掉心理描写、环境描写、动作指示等括号内容，修正角色名"""
        # 修正角色自称：琴里 → ことり
        text = text.replace('琴里', 'ことり')
        # 去掉括号内容
        text = PAREN_RE.sub('', text)
        # 去掉星号动作
        text = ACTION_RE.sub('', text)
        # 去掉模式标记
        text = MARKER_RE.sub('', text)
        # 去掉多余空白
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = re.sub(r'[ \t]{2,}', ' ', text)
        return text.strip()

    async def _translate_zh_to_ja(self, text: str) -> str | None:
        """中文翻译成日语（使用 MyMemory 免费翻译 API）"""
        try:
            params = {'q': text, 'langpair': 'zh-CN|ja'}
            url = f"{TRANSLATE_API}?{urllib.parse.urlencode(params)}"
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
                    if r.status != 200:
                        logger.error(f"[KotoriVoice] 翻译API返回 {r.status}")
                        return None
                    data = await r.json()
                    status = data.get('responseStatus', 0)
                    if status == 200:
                        result = data.get('responseData', {}).get('translatedText', '')
                        if result and result != text:
                            return result
                        logger.error("[KotoriVoice] 翻译结果为空或相同")
                    else:
                        logger.error(f"[KotoriVoice] 翻译失败: status={status}")
                    return None
        except Exception as e:
            logger.error(f"[KotoriVoice] 翻译异常: {e}")
            return None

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
                        return None
                    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
                    tmp.write(data)
                    tmp.close()
                    logger.info(f"[KotoriVoice] 语音: {len(data)}B -> {tmp.name}")
                    return tmp.name
        except Exception as e:
            logger.error(f"[KotoriVoice] TTS异常: {e}")
            return None

    async def _send_audio(self, event: AstrMessageEvent, audio_path: str):
        """发送音频文件"""
        try:
            chain = MessageChain()
            chain.chain.append(Record.fromFileSystem(audio_path))
            await event.send(chain)
            logger.info("[KotoriVoice] 语音已发送")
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
