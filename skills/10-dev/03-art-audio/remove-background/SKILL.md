---
name: remove-background
description: Remove image backgrounds to create transparent PNGs using rembg with BiRefNet / isnet-anime models. Supports single and batch processing. Use when the user needs background removal, image cutout, transparent PNG generation, matting, or rembg usage for game assets.
---

# Remove Background

用 rembg + BiRefNet / isnet-anime 把带底图变成透明 PNG。macOS Apple Silicon 用 **CPU 多线程**，禁止 CoreML。

## 入库红线与选型

详见 [references/model-selection.md](references/model-selection.md)：

- 最终入库禁止 flood-fill / 纯色键当主去底
- 插画/棋盘物优先 `isnet-anime`；人物/复杂 UI 优先 `birefnet-general`
- 奶白描边小件注意误抠，可改边缘白底切除或换模型

## Requirements

- Python 3, `rembg` >= 2.0, `onnxruntime` >= 1.19, `Pillow`
- Install: `pip3 install rembg onnxruntime Pillow`
- Models auto-download to `~/.u2net/` on first use

## Models

| Model | Size | Speed (M2) | Use Case |
|-------|------|-----------|----------|
| `birefnet-general` | 928MB | ~9.5s | 最高质量（人物/复杂边缘） |
| `birefnet-general-lite` | 214MB | ~4.6s | UI/批量更快 |
| `isnet-anime` | 168MB | ~3s | 二次元/插画/棋盘物 |
| `u2net` | 176MB | ~3s | 非常规主流程 |

## Single / Batch

```bash
python3 {SKILL_DIR}/scripts/rembg_single.py <input_image> [-o output.png] [-m model_name]
python3 {SKILL_DIR}/scripts/rembg_batch.py <input_dir> [-o output_dir] [-m model_name]
```

Session loads once and reuses across batch images.

## Critical Notes

1. **NEVER use CoreMLExecutionProvider** — hangs on macOS. Always `CPUExecutionProvider`.
2. **`OMP_NUM_THREADS=8`** already in scripts.
3. Output must be PNG (RGBA).
4. After rembg, optional `game-art-pipeline/scripts/crop_trim.py` for alpha trim.
5. Stuck process? Likely CoreML — `kill -9` and re-run with CPU provider.
