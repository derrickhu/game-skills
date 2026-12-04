# MiniMax-H3（海螺 3.0 开源音画同出）Colab A100 实战手册

本手册沉淀自 `game2D_duanju` 多角色剧情短视频生产实战，完整覆盖 40G/80G A100 部署防爆内存方案、提示词与参考图规范、以及批量队列自动化质检闭环。

---

## 1. 40G A100 + 83.5G RAM 稳态防 OOM 黄金配方

MiniMax-H3 完整权重体量极大（含 Qwen3-VL 多模态文本编码器 + 大尺寸 3D DiT Transformer + Video/Audio VAE）。在 Colab 常见的 **40G A100 + 83.5G High-RAM** 环境下，直接 BF16 加载会瞬间爆显存或爆内存。

已验证稳定的混合加载架构（已固化在 `notebooks/colab_minimax_h3.ipynb`）：

1. **按工作流按需拉取分区（省 62GB 空间与下载时间）**：
   - `WORKFLOW = "ref2va"`（参考图+音色克隆）仅拉取 `transformer_ref/*`；
   - `WORKFLOW = "fl2va"`（首尾帧转场）仅拉取 `transformer/*`。
2. **三段混合量化与显存驻留**：
   - **Qwen3-VL 文本/视觉编码器**：`BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=bfloat16)`，跳过 `visual` / `lm_head`，**直接常驻 GPU 显存（约 17.5 GB VRAM，占 0 GB 系统内存）**。
   - **MiniMaxH3Transformer3DModel**：`TorchAoConfig(Int8WeightOnlyConfig(version=2))`（跳过 `proj_in`、`audio_proj_in`、`context_embedder`、`time_embedder`、`norm_out`、`proj_out`、`audio_proj_out` 等敏感投影层），驻留系统内存约 **32 GB RAM**。
   - **关键防爆内存参数**：
     ```python
     active_tf.enable_group_offload(
         offload_type="block_level",
         num_blocks_per_group=1,
         onload_device=torch.device("cuda"),
         offload_device=torch.device("cpu"),
         use_stream=False,  # 铁律！use_stream=True 会启用 pin_memory 瞬间复制翻倍撑爆 83.5G RAM
     )
     ```
   - **参考图分辨率上限防爆显存**：
     ```python
     PIPE.register_to_config(reference_image_short_edge=1024)
     ```
     默认 `2048` 在多张竖图参考时会把输入放大到 `2048×3648`，直接把 Qwen3-VL 显存打爆；锁为 `1024` 后画质无损且显存极稳。
   - **环境变量**：`PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`。
3. **80G A100 + ≥140G RAM 自动切换**：Notebook 自动检测硬件，满足 `vram >= 74GB && ram >= 140GB` 时走全 BF16 + `ComponentsManager.enable_auto_cpu_offload(memory_reserve_margin="10GB")`。

---

## 2. 推理参数与画幅/帧数约束

| 参数 | 规则与实测建议 |
|---|---|
| **帧率与时长对齐** | 固定 **24 fps**，时长 5–14.375s，帧数必须满足 **`17 * n + 5 <= 345`**（如 5s → 124 帧、10s → 243 帧、14.375s → 345 帧），服务端 `snap_frames()` 已自动对齐 |
| **画幅档位** | `--fast`：`544×960`（9:16），速度提升约 **2.3 倍**，适合小游戏竖屏剧情快速批量生产；标准档：`768×1344` |
| **推理步数 `--steps`** | 批量快产实测 **`14` 步 + `--fast`** 性价比最高；精品关键镜头用 `20` 步 |
| **参考指代语法（`ref2va`）** | 提示词中按 CLI `--image` 与 `--audio` 传入顺序用 `<Picture 1>`、`<Picture 2>`、`<Audio 1>`、`<Audio 2>` 精确绑定角色长相与音色 |
| **首尾帧转场（`fl2va`）** | `--image first.jpg --last-frame last.jpg`，适合双关键帧镜头平滑过渡 |

---

## 3. 批量出片自动化质检经验（Audio-Gate + 断点续传）

大规模批量出片（如 10–80 条剧情切片）时，直接裸跑会遇到两个高频痛点：**偶发静音/对白音量极小**、以及**长队列中断重跑浪费 CU**。已验证的最佳工程实践：

1. **Audio-Gate 自动音量质检 + 自动换 Seed 重试**：
   - 每条切片下载后立即用 `ffmpeg` 提取 16kHz 单声道 WAV，计算 0.1s 滑动窗 RMS 峰值（dB）。
   - 对于有台词的镜头（传入了 `--audio` 且有字幕），若峰值 `< -26.5 dB`（偶发丢声/哑音），自动按种子池 `[42, 108, 2026]` 重跑，直到过检。
2. **RMS 能量窗口自动对齐字幕时间戳**：
   - 利用语音激活区间 `[s_start, s_end]` 按台词字数比例自动切分字幕起止时间，避免人工手调时间轴。
3. **状态机断点续传 + 已成片复用**：
   - 维护 `h3_batch_progress.json` 记录已完成剧集；单个镜头若已存在且大于 100KB 并通过 Audio-Gate，自动复用跳过。
4. **镜头衔接与小游戏压缩**：
   - 多镜头拼接使用 `0.38s` `xfade` 交叉淡入淡出，成片统一压为移动端友好码率并同步上传 CDN，不塞入小游戏首包。

---

## 4. 视觉画风一致性实测教训

- **角色参考图与目标画风必须同维度**：
  - 用 2.5D/半厚涂二次元立绘作为 `ref2va` 参考图时，MiniMax-H3 容易把人脸向写实/真人方向轻微拉偏；
  - 若追求更高质感，可先用生图模型将角色转成**纯 3D 影视级四视图参考板**再喂给视频模型，但**必须先抽样 1–2 条做新旧对比**，再由决策者权衡「画风升级收益 vs 全量重跑时间/CU 成本」（在 `game2D_duanju` 中评估后即决定保留现有视频、优先升级立绘与前端视觉）。
- **单镜头 5s 比单条 14s 更稳**：5s 短镜头运镜可控、人脸崩坏率低、出片快且重试成本低；长剧情建议拆 2 个 5s 镜头拼接。
