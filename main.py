from __future__ import annotations

import asyncio
import json
import random
import re
import time
from pathlib import Path
from typing import Any

import dashscope
from dashscope.audio.tts_v2 import SpeechSynthesizer

from astrbot.api import AstrBotConfig, logger
from astrbot.api.event import AstrMessageEvent, MessageChain, filter
from astrbot.api.message_components import Image, Plain, Record
from astrbot.api.star import Context, Star, register


def _resolve_astrbot_data_root() -> Path:
    try:
        from astrbot.api.star import StarTools

        p = Path(StarTools.get_data_dir("astrbot_plugin_qwen_tts_voice")).resolve()
        if p.parent.name == "plugin_data":
            return p.parent.parent
    except Exception:
        pass
    cwd_data = Path.cwd() / "data"
    if (cwd_data / "cmd_config.json").is_file():
        return cwd_data
    return Path.home() / ".astrbot" / "data"


ASTRBOT_DATA_ROOT = _resolve_astrbot_data_root()
CMD_CFG_PATH = ASTRBOT_DATA_ROOT / "cmd_config.json"
TEMP_AUDIO_DIR = ASTRBOT_DATA_ROOT / "temp"

_VOICE_REQUEST_KEYWORDS = (
    "发语音",
    "发条语音",
    "发个语音",
    "用语音",
    "语音说",
    "语音回",
    "念给我听",
    "说给我听",
    "听你声音",
    "听听你的声音",
    "开口说",
)
_URL_RE = re.compile(r"https?://|www\.|b23\.tv|BV[a-zA-Z0-9]{10,12}")
_CLEAN_BRACKETS_RE = re.compile(r"\[[^\]]{1,24}\]")


@register(
    "astrbot_plugin_qwen_tts_voice",
    "Xiyuuu2333",
    "机器人智能嗓子：阿里云百炼 qwen-audio-3.1-tts-flash（1.1x），同时支持日常短句随机语音与情绪/点名必发语音。",
    "1.0.0",
)
class QwenTTSVoice(Star):
    def __init__(self, context: Context, config: AstrBotConfig):
        super().__init__(context)
        self.config = config
        self._last_random_ts: dict[str, float] = {}
        self._tool_sent_turns: dict[str, float] = {}
        TEMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    def _cfg(self, key: str, default: Any) -> Any:
        try:
            val = self.config.get(key, default)
            return default if val is None else val
        except Exception:
            return default

    def _get_dashscope_key(self) -> str:
        if not CMD_CFG_PATH.is_file():
            return ""
        try:
            cfg = json.loads(CMD_CFG_PATH.read_text(encoding="utf-8-sig"))
            target_id = str(self._cfg("qwen_provider_source_id", "qwen") or "qwen").strip()
            for src in cfg.get("provider_sources", []):
                if isinstance(src, dict) and src.get("id") == target_id and src.get("enable", True):
                    keys = src.get("key") or []
                    return str(keys[0]).strip() if isinstance(keys, list) and keys else str(keys).strip()
        except Exception as e:
            logger.warning(f"[QwenTTSVoice] 读取百炼 Key 失败: {e}")
        return ""

    def _synthesize_sync(self, text: str) -> Path | None:
        api_key = self._get_dashscope_key()
        if not api_key:
            logger.warning("[QwenTTSVoice] 未找到百炼 API Key，跳过语音合成")
            return None
        model = str(self._cfg("model", "qwen-audio-3.1-tts-flash") or "qwen-audio-3.1-tts-flash").strip()
        voice = str(self._cfg("voice", "anxiaolan_v3.1") or "anxiaolan_v3.1").strip()
        rate = float(self._cfg("speech_rate", 1.1) or 1.1)
        rate = max(0.5, min(2.0, rate))

        dashscope.api_key = api_key
        syn = SpeechSynthesizer(model=model, voice=voice, speech_rate=rate)
        audio_bytes = syn.call(text)
        if not audio_bytes:
            return None

        TEMP_AUDIO_DIR.mkdir(parents=True, exist_ok=True)
        out_path = TEMP_AUDIO_DIR / f"xiaoyu_voice_{int(time.time() * 1000)}_{random.randint(100, 999)}.mp3"
        out_path.write_bytes(audio_bytes)
        return out_path

    async def synthesize(self, text: str) -> Path | None:
        clean = _CLEAN_BRACKETS_RE.sub("", text or "").strip()
        clean = re.sub(r"[*#`>_~]+", "", clean).strip()
        if not clean:
            return None
        loop = asyncio.get_running_loop()
        try:
            return await loop.run_in_executor(None, self._synthesize_sync, clean)
        except Exception as e:
            logger.warning(f"[QwenTTSVoice] 语音合成失败: {e}")
            return None

    @filter.llm_tool(name="send_voice_message")
    async def tool_send_voice_message(self, event: AstrMessageEvent, text: str) -> str:
        """当你想要亲口发一条QQ语音消息给对方（例如对方点名让你发语音/念给他听/叫声哥，或者晚安、撒娇、安慰、特别开心情绪到位时）调用此工具直接发送语音条。

        Args:
            text(string): 要用语音亲口说出来的口语化短句（建议 5~80 字，不要包含链接、表情标签或 Markdown 符号）
        """
        if not self._cfg("enabled", True):
            return "语音功能当前已关闭，请直接用文字回复。"
        if event.get_group_id() and not self._cfg("allow_in_group", True):
            return "群聊未开启语音功能，请直接用文字回复。"

        audio_path = await self.synthesize(text)
        if not audio_path:
            return "语音合成暂时失败了，请直接用文字自然回复即可。"

        try:
            await event.send(MessageChain([Record.fromFileSystem(str(audio_path))]))
            self._tool_sent_turns[event.unified_msg_origin] = time.time()
            logger.info(f"[QwenTTSVoice] 工具主动发送语音成功: {text[:30]}")
            return "语音条已经成功发出去了！不需要把同样的话再用文字重复一遍，如果没别的补充，简短收尾或发个表情即可。"
        except Exception as e:
            logger.warning(f"[QwenTTSVoice] 发送语音失败: {e}")
            return "语音发送失败，请直接用文字回复。"

    @filter.on_decorating_result()
    async def maybe_convert_to_voice(self, event: AstrMessageEvent) -> None:
        """双模式兜底：1) 用户点名要听语音时必转语音；2) 日常短句按概率偶发转语音。"""
        if not self._cfg("enabled", True):
            return
        if event.get_group_id() and not self._cfg("allow_in_group", True):
            return

        # Skip if send_voice_message tool already sent a voice in this turn (within 20s)
        umo = event.unified_msg_origin
        if time.time() - self._tool_sent_turns.get(umo, 0) < 20:
            return

        result = event.get_result()
        if not result or not getattr(result, "chain", None):
            return

        chain = result.chain
        # Never hijack messages that already have Record or Image (stickers)
        if any(isinstance(c, (Record, Image)) for c in chain):
            return

        plain_parts = [c.text for c in chain if isinstance(c, Plain) and c.text]
        full_text = "".join(plain_parts).strip()
        if not full_text or _URL_RE.search(full_text) or "```" in full_text:
            return

        user_msg = (event.message_str or "").strip()
        explicit_request = any(kw in user_msg for kw in _VOICE_REQUEST_KEYWORDS)

        min_chars = int(self._cfg("min_chars", 4))
        max_chars = int(self._cfg("max_chars", 68))

        should_speak = False
        if explicit_request and len(full_text) <= 150:
            should_speak = True
        elif min_chars <= len(full_text) <= max_chars:
            prob = float(self._cfg("random_voice_probability", 0.16) or 0.0)
            cooldown = int(self._cfg("random_cooldown_seconds", 240))
            now = time.time()
            if prob > 0 and (now - self._last_random_ts.get(umo, 0) >= cooldown):
                if random.random() < prob:
                    should_speak = True
                    self._last_random_ts[umo] = now

        if not should_speak:
            return

        audio_path = await self.synthesize(full_text)
        if not audio_path:
            return

        rec = Record.fromFileSystem(str(audio_path))
        if self._cfg("dual_output", False):
            result.chain.append(rec)
        else:
            result.chain = [rec]
        mode_tag = "点名触发" if explicit_request else "随机偶发"
        logger.info(f"[QwenTTSVoice] 已转 QQ 语音 ({mode_tag}, {len(full_text)}字): {full_text[:28]}")

    @filter.command("说")
    async def cmd_speak(self, event: AstrMessageEvent):
        """手动测试机器人语音：/说 你好呀"""
        raw = (event.message_str or "").strip()
        text = re.sub(r"^/?说\s*", "", raw).strip() or "你好呀，语音测试成功啦！"
        audio_path = await self.synthesize(text)
        if not audio_path:
            yield event.plain_result("嗓子暂时哑了一下，等会儿再试试~")
            return
        yield event.chain_result([Record.fromFileSystem(str(audio_path))])
