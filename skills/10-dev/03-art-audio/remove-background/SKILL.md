---
name: remove-background
description: Remove image backgrounds to create crisp, halo-free transparent PNGs using rembg with BiRefNet (birefnet-general default) on CPU. Supports single and batch processing with alpha-dust cleanup. Use when the user needs background removal, image cutout, transparent PNG generation, matting, or rembg usage for game assets.
---

# Remove Background

用 rembg + **BiRefNet (`birefnet-general`)** 把带底图变成零白边透明 PNG。macOS Apple Silicon 固定使用 **CPU 多线程**，禁止 CoreML。

## 入库红线与默认选型

详见 [references/model-selection.md](references/model-selection.md)：

- **全类型资产默认一律用 `birefnet-general`**（角色/怪物、道具图标、建筑、场景道具、UI 面板、战术地贴），彻底避免 `isnet-anime` / flood-fill / 色键留白边、锯齿及宽画幅贴片误抠的问题。
- **严禁**以 flood-fill / 魔棒 / 固定 HEX 色键作为最终入库去底主流程（抗锯齿过渡像素必留白边）。
- `isnet-anime` 仅降级为**极少数特例人工回退项**，不得设为管线默认值。
- 脚本内置 `--alpha-cutoff 12` 清理半透明杂尘（`alpha < 12 -> 0`），避免白尘残边与 `getbbox()` 裁边漂移；入库前在深色底板目检边缘零白边。
- 若底缘按设计应为暗色或彩色，可用 [下沿抽检](references/model-selection.md#深色或彩色下沿抽检) 对比前后稿，排查已经混进不透明像素的浅色边。

## Requirements

- Python 3（macOS 若 Homebrew `python3` 未装依赖，显式调用带依赖的 `/usr/bin/python3`），`rembg` >= 2.0, `onnxruntime` >= 1.19, `Pillow`
- Install: `pip3 install rembg onnxruntime Pillow`
- Models auto-download to `~/.u2net/` on first use

## Models

| Model | Size | Speed (M2) | Use Case |
|-------|------|-----------|----------|
| `birefnet-general` **(默认首选)** | 928MB | ~8–9.5s | **所有游戏资产统一默认**（人物/怪物/图标/建筑/UI/地贴，边缘最干净零白边） |
| `birefnet-general-lite` | 214MB | ~4.6s | 大批量快速预览/对速度敏感时使用 |
| `isnet-anime` *(仅特例回退)* | 168MB | ~3s | 仅当 `birefnet-general` 对个别纯二次元小件误抠时手动对比回退，禁止默认 |
| `u2net` *(弃用)* | 176MB | ~3s | 边缘偏糙易留白边，禁止主流程使用 |

## Single / Batch

```bash
# 默认即为 -m birefnet-general 与 --alpha-cutoff 12（清理边缘半透噪点）
python3 {SKILL_DIR}/scripts/rembg_single.py <input_image> [-o output.png] [-m birefnet-general] [--alpha-cutoff 12]
python3 {SKILL_DIR}/scripts/rembg_batch.py <input_dir> [-o output_dir] [-m birefnet-general] [--alpha-cutoff 12]
```

Session loads once and reuses across batch images.

## Critical Notes

1. **NEVER use CoreMLExecutionProvider** — hangs on macOS. Always `CPUExecutionProvider`.
2. **`OMP_NUM_THREADS=8`** already in scripts.
3. Output must be PNG (RGBA) with `--alpha-cutoff 12` (default) to eliminate faint white halo dust.
4. After rembg, run `game-art-pipeline/scripts/crop_trim.py` for alpha trim, and inspect on a dark slate background to verify zero white edge.
5. Stuck process? Likely CoreML — `kill -9` and re-run with CPU provider.
