# astrbot_plugin_qwen_tts_voice

> 基于阿里云百炼 **`qwen-audio-3.1-tts-flash`**（通过 DashScope `SpeechSynthesizer`）的 AstrBot **双模式智能语音插件**——支持自定义语速倍率（如 `1.1x`），兼顾「日常短句自然偶发语音」与「情绪到位 / 用户点名必发语音」，完美适配 QQ 陪伴型机器人。

[![AstrBot](https://img.shields.io/badge/AstrBot-4.27%2B-27a7d8)](https://github.com/AstrBotDevs/AstrBot)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

---

## 为什么做这个插件？

1. **原生适配 `qwen-audio-3.1-tts-flash` + 自定义语速**：直接通过 `dashscope.audio.tts_v2.SpeechSynthesizer` 调用，支持 `anxiaolan_v3.1` 等新版音色及 `speech_rate`（`0.5 ~ 2.0`，推荐 `1.1`），并且支持**阿里云百炼「AI 通用型节省计划」自动抵扣**（单条 30 字语音约 ¥0.003–0.006）；
2. **双模式自然触发（不烦人、像真人）**：
   - **情绪/点名必发**：注册 `send_voice_message` AI 工具（角色在晚安、撒娇、安慰等情绪到位时可主动发语音），并对“发语音 / 发条语音 / 念给我听 / 听你声音”等关键词自动兜底转语音；
   - **日常短句轻度偶发**：仅对 `4 ~ 68` 字、不含网址/代码块/表情包的短句，按配置概率（默认 `16%`）与冷却时间（默认 `240` 秒）自然转为语音条；长回复与链接自动保持文字；
3. **零重复配置 API Key**：自动复用 AstrBot `cmd_config.json` 中已配置的阿里云百炼源（默认 `qwen`）API Key。

---

## 安装与配置

### 1. 安装插件
在 AstrBot WebUI → **插件** → **安装插件** 中填入本仓库地址：
```text
https://github.com/Xiyuuu2333/astrbot_plugin_qwen_tts_voice
```
安装完成后重启 AstrBot 即可自动加载（依赖 `dashscope`）。

> 💡 如果使用 OneBot v11（如 NeroNet / NapCat / Lagrange）发送 QQ 语音条，请确保协议端环境已安装 `ffmpeg` 用于 MP3 → SILK 转码。

### 2. 核心配置项
- `model`：百炼语音模型名，默认 `qwen-audio-3.1-tts-flash`（也支持 `cosyvoice-v2` 等 `SpeechSynthesizer` 模型）
- `voice`：音色 ID，默认 `anxiaolan_v3.1`（也支持在百炼控制台免费零样本复刻的专属音色）
- `speech_rate`：语速倍率（`0.5 ~ 2.0`），默认 `1.1`
- `qwen_provider_source_id`：复用 AstrBot 中的百炼提供商源 ID，默认 `qwen`
- `random_voice_probability` / `random_cooldown_seconds`：日常短句随机发语音概率（默认 `0.16`）与冷却秒数（默认 `240`）
- `dual_output`：发语音时是否同时保留文字气泡（默认 `false`，纯语音条更像真人）
- `allow_in_group`：是否允许在群聊发语音（默认 `true`）

---

## 使用方式

- **自然对话**：直接说「发条语音叫我一下」「念给我听」，或在日常聊天中自然偶发；
- **快捷测试指令**：`/说 你好呀，语音测试成功啦！`

## License

[MIT](LICENSE)
