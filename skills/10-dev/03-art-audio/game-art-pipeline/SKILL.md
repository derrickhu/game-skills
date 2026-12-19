---
name: game-art-pipeline
description: >-
  End-to-end game art asset pipeline and 2D/2.5D visual polish methodology:
  design prompts, match project references, choose figure-ground color
  layering, generate images using the host policy, split grids, remove
  backgrounds, crop/trim, and deliver final assets. Use when the user asks to
  generate game art, character sprites, item icons, UI assets, map/prop sheets,
  iso deco art, fix muddy/flat game visuals or ground-foreground contrast, or
  batch image asset production for games.
---

# Game Art Pipeline（端到端游戏美术资产管线）

涉及风格选择、商业质感或整屏重构时，先用 `game-art-direction` 锁定样板、展示尺寸与改动范围。本技能负责生成、拆分、透明处理与交付。已有明确规格时直接按规格生产。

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

按任务选读，先在真实邻接物旁检验代表件，再批量处理。

- [references/prompt-hard-rules.md](references/prompt-hard-rules.md) — 禁否定句、实物色、参考图防主体污染
- [明暗分层、河道与离屏载具](references/visual-hierarchy-and-color-layering.md) — 日间俯视案例，数值用于同场景诊断。
- [references/sprite-sheet-qc.md](references/sprite-sheet-qc.md) — 精灵表网格/锚定/scale_profile、固定关卡换图与同屏辨识度复查、单列替换与跨皮肤文案核验
- [references/map-layered-pipeline.md](references/map-layered-pipeline.md) — 可玩分层地图合同
- [references/iso-deco-room-art.md](references/iso-deco-room-art.md) — 等距房壳与家具
- [references/diorama-3d-25d-craft.md](references/diorama-3d-25d-craft.md) — 3D+2.5D 微缩沙盘混合工艺（青瓷江水/岛屿入水投影/保纹理受击闪/圆角进度条防折痕）
- [明亮玩具风的材质实验](references/overseas-casual-tactile-art-standard.md) — 与项目方向吻合时再试验，不自动套用配色比例、描边和提饱和。
- [references/perspective-25d-board-and-pieces.md](references/perspective-25d-board-and-pieces.md) — 固定视角 2D 预渲染+2.5D 透视 vs AI 3D 建模（Hunyuan3D）选型判断树、2.5D 真透视立体棋盘与单应映射/GI 光照图乘算烘焙、28° 俯拍 3/4 棋子底线对齐 × 三瓣纯高斯接触影、恒定 PPU 扩边棋子动作帧波浪、主角 10 帧无缝过渡序列带与玻璃容器防穿帮标准

抠图选型见 `remove-background` 的 `model-selection` 参考页。

## 执行步骤

### Step 1: 设计 Prompt 并存档

1. 先检查当前工程 `docs/` 的美术风格规范或已有参考图。
2. 编写结构化 Prompt：宫格布局、统一风格、逐格主体（正面描述）。
3. 末尾元约束可加 `NO TEXT, no labels, no captions, no writing anywhere in the image`；主体句不要写「不要 X」。
4. 参考图只借鉴构图/光影/风格，不抄参考内容与文字。
5. 保存到 `{WORKSPACE}/docs/prompt/{task_name}_prompt.txt`。

### Step 2: 按宿主选择生图工具

遵循 [工作室生图规则](../../../rules/dev/vertex-image-proxy.mdc)。Codex 和 Antigravity 优先使用内置生图模型，只有明确额度耗尽后才按需转 Vertex 补齐剩余图片。使用内置工具时跳过以下 Vertex 命令，直接进入切图与验收。

仅进入 Vertex 流程后执行以下示例。

```bash
python3 ~/.cursor/skills/vertex-media/scripts/list_media.py image

python3 ~/.cursor/skills/vertex-media/scripts/generate.py image \
  --prompt-file {WORKSPACE}/docs/prompt/{task_name}_prompt.txt \
  --output {ASSETS}/raw/{task_name}.png \
  --model gemini-2.5-flash-image \
  --aspect-ratio 3:4
```

带参考图加 `--image`。模型按 `vertex-media` 决策表选。Cursor 在 Vertex 重试仍失败时可回退其内置 `GenerateImage`；禁止回退已归档的 `gemini-image-gen`。

### Step 3–5: 切图、按需抠图与装框抽检

原生透明且边缘正确时跳过抠图，保留半透明玻璃和投影。核对透明通道、浅底、深底及真实底图，排查缩放、预乘与运行叠光。保留原件，对照后再替换。

```bash
python3 ~/.cursor/skills/game-art-pipeline/scripts/split_grid.py \
  {ASSETS}/raw/{task_name}.png {COLS} {ROWS} -o {ASSETS}/split/ --names a,b,c

# 仅需去底时按 remove-background 选择模型
python3 ~/.cursor/skills/remove-background/scripts/rembg_batch.py \
  {ASSETS}/split/ -o {ASSETS}/nobg/ -m birefnet-general

python3 ~/.cursor/skills/game-art-pipeline/scripts/crop_trim.py \
  {ASSETS}/nobg/ -o {ASSETS}/final/ --padding 4
```

- 全身立绘需要保留完整轮廓时用等比 `fit-inside`，按动作幅度试留白。特写、出血底图和九宫格采用各自裁切合同。
- **原批次立绘告警样例**。用已知合格与缺陷样本校准后目检，密实图标、方牌或刻意裁切都可能误报。
  1. **4 边直切率**：统计图幅最外缘像素列/行的非透明占比，立绘 `L/R >= 3%` 标记复核是否意外切边；
  2. **实心光效方框占比 `bbox_fill`**：统计非透明外接矩形内实心像素占比，全身觉醒立绘 `>= 82%` 或头像 `>= 85%` 检查是否有底板残留；对原图自带大面积方框光效的个例，可对照纯色平底重绘后走 `birefnet-general`（CPU 模式 `--alpha-cutoff 12`）精抠，并目检封闭环状空腔（如尾圈/臂弯）内是否残留背景色块。
- **线上替换 `ArtCdn` 贴图防强缓存**：替换线上已发布的 CDN 角色立绘/头像时，务必将对应子包目录纳入增量哈希上传脚本，并在客户端 `GetCdnUrl` 对该子包前缀追加轻量版本 query（如 `?v=290`），确保老玩家端立即击穿 `max-age=31536000` 强缓存看到修复后的新图。

### Step 6: 验收与交付

1. 在真实底图与实际尺寸复核轮廓、留白、锚点和文字。涉及动画时比较出现、峰值与稳定状态，区分贴图与运行时效果。
2. 拷贝到目标工程目录并跑工程构建/导入检查。

## 常见避坑

- 同类图标尽量同一宫格一次出图。
- 需要去底时按 `remove-background` 选型，保留原生透明图和细小孔洞。
- 交付后务必按工程规则 build / CDN 预检。
