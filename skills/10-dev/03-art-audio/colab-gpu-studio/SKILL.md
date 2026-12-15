---
name: colab-gpu-studio
description: >-
  Deploy and operate remote open-source GPU AI workstations on Google Colab
  (A100/L4/T4) for game video generation (MiniMax-H3 ref2va/fl2va audio+video),
  2D art decomposition/matting/motion (See-Through PSD layering, BiRefNet
  matting, LivePortrait micro-motion, Qwen-Image-Layered), and AI 3D asset
  generation (Hunyuan3D-2 / 2mini + local Blender 5.2 FBX & 32-dir comic
  turntable). Use when deploying or calling Colab GPU models, troubleshooting
  Colab OOM/Python 3.13/T4 SDPA/transformers 5.x issues, running MiniMax-H3
  video batches, generating 3D GLB/FBX game vehicles or props from 2D art,
  decomposing sprites into PSD layers, or extending Colab pipelines.
---

# Colab GPU Studio（开源视频与 2D 美术远端算力工作站）

将 Google Colab（T4 / L4 / A100）抽象为跨项目复用的**远端 GPU 微服务管线**，通过「**Google Drive 权重持久化 + 独立虚拟环境隔离 + FastAPI 异步队列 + Cloudflare 临时隧道 + 空闲自动断连看门狗**」，由本机零依赖 CLI 直接调用。

> **何时用本技能 vs 其他媒体技能**：
> - 日常单图/宫格出图、BGM、TTS、短片段云端视频 → 先用内置生图能力或 `vertex-media`。
> - 批量 0.4s 物理短音效 → `game-sfx-gen`。
> - 需要**开源可控音画同出长视频（`MiniMax-H3` 5–14s 多参考图+音色克隆）**、**单图自动拆多层补全 PSD（`See-Through` / `Qwen-Image-Layered`）**、**2048px 发丝抠图（`BiRefNet`）** 或后续扩展 **3D 自动绑骨（`UniRig`）** → 用本技能。

## 1. 模型与 GPU 选型决策表

| 能力模块 | Notebook | 本机 CLI | 推荐 GPU | 最低 GPU | 典型产出与状态 |
|---|---|---|---|---|---|
| **音画同出视频（MiniMax-H3）** | `notebooks/colab_minimax_h3.ipynb` | `scripts/h3_video.py` | **A100 80G / 40G**（开 High-RAM） | A100 40G | 5–14.4s 24fps 带口型与音色克隆 MP4（**已大规模实测可用**） |
| **角色自动拆层（See-Through）** | `notebooks/colab_2d_studio.ipynb` | `scripts/studio_2d.py --mode seethrough` | **L4 24G / A100** | T4 16G（需 fp16 SDPA 补丁） | ~15–23 层遮挡补全 `.psd` + 透明 PNG + `layers.json`（**适合拆件后进 Spine/Live2D/PixiJS 绑骨验证**） |
| **发丝高精度抠图（BiRefNet）** | `notebooks/colab_2d_studio.ipynb` | `scripts/studio_2d.py --mode birefnet` | T4 / L4 | T4 16G | 1024/2048px 无损透明 PNG（本机 `bria-rmbg` 可作轻量平替） |
| **场景/UI 拆层（Qwen-Image-Layered）** | `notebooks/colab_2d_studio.ipynb` | `scripts/studio_2d.py --mode qwen_layered` | **A100 / L4 24G (4-bit)** | L4 24G | 场景、门店、UI 弹窗分层 PNG |
| **微动效驱动（LivePortrait）** | `notebooks/colab_2d_studio.ipynb` | `scripts/studio_2d.py --mode liveportrait` | T4 / L4 | T4 16G | 表情/眨眼视频（**注意：2D 风格化游戏立绘实机观感易发假，见第 4 节质检红线**） |
| **2D 转 3D 漫画资产（Hunyuan3D-2 / 2mini）** | `notebooks/colab_hunyuan3d.ipynb` | `scripts/hunyuan3d_cli.py` + `scripts/process_truck_3d_poc.py` | **L4 22G**（完整 2.0 + 贴图） | 免费 T4 16G（自动切 2mini） | 带 2048 贴图 `.glb` → 本机 Blender 5.2 自动产 **B1 实时 FBX (~280KB)** + **B2 32向 2:1 漫画转盘**（**`mori-rosa` 9 件资产实机验收通过**） |

## 2. 统一工作流（两大管线通用）

```text
[1] 上传对应 Notebook 到 Google Colab → Runtime 切对应 GPU（A100 必开 High-RAM）
[2] 顺序执行 Step 1（挂载 Drive 缓存 + 独立环境）→ Step 2（加载/自检）→ Step 3（FastAPI + cloudflared）
[3] 复制 Step 3 末尾打印的 ENDPOINT 与 TOKEN，在本机执行 --save-endpoint 绑定并探活
[4] 本机调用 CLI 异步提交 + 轮询下载（失败/超时支持 --resume <job_id> 续接）
[5] 任务结束自动由 25 分钟空闲看门狗 runtime.unassign() 释放 GPU，防止白扣 CU
```

### 轨道 A：MiniMax-H3 音画视频快速调用

```bash
# 1) 绑定隧道（凭证存 ~/.config/minimax_h3/endpoint.json，0600 权限，不入库）
python3 ~/.cursor/skills/colab-gpu-studio/scripts/h3_video.py \
  --save-endpoint "https://xxxx.trycloudflare.com" --token "<H3_TOKEN>"

# 2) 主体参考 + 音色参考生成（提示词中用 <Picture 1> / <Audio 1> 指代）
python3 ~/.cursor/skills/colab-gpu-studio/scripts/h3_video.py \
  --mode ref2va --image scene_ref.jpg --audio voice_ref.wav \
  --prompt-file prompt.txt --aspect-ratio 9:16 --duration 5 --steps 14 --fast \
  --output out/shot_01.mp4
```

### 轨道 B：2D 美术拆层 / 抠图 / 微动效快速调用

```bash
# 1) 绑定隧道（凭证存 ~/.config/studio_2d/endpoint.json）
python3 ~/.cursor/skills/colab-gpu-studio/scripts/studio_2d.py \
  --save-endpoint "https://xxxx.trycloudflare.com" --token "<STUDIO2D_TOKEN>"

# 2) See-Through 单图拆多层 PSD + 透明 PNG + 网格预览图
python3 ~/.cursor/skills/colab-gpu-studio/scripts/studio_2d.py \
  --mode seethrough --image sprite.png --output-dir out/layered_char

# 3) BiRefNet 高清抠图（L4/A100 可加 --hr 2048px）
python3 ~/.cursor/skills/colab-gpu-studio/scripts/studio_2d.py \
  --mode birefnet --image raw.jpg --hr --output out/cutout.png
```

> 若本机网络访问 `trycloudflare.com` 超时，在命令前加 `HTTPS_PROXY=http://127.0.0.1:7897`。

## 3. 专项深度参考（按需读取，避免上下文膨胀）

- **通用运维、GPU 选型与新模型扩展规范**：读 [references/colab-ops-playbook.md](references/colab-ops-playbook.md)
- **MiniMax-H3 视频部署、40G A100 防 OOM 配方与批量 Audio-Gate 质检**：读 [references/video-minimax-h3.md](references/video-minimax-h3.md)
- **2D Studio 避坑实录（Python 3.13 / MPLBACKEND / T4 SDPA OOM）与实机美术复盘**：读 [references/art2d-studio-engines.md](references/art2d-studio-engines.md)
- **Hunyuan3D-2 + Blender 5.2 2D→3D 漫画载具管线与 B1 vs B2 实机对比**：读 [references/ai3d-hunyuan3d-blender.md](references/ai3d-hunyuan3d-blender.md)

## 4. 实战血泪红线（每次交付前必检）

1. **严禁跳过单角色真机验证就全量批量铺开**：
   - 任何新 AI 动效方案（LivePortrait、SimplePlane 网格形变、See-Through 拆件绑骨）必须先做 **1 个代表角色 → 实机/编辑器真实运行验收**，确认用户认可质感后再批量扩展。
   - **已验证反模式**：在风格化 2D 乙女/二次元立绘上，用 LivePortrait 局部贴头图集叠加或用 SimplePlane 强行驱动躯干摇晃，即使单帧静态截图无接缝，**实机运行动态质感仍容易僵硬/违和**，远不如原画高清立绘或真·多部件骨骼绑定。
2. **固定视角休闲棋盘/小物件严禁盲上 Hunyuan3D 3D 建模**：
   - `Hunyuan3D-2 + Blender` 仅适用于**必须 360°/32 向多角度转向（如载具/炮塔）或真 3D 物理碰撞**的资产；
   - 对固定 28° 俯视角的休闲棋盘、消除棋子、盲盒手办、柜台吉祥物，AI 3D 自动烘焙贴图在微距下易发灰发泥、丢失皮克斯级高光与软胶质感，最终几乎必然推倒重做——此类项目一律直接走 `game-art-pipeline` 技能的**纯 2D 电影级预渲染 + 2.5D 单应透视 + 恒定 PPU 动作关键帧**规范（`perspective-25d-board-and-pieces`），无需启动 Colab 3D。
3. **纸娃娃换装前置约束**：不同姿势、不同手臂遮挡、不同光影批次的既有整图立绘**无法直接硬切混搭**；要做换装，要么只叠独立配饰层（头饰/耳饰/光环），要么基于**锁定姿态的统一素体**重新出分层衣物。
4. **Colab 显存与环境铁律**：
   - Colab 宿主已升级 Python 3.13，开源模型一律用 `uv venv --python 3.12 / 3.10` 隔离，并强制设置 `MPLBACKEND=Agg`。
   - **T4（`sm_75`）不支持 `bf16` Flash/MemEfficient SDPA**，跑 `See-Through` 会退化为 19.84GB Math 注意力 OOM，必须走 Notebook 内置的 `fp16` SDPA 包装器或优先抢 L4 24GB。
   - **40G A100 跑 MiniMax-H3** 必须用 `Qwen3-VL 4-bit GPU + Transformer INT8 CPU block_level (use_stream=False)` 且限制 `reference_image_short_edge=1024`，严禁开 `use_stream=True` 导致 pin_memory 撑爆 83.5G RAM。
5. **持续演进闭环**：每次新验证一个 Colab 模型或踩到新坑，将可复用修复回写到本技能 `notebooks/`、`scripts/` 与 `references/`，并用 `skillctl.py capture` / `doctor` 纳管演进。
