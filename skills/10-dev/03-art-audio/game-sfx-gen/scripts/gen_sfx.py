#!/usr/bin/env python3
"""
从文字描述生成游戏音效（ElevenLabs Sound Effects）并后处理成小游戏可直接用的规格。

为什么要后处理：ElevenLabs 返回 44.1k 立体声 128kbps，且首尾常带几十到几百毫秒静音。
直接塞进游戏会有两个后果——包体翻几倍，以及「按下去过一会儿才响」的迟滞感。
本脚本统一裁掉首尾静音、转单声道、峰值归一化，通常能把单个音效压到 5~15KB。

用法见同目录 ../SKILL.md。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

API_URL = "https://api.elevenlabs.io/v1/sound-generation"
DEFAULT_MODEL = "eleven_text_to_sound_v2"
# 向 API 要 44.1k/128k，压缩留给本地 ffmpeg 做，避免二次有损叠加
REQUEST_FORMAT = "mp3_44100_128"
# API 硬下限。UI 点击这类音效需要 0.15~0.2s（再长手感发黏），比下限还短，
# 所以请求时抬到 0.5s，再在后处理里硬裁回目标时长。
API_MIN_DURATION = 0.5

# 游戏短音效的默认交付规格
DEFAULT_BITRATE = "96k"
DEFAULT_SAMPLE_RATE = 44100
# -45dB 以下视为静音。阈值再低会误裁掉音尾的自然衰减
SILENCE_THRESHOLD_DB = -45
# 归一化目标峰值。取 -2dB 而不是 -1dB 是因为 mp3 有损编码会产生 overshoot：
# 按 -1dB 归一化后实测编码结果会顶到 0.0dB，正好贴在削波边缘。
TARGET_PEAK_DB = -2.0
# UI 点击绝不能用强压缩：makeup 压缩会抹掉瞬态，听感变成「闷木头敲击」。
# 也不要猛抬高频：equalizer +5k 容易把模型噪声抬成「沙哑刺耳」。
# 只做高通去 rumble + 峰值限位，清脆靠提示词本身。
COMPRESS_UI = (
    "highpass=f=200,"
    "lowpass=f=12000,"
    "alimiter=limit=0.79:attack=0.5:release=8"
)
# 长音效可以压主体；短 UI 音走上面那条。
COMPRESS_DEFAULT = (
    "highpass=f=60,"
    "equalizer=f=1800:t=q:w=0.7:g=3,"
    "acompressor=threshold=-20dB:ratio=4:attack=5:release=60:makeup=8,"
    "alimiter=limit=0.79:attack=1:release=20"
)


class SfxError(RuntimeError):
    pass


@dataclass
class Spec:
    """一条音效的生成需求"""
    name: str
    text: str
    output: Path
    duration: float | None = None
    prompt_influence: float = 0.3
    loop: bool = False
    bitrate: str = DEFAULT_BITRATE
    mono: bool = True
    trim: bool = True
    normalize: bool = True
    notes: str = ""

    @classmethod
    def from_dict(cls, d: dict, base_dir: Path, defaults: dict) -> "Spec":
        merged = {**defaults, **d}
        missing = [k for k in ("name", "text", "output") if not merged.get(k)]
        if missing:
            raise SfxError(f"清单条目缺少字段 {missing}: {d}")
        out = Path(merged["output"])
        if not out.is_absolute():
            out = (base_dir / out).resolve()
        return cls(
            name=str(merged["name"]),
            text=str(merged["text"]),
            output=out,
            duration=_opt_float(merged.get("duration")),
            prompt_influence=float(merged.get("prompt_influence", 0.3)),
            loop=bool(merged.get("loop", False)),
            bitrate=str(merged.get("bitrate", DEFAULT_BITRATE)),
            mono=bool(merged.get("mono", True)),
            trim=bool(merged.get("trim", True)),
            normalize=bool(merged.get("normalize", True)),
            notes=str(merged.get("notes", "")),
        )


def _opt_float(v) -> float | None:
    if v is None or v == "":
        return None
    return float(v)


def resolve_api_key(explicit: str | None) -> str:
    if explicit:
        return explicit
    env = os.environ.get("ELEVENLABS_API_KEY")
    if env:
        return env
    # 优先读取隔离在用户配置目录的秘钥，避免入库；兼容旧技能目录内 api_key.local
    candidates = [
        Path.home() / ".config" / "dk-skills" / "game-sfx-gen" / "api_key.local",
        Path.home() / ".config" / "elevenlabs" / "api_key",
        Path(__file__).resolve().parent.parent / "api_key.local",
    ]
    for path in candidates:
        if path.exists():
            key = path.read_text(encoding="utf-8").strip()
            if key:
                return key
    raise SfxError(
        "缺少 ElevenLabs API key。任选其一：\n"
        "  1. export ELEVENLABS_API_KEY=xxx\n"
        f"  2. 写入 {candidates[0]}\n"
        "  3. --api-key xxx\n"
        "申请：https://elevenlabs.io/app/settings/api-keys"
    )


def require_ffmpeg() -> None:
    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            raise SfxError(f"未找到 {exe}。macOS: brew install ffmpeg")


def generate_raw(spec: Spec, api_key: str, timeout: int) -> bytes:
    import requests

    body: dict = {
        "text": spec.text,
        "model_id": DEFAULT_MODEL,
        "prompt_influence": spec.prompt_influence,
    }
    if spec.duration is not None:
        body["duration_seconds"] = max(API_MIN_DURATION, spec.duration)
    if spec.loop:
        body["loop"] = True

    resp = requests.post(
        API_URL,
        params={"output_format": REQUEST_FORMAT},
        headers={"xi-api-key": api_key, "Content-Type": "application/json"},
        json=body,
        timeout=timeout,
    )
    if resp.status_code != 200:
        detail = resp.text[:400].replace("\n", " ")
        raise SfxError(f"API {resp.status_code}: {detail}")
    if not resp.content:
        raise SfxError("API 返回空响应")
    return resp.content


def peak_db(path: Path) -> float | None:
    """读音频峰值电平（dB）。用 volumedetect 而不是 loudnorm：
    短音效样本太少，响度归一化结果不稳，峰值归一化才可预测。"""
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "volumedetect",
         "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", r.stderr)
    return float(m.group(1)) if m else None


def _run_ffmpeg(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SfxError(f"ffmpeg 失败: {r.stderr.strip()[:300]}")


def duration_of(path: Path) -> float:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(r.stdout.strip())
    except (ValueError, TypeError):
        return 0.0


# 短于此值视为无效产物：人耳对 30ms 以下几乎无感知，多半是裁静音把内容裁光了
MIN_VALID_DURATION = 0.03


def post_process(raw: bytes, spec: Spec) -> bytes:
    """
    两遍处理。必须两遍：裁静音本身会改变峰值（实测能抬 3~4dB），
    拿裁剪前的峰值去算增益会直接把结果推到 0dB 削波。
    中间用 WAV 落地，让峰值测量不受 mp3 编码 ringing 干扰。
    """
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        src = tmp / "raw.mp3"
        src.write_bytes(raw)

        # 第一遍：裁静音 → 按需硬裁到目标时长 → 声道/采样率归一，输出无损
        stage = tmp / "stage.wav"

        # 极短音效不裁尾：那点尾部静音省不下多少体积，但把自然衰减一起裁掉会让
        # 音听起来是「断」的（实测 0.18s 的 UI 音被裁到 0.05s）。硬裁+淡出足够收尾。
        trim_tail = spec.duration is None or spec.duration >= 0.3

        def build_pass1(trim: bool) -> list[str]:
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src)]
            filters: list[str] = []
            if trim:
                # 首部静音是「按下不响」的主因，必须裁。
                sil = (f"silenceremove=start_periods=1:start_silence=0:"
                       f"start_threshold={SILENCE_THRESHOLD_DB}dB:detection=peak")
                filters.append(sil)
                if trim_tail:
                    filters += ["areverse", sil, "areverse"]
            if spec.duration is not None and spec.duration < API_MIN_DURATION:
                # 必须在裁静音之后截：先截会把前导静音算进时长，音头反而被切掉。
                # 末端加短淡出，否则波形被硬切在非零点会爆一声 click。
                fade = min(0.02, spec.duration * 0.25)
                filters += [
                    f"atrim=0:{spec.duration}",
                    f"afade=t=out:st={max(0.0, spec.duration - fade):.4f}:d={fade:.4f}",
                ]
            if filters:
                cmd += ["-af", ",".join(filters)]
            if spec.mono:
                cmd += ["-ac", "1"]
            cmd += ["-ar", str(DEFAULT_SAMPLE_RATE), str(stage)]
            return cmd

        _run_ffmpeg(build_pass1(spec.trim))
        if spec.trim and duration_of(stage) < MIN_VALID_DURATION:
            # 整段都低于静音阈值时会被裁光（模型偶尔给出极轻的音）。
            # 不裁重来，交由归一化把音量抬起来，总比产出空文件好。
            _run_ffmpeg(build_pass1(trim=False))
        if duration_of(stage) < MIN_VALID_DURATION:
            raise SfxError(
                f"产物时长仅 {duration_of(stage):.3f}s，模型这次几乎没出声。"
                "重试或调整提示词（避免 almost no tail 这类会掐掉衰减的措辞）")

        # 第二遍：压缩抬主体 → 峰值限位 → 编码。
        # 短 UI 音额外加中高频 EQ，否则手机喇叭几乎听不见。
        dst = tmp / "out.mp3"
        pass2 = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(stage)]
        if spec.normalize:
            is_ui = (
                spec.duration is not None and spec.duration <= 0.35
            ) or any(k in spec.name for k in ("ui_", "click", "tab", "tick", "denied"))
            af = COMPRESS_UI if is_ui else COMPRESS_DEFAULT
            pass2 += ["-af", af]
        pass2 += ["-b:a", spec.bitrate, "-codec:a", "libmp3lame", str(dst)]
        _run_ffmpeg(pass2)

        if not dst.exists():
            raise SfxError("ffmpeg 未产出文件")
        final = duration_of(dst)
        if final < MIN_VALID_DURATION:
            raise SfxError(f"编码后时长仅 {final:.3f}s，产物无效")
        return dst.read_bytes()


def probe(path: Path) -> str:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=channels,sample_rate:format=duration,bit_rate",
         "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    try:
        d = json.loads(r.stdout)
        st = (d.get("streams") or [{}])[0]
        fm = d.get("format") or {}
        dur = float(fm.get("duration", 0))
        br = int(fm.get("bit_rate", 0)) // 1000
        ch = "mono" if str(st.get("channels")) == "1" else "stereo"
        return f"{dur:.2f}s {st.get('sample_rate')}Hz {ch} {br}kbps"
    except Exception:
        return "?"


def load_specs(args: argparse.Namespace) -> list[Spec]:
    if args.manifest:
        mf = Path(args.manifest).resolve()
        if not mf.exists():
            raise SfxError(f"清单不存在: {mf}")
        data = json.loads(mf.read_text(encoding="utf-8"))
        defaults = data.get("defaults", {}) if isinstance(data, dict) else {}
        items = data.get("sfx", data) if isinstance(data, dict) else data
        if not isinstance(items, list):
            raise SfxError("清单格式应为 {defaults?, sfx: [...]} 或顶层数组")
        base = Path(args.base_dir).resolve() if args.base_dir else mf.parent
        specs = [Spec.from_dict(it, base, defaults) for it in items]
        if args.only:
            wanted = {s.strip() for s in args.only.split(",") if s.strip()}
            unknown = wanted - {s.name for s in specs}
            if unknown:
                raise SfxError(f"--only 指定了清单中不存在的名字: {sorted(unknown)}")
            specs = [s for s in specs if s.name in wanted]
        return specs

    if not args.text or not args.output:
        raise SfxError("单条模式需要 --text 与 --output（或改用 --manifest）")
    return [Spec(
        name=Path(args.output).stem,
        text=args.text,
        output=Path(args.output).resolve(),
        duration=args.duration,
        prompt_influence=args.prompt_influence,
        loop=args.loop,
        bitrate=args.bitrate,
        mono=not args.stereo,
        trim=not args.no_trim,
        normalize=not args.no_normalize,
    )]


def main() -> int:
    ap = argparse.ArgumentParser(
        description="生成游戏音效（ElevenLabs）并压成小游戏规格")
    ap.add_argument("--manifest", help="批量清单 JSON")
    ap.add_argument("--base-dir", help="清单内相对 output 的基准目录（默认清单所在目录）")
    ap.add_argument("--only", help="只生成清单中的这些 name，逗号分隔")
    ap.add_argument("--text", help="单条模式：音效描述")
    ap.add_argument("--output", "-o", help="单条模式：输出 mp3 路径")
    ap.add_argument("--duration", type=float, help="时长秒 0.5~30，省略则由模型推断")
    ap.add_argument("--prompt-influence", type=float, default=0.3,
                    help="贴合提示词的程度 0~1，默认 0.3")
    ap.add_argument("--loop", action="store_true", help="生成无缝循环（适合环境音）")
    ap.add_argument("--bitrate", default=DEFAULT_BITRATE, help=f"输出码率，默认 {DEFAULT_BITRATE}")
    ap.add_argument("--stereo", action="store_true", help="保留立体声（默认转单声道）")
    ap.add_argument("--no-trim", action="store_true", help="不裁首尾静音")
    ap.add_argument("--no-normalize", action="store_true", help="不做峰值归一化")
    ap.add_argument("--force", action="store_true", help="覆盖已存在的输出文件")
    ap.add_argument("--dry-run", action="store_true", help="只打印计划，不调 API")
    ap.add_argument("--api-key", help="覆盖 ELEVENLABS_API_KEY")
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()

    try:
        specs = load_specs(args)
    except SfxError as e:
        print(f"错误: {e}", file=sys.stderr)
        return 2

    if not specs:
        print("没有待生成的音效")
        return 0

    if args.dry_run:
        print(f"=== dry-run: {len(specs)} 条 ===")
        for s in specs:
            exists = " [已存在]" if s.output.exists() else ""
            dur = f"{s.duration}s" if s.duration else "auto"
            print(f"  {s.name} -> {s.output}{exists}")
            print(f"      {dur} influence={s.prompt_influence} loop={s.loop} {s.bitrate}")
            print(f"      \"{s.text}\"")
        return 0

    try:
        require_ffmpeg()
        api_key = resolve_api_key(args.api_key)
    except SfxError as e:
        print(f"错误: {e}", file=sys.stderr)
        return 2

    ok = skipped = failed = 0
    for i, s in enumerate(specs, 1):
        if s.output.exists() and not args.force:
            print(f"[{i}/{len(specs)}] 跳过（已存在，--force 覆盖）: {s.name}")
            skipped += 1
            continue
        print(f"[{i}/{len(specs)}] {s.name} ... ", end="", flush=True)
        try:
            raw = generate_raw(s, api_key, args.timeout)
            out = post_process(raw, s)
            s.output.parent.mkdir(parents=True, exist_ok=True)
            s.output.write_bytes(out)
            got = duration_of(s.output)
            warn = ""
            if s.duration and got < s.duration * 0.5:
                # 时长比目标短一截通常是裁掉了尾部静音（正常），但短一半以上
                # 往往意味着模型没给够内容，值得回看提示词
                warn = f"  <- 明显短于目标 {s.duration}s，建议核对提示词"
            print(f"{len(out) / 1024:.1f}KB  {probe(s.output)}{warn}")
            ok += 1
        except SfxError as e:
            print(f"失败: {e}")
            failed += 1
        except Exception as e:  # 网络/依赖等意外
            print(f"失败: {type(e).__name__}: {e}")
            failed += 1

    print(f"\n完成: {ok} 成功 / {skipped} 跳过 / {failed} 失败")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
