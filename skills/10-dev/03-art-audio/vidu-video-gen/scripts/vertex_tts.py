#!/usr/bin/env python3
"""
用 Vertex Gemini TTS 合成旁白或角色台词。短音效仍走 game-sfx-gen，背景音乐仍走 Lyria。

默认与 vertex-media 配音入口保持一致。
更早的 gemini-2.5-*-tts 返回裸 PCM，本脚本补上 wav 头。
鉴权读 ~/.config/vertex/config.json，通过 vertex-media 的代理和鉴权。
"""
from __future__ import annotations

import argparse
import base64
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from vertex_client import connect

DEFAULT_MODEL = "gemini-3.1-flash-tts-preview"
GLOBAL_MODELS = {
    "gemini-3.8-flash-tts",
    "gemini-3.8-flash-lite-tts",
    "gemini-2.5-flash-tts",
    "gemini-2.5-pro-tts",
}
REGIONAL_MODELS = {"gemini-3.1-flash-tts-preview"}
PCM_RATE = 24000


class TtsError(RuntimeError):
    pass


def _voice_config(model: str, voice: str) -> dict:
    if model.startswith("gemini-3.8"):
        return {"voice": voice}
    return {"prebuiltVoiceConfig": {"voiceName": voice}}


def synthesize(post, model: str, text: str, voice: str, style: str, language: str) -> tuple[bytes, str]:
    part = {"text": text}
    if style and model.startswith("gemini-3.8"):
        part["speechMetadata"] = {"style": style}
    elif style:
        part["text"] = "Say the following in this style: {}. {}".format(style, text)
    speech = {"voiceConfig": _voice_config(model, voice)}
    if language:
        speech["languageCode"] = language
    body = {
        "contents": [{"role": "user", "parts": [part]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": speech,
        },
    }
    data = post("generateContent", body, 180)
    for cand in data.get("candidates") or []:
        for block in (cand.get("content") or {}).get("parts") or []:
            blob = block.get("inlineData") or block.get("inline_data") or {}
            raw = blob.get("data")
            if raw:
                return base64.b64decode(raw), blob.get("mimeType") or blob.get("mime_type") or "audio/wav"
    raise TtsError("响应里没有音频")


def _as_wav(audio: bytes) -> bytes:
    if audio.startswith(b"RIFF"):
        return audio
    import io
    buf = io.BytesIO()
    with wave.open(buf, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(PCM_RATE)
        handle.writeframes(audio)
    return buf.getvalue()


def _write(audio: bytes, output: Path) -> None:
    wav = _as_wav(audio)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.suffix.lower() == ".mp3":
        if shutil.which("ffmpeg") is None:
            raise TtsError("要 mp3 需安装 ffmpeg。或把 --output 改成 .wav")
        tmp = output.with_suffix(".wav.tmp")
        try:
            tmp.write_bytes(wav)
            proc = subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(tmp),
                 "-ac", "1", "-ar", str(PCM_RATE), "-b:a", "64k", str(output)],
                capture_output=True, text=True,
            )
            if proc.returncode != 0 or not output.is_file():
                raise TtsError("ffmpeg 失败: {}".format((proc.stderr or "")[:240]))
        finally:
            try:
                tmp.unlink()
            except OSError:
                pass
        return
    target = output if output.suffix.lower() == ".wav" else output.with_suffix(".wav")
    target.write_bytes(wav)
    if target != output:
        print("写成 {}".format(target))


def main() -> int:
    parser = argparse.ArgumentParser(description="用 Vertex Gemini TTS 合成语音")
    parser.add_argument("--text", default="")
    parser.add_argument("--text-file", default="")
    parser.add_argument("--output", required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL, choices=sorted(GLOBAL_MODELS | REGIONAL_MODELS))
    parser.add_argument("--voice", default="Kore", help="预置音色，如 Kore、Charon、Puck、Leda")
    parser.add_argument("--style", default="", help="语气，如 calm、cheerful。3.8 走 speechMetadata")
    parser.add_argument("--language", default="", help="如 zh-CN、en-US。空则由模型判断")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    text = args.text.strip()
    if args.text_file:
        text = Path(args.text_file).expanduser().read_text(encoding="utf-8").strip()
    output = Path(args.output).expanduser()
    try:
        if not text:
            raise TtsError("需要 --text 或 --text-file")
        if output.exists() and not args.force:
            print("跳过 {}（已存在，加 --force 覆盖）".format(output))
            return 0
        post = connect(args.model, "global" if args.model in GLOBAL_MODELS else None)
        print("合成 {}  model={}  voice={}".format(output.name, args.model, args.voice), flush=True)
        audio, mime = synthesize(post, args.model, text, args.voice, args.style, args.language)
        _write(audio, output)
        written = output if output.suffix.lower() == ".mp3" or output.is_file() else output.with_suffix(".wav")
        if not written.is_file():
            written = output.with_suffix(".wav")
        print("完成 {}  {} 字节  mime={}".format(written, written.stat().st_size, mime))
        return 0
    except TtsError as exc:
        print("Error: {}".format(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
