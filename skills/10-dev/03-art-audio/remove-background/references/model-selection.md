# 抠图模型选型与入库红线

## 入库铁律

- **最终入库透明底 PNG 一律默认走 `rembg` + `birefnet-general`**，禁止用 flood-fill / 魔棒 / 固定 HEX 色键（绿幕、`#FF00FF`、`#FFF8F0` 等）作为写入游戏包的最终去底手段（flood-fill 在抗锯齿过渡区必留白边）。
- **禁止将 `isnet-anime` 作为默认批量模型**：实测在黑墨线美漫角色、复杂边缘及宽矩形地贴/UI 框上，`isnet-anime` 易留浅色锯齿白边甚至将大面积前景误判为背景；`birefnet-general` 在全品类资产上均可产出利落零白边透明图。
- 生图阶段可用纯白底/品红底方便切格，但**落盘入库以 `birefnet-general` 为默认标准**（内置 `--alpha-cutoff 12` 清理边缘微弱杂尘）。
- rembg 之后用 `game-art-pipeline` 的 `crop_trim.py` 按 alpha 裁边，并**在深色底板上目检确认零白边**后再入库。
- **禁止 CoreMLExecutionProvider**（macOS 易挂死）；脚本固定 `CPUExecutionProvider` + `OMP_NUM_THREADS=8`。

## 模型选型

| 资产类型 | 推荐模型 | 说明 |
|---|---|---|
| **全部常规游戏资产（角色/怪物、道具图标、UI 面板、建筑、地面贴花、3D 建模输入 A-Pose 稿）** | **`birefnet-general`（唯一默认）** | 边缘最利落、黑墨线零白边、复杂轮廓与透明护目镜/镂空处不误伤 |
| 超大批量草稿/速度优先预览 | `birefnet-general-lite` | 速度快一倍，定版仍建议换回 `birefnet-general` |
| 个别浅色描边/纯二次元小件被 `birefnet-general` 误抠 | `isnet-anime`（仅作单件人工回退，必须垫深底对比验收） | 不得写进默认批处理命令 |

`u2net` 边缘偏糙易留白边，禁止用于入库主流程。

## 命令

```bash
# 单张抠图（默认 birefnet-general + alpha-cutoff 12）
python3 ~/.cursor/skills/remove-background/scripts/rembg_single.py \
  <input.png> -o <output.png>

# 批量抠图（默认 birefnet-general + alpha-cutoff 12，单次加载模型复用）
python3 ~/.cursor/skills/remove-background/scripts/rembg_batch.py \
  <input_dir> -o <output_dir>
```

## 深色或彩色下沿抽检

适用于预期下沿为暗色或高饱和色的独立实心物件，如深金属包边。原图带透明通道也可能把浅底颜色混进不透明边缘，单看四角透明度和清理低 alpha 杂点都可能漏检。

```bash
python3 scripts/check_lower_edge.py before.png after.png
```

在本技能目录运行，只读扫描每列自下而上第一个 alpha ≥ 128 的像素。若 RGB 最小值 > 165 且通道极差 < 40，记为疑似浅色列。对比命中列占比与最长连续长度，空白列中断连续计数。在一组金属底座上，旧图 389/419 列命中，最长连续 126 列。重绘后为 0/712，最长 0 列。深色游戏场景复核确认原浅线消失。

这些参数只用于筛查。白毛、银边、雪地、浅色高光及发光物体会误报。工具会漏掉 alpha 较低的雾或侧边，不能用它裁切像素或判定整张图通过。额外开销为一次像素遍历。遇到不适合的配色，跳过数值判断，回到实际背景放大检查。若漏色连续且肉眼可见，回源重绘或修订透明稿，并重新检查。
