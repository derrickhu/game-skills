# 抠图模型选型与入库红线

## 入库铁律

- **最终入库透明底 PNG 必须走 rembg**，禁止用 flood-fill / 魔棒 / 固定 HEX 色键（绿幕、`#FF00FF`、`#FFF8F0` 等）作为写入游戏包的最终去底手段。
- 生图阶段可用品红底/白底方便后期，但**落盘入库仍以 rembg 为准**（极少数书面豁免除外）。
- rembg 之后可用 `game-art-pipeline` 的 `crop_trim.py` 按 alpha 裁边。
- **禁止 CoreMLExecutionProvider**（macOS 易挂死）；脚本固定 CPU + `OMP_NUM_THREADS`。

## 模型怎么选

| 资产类型 | 推荐模型 | 说明 |
|---|---|---|
| 2D 插画、棋盘合成物、白底 progression 合图 | `isnet-anime` | 卡通边缘更干净 |
| 人物胸像、店主、复杂 UI 壳、质量优先 | `birefnet-general` | 最高质量，较慢 |
| UI 面板、白/灰底、批量可接受略降质 | `birefnet-general-lite` | 更快 |
| 奶白描边小件被 BiRefNet 误抠没 | 边缘泛洪 `white_cut`（从图边去白）或换模型后人工验收 | 描边围住的白不要当背景 |

`u2net` 非常规入库主流程。

## 命令

```bash
python3 ~/.cursor/skills/remove-background/scripts/rembg_single.py \
  <input.png> -o <output.png> -m birefnet-general

python3 ~/.cursor/skills/remove-background/scripts/rembg_batch.py \
  <input_dir> -o <output_dir> -m isnet-anime
```
