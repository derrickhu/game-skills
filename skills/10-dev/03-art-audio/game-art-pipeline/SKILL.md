---
name: game-art-pipeline
description: >-
  End-to-end game art asset pipeline and 2D/2.5D visual polish methodology:
  design prompts, unify art style and cool-ground vs warm-foreground color
  layering, generate images with Vertex AI (vertex-media), split grids, remove
  backgrounds, crop/trim, and deliver final assets. Use when the user asks to
  generate game art, character sprites, item icons, UI assets, map/prop sheets,
  iso deco art, fix muddy/flat game visuals or ground-foreground contrast, or
  batch image asset production for games.
---

# Game Art Pipeline（端到端游戏美术资产管线）

端到端出图闭环：**Prompt 设计 → Vertex AI 生图 → 宫格切图 → 批量抠图 → 裁剪留边 → 交付工程**。

## 目录约定

```
{WORKSPACE}/docs/prompt/                      # Prompt 文本（工程内）

../game_assets/{PROJECT}/assets/
├── raw/                                      # 原始生成图
├── split/                                    # 切格单图
├── nobg/                                     # 透明底 PNG
└── final/                                    # 裁边成品，可直接进工程
```

- 美术资产仓默认在工作区旁路 `game_assets`（Git LFS）；确认前不进游戏仓。
- 最终交付遵循工程结构（Unity `Assets/Resources/Art` / `Assets/ArtCdn`，PixiJS `minigame/images/` 等）。
- 美术质量优先，大图走 CDN（见 `rules/art-quality-over-package-size.mdc`）。

## 提示词与专项 references

动手前先读：

- [references/prompt-hard-rules.md](references/prompt-hard-rules.md) — 禁否定句、实物色、参考图防主体污染
- [references/visual-hierarchy-and-color-layering.md](references/visual-hierarchy-and-color-layering.md) — 画面质感统一、地面低饱和调冷与前景暖色分层、日间视觉舒适度定量门禁（明度/暗像素/背景噪点）、2.5D 手绘漫画河道四层 Shader 配方、废土战斗「晴日破败」多城区差异化方法论与离屏 3D 载具 `1024 MSAA + Alpha 涂装蒙版` 融入 2D 手绘世界标准
- [references/sprite-sheet-qc.md](references/sprite-sheet-qc.md) — 精灵表网格/锚定/scale_profile
- [references/map-layered-pipeline.md](references/map-layered-pipeline.md) — 可玩分层地图合同
- [references/iso-deco-room-art.md](references/iso-deco-room-art.md) — 等距房壳与家具
- [references/diorama-3d-25d-craft.md](references/diorama-3d-25d-craft.md) — 3D+2.5D 微缩沙盘混合工艺（青瓷江水/岛屿入水投影/保纹理受击闪/圆角进度条防折痕）
- [references/overseas-casual-tactile-art-standard.md](references/overseas-casual-tactile-art-standard.md) — 海外头部休闲游戏美术顶层设计原则与资产生成指南（先立视觉北极星与双方案概念比稿、60-30-10 日间通透美学、真实材质与统一光源、去白雾与自色相高级暗部色彩观、三层实体落地感、实景拼板可读性验收及跨项目 3D/2.5D 工程参数速查）
- [references/perspective-25d-board-and-pieces.md](references/perspective-25d-board-and-pieces.md) — 固定视角 2D 预渲染+2.5D 透视 vs AI 3D 建模（Hunyuan3D）选型判断树、2.5D 真透视立体棋盘与单应映射/GI 光照图乘算烘焙、28° 俯拍 3/4 棋子底线对齐 × 三瓣纯高斯接触影、恒定 PPU 扩边棋子动作帧波浪、主角 10 帧无缝过渡序列带与玻璃容器防穿帮标准

抠图选型见 `remove-background` 的 `model-selection` 参考页。

## 执行步骤

### Step 1: 设计 Prompt 并存档

1. 先检查当前工程 `docs/` 的美术风格规范或已有参考图。
2. 编写结构化 Prompt：宫格布局、统一风格、逐格主体（正面描述）。
3. 末尾元约束可加 `NO TEXT, no labels, no captions, no writing anywhere in the image`；主体句不要写「不要 X」。
4. 参考图只借鉴构图/光影/风格，不抄参考内容与文字。
5. 保存到 `{WORKSPACE}/docs/prompt/{task_name}_prompt.txt`。

### Step 2: 生图（Vertex AI 优先）

```bash
python3 ~/.cursor/skills/vertex-media/scripts/list_media.py image

python3 ~/.cursor/skills/vertex-media/scripts/generate.py image \
  --prompt-file {WORKSPACE}/docs/prompt/{task_name}_prompt.txt \
  --output {ASSETS}/raw/{task_name}.png \
  --model gemini-2.5-flash-image \
  --aspect-ratio 3:4
```

带参考图加 `--image`。模型按 `vertex-media` 决策表选。仅当 Vertex 重试仍失败才回退 Cursor `GenerateImage`；禁止回退已归档的 `gemini-image-gen`。

### Step 3–5: 切图 / 抠图（默认 BiRefNet 零白边）/ 零裁切装框与双指标质检

```bash
python3 ~/.cursor/skills/game-art-pipeline/scripts/split_grid.py \
  {ASSETS}/raw/{task_name}.png {COLS} {ROWS} -o {ASSETS}/split/ --names a,b,c

# 默认一律走 birefnet-general + --alpha-cutoff 12（杜绝 isnet-anime / flood-fill 白边！）
python3 ~/.cursor/skills/remove-background/scripts/rembg_batch.py \
  {ASSETS}/split/ -o {ASSETS}/nobg/ -m birefnet-general

python3 ~/.cursor/skills/game-art-pipeline/scripts/crop_trim.py \
  {ASSETS}/nobg/ -o {ASSETS}/final/ --padding 4
```

- **角色/灵宠立绘零裁切 `fit-inside` 装框铁律**：严禁把 `1:1` 角色原图通过 `cover` / 中心裁切硬塞进 `4:5`（如 `512×640`）竖幅立绘框，宽体角色（横姿灵兽、巨螯、展翼、长尾）必然被左右直切变半身残图；必须采用等比 `fit-inside` 缩放并强制四边留足 **`≥5%`（≥26px）透明安全留白**。
- **批量双指标自动质检门禁（入库前必跑）**：
  1. **4 边直切率**：统计图幅最外缘像素列/行的非透明占比，立绘 `L/R >= 3%` 立即判边缘裁切返工；
  2. **实心光效方框占比 `bbox_fill`**：统计非透明外接矩形内实心像素占比，全身觉醒立绘 `>= 82%` 或头像 `>= 85%` 立即判未抠净方框底板；对原图自带大面积方框光效的个例，统一用纯色平底重绘后走 `birefnet-general`（CPU 模式 `--alpha-cutoff 12`）精抠，并目检封闭环状空腔（如尾圈/臂弯）内是否残留背景色块。
- **线上替换 `ArtCdn` 贴图防强缓存**：替换线上已发布的 CDN 角色立绘/头像时，务必将对应子包目录纳入增量哈希上传脚本，并在客户端 `GetCdnUrl` 对该子包前缀追加轻量版本 query（如 `?v=290`），确保老玩家端立即击穿 `max-age=31536000` 强缓存看到修复后的新图。

### Step 6: 验收与交付

1. 读图抽检（**务必垫深灰/深色底板目检**）：确认边缘零白边、透明通道干净、风格一致、无残留文字。
2. 拷贝到目标工程目录并跑工程构建/导入检查。

## 常见避坑

- 同类图标尽量同一宫格一次出图。
- **抠图默认统一用 `birefnet-general`**，禁止默认使用 `isnet-anime` 或手写 flood-fill / 魔棒去白脚本（必留锯齿白边）；仅当极个别小件被误抠时再单件手动对比回退（见 `remove-background` 选型表）。
- 交付后务必按工程规则 build / CDN 预检。
