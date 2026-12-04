# Colab 远端 GPU 工作站通用运维与扩展规范

本手册沉淀跨项目复用 Google Colab Pro / AI Ultra GPU 算力的统一架构标准，避免每个游戏项目各自写一套零散脚本或踩重复的环境/计费坑。

---

## 1. 标准三段式架构（Notebook + 本地 CLI 契约）

所有部署在 Colab 上的开源大模型服务统一遵循以下契约：

```text
[Colab GPU Runtime]
  ├── Cell 1: GPU/RAM 巡检 + Google Drive 权重挂载 + uv 独立虚拟环境隔离 + cloudflared 安装
  ├── Cell 2: 引擎自检 / 权重预热（自动检测显存与算力架构，缓存损坏自动清理重试）
  └── Cell 3: FastAPI 异步队列服务 + Bearer Token 鉴权 + cloudflared Quick Tunnel + 空闲看门狗
        │
        ▼ HTTPS (https://<random>.trycloudflare.com)
[本机零依赖 Python CLI (urllib 标准库)]
  ├── --save-endpoint <URL> --token <TOKEN>  → 写入 ~/.config/<service>/endpoint.json (chmod 600)
  ├── --health                               → 探活 + 返回 GPU / 显存 / 已就绪引擎列表
  ├── POST /v1/jobs                          → 立即返回 job_id（避免 Cloudflare 100s 同步超时）
  ├── GET  /v1/jobs/{jid}                    → 轮询状态（内置 502/503/504/524 指数退避重试）
  ├── GET  /v1/jobs/{jid}/result|video       → 分块流式下载 + .part 临时文件原子替换
  └── --resume <job_id>                      → 本机断网或轮询超时后直接续接下载，不重算 GPU
```

### 为什么必须「异步任务 + 轮询」而不是同步 POST
- Cloudflare Quick Tunnel 对单次 HTTP 请求存在 **~100 秒超时（HTTP 524）**，视频生成或高分辨拆层动辄 60–600 秒。
- 异步队列 + 串行 `JOB_LOCK` 既能防止单卡并发 OOM，又能让本机在任意网络抖动后用 `--resume` 找回已算好的产物。

---

## 2. GPU 规格选型与省 CU 策略

| GPU 类型 | 显存 / 架构 | 适用工作负载 | 避坑要点 |
|---|---|---|---|
| **T4** | `14.6 GB` / Turing (`sm_75`) | BiRefNet、LivePortrait、轻量化拆层；See-Through 需启用 `fp16` MemEfficient SDPA 补丁 | 无原生 `bf16` Tensor Core、不支持 FlashAttention-2；任何默认 `bf16` 长序列注意力模型极易回退 $O(N^2)$ Math SDPA 爆显存 |
| **L4** | `22.0 GB` / Ada (`sm_89`) | **2D 美术全能甜点卡**：See-Through、BiRefNet 2048px、LivePortrait、Qwen-Image-Layered (4-bit)、UniRig | 支持 `bf16` + FlashAttention-2，CU 消耗远低于 A100，优先抢 L4 |
| **A100 40G** | `40 GB` / `83.5 GB` High-RAM (`sm_80`) | MiniMax-H3（混量化防 OOM）、Wan 2.2、高分辨多模态模型 | **必须勾选 High-RAM**；严禁 `pin_memory` 流式 offload（`use_stream=True`）导致 CPU 内存瞬间翻倍爆 83.5G |
| **A100 80G** | `80 GB` / `167 GB` High-RAM (`sm_80`) | MiniMax-H3 原生 BF16、大模型全精度微调/推理 | CU 消耗最高，务必开空闲自动断连看门狗 |

### 空闲防扣费看门狗（必须内置）
- 每次收到鉴权通过的 HTTP 请求、任务开始、任务结束均刷新 `LAST_ACTIVE = time.time()`。
- 后台线程每 20 秒检查：若无 `queued / processing` 任务且空闲超过 `IDLE_SHUTDOWN_MINUTES`（默认 **25 分钟**），自动执行 `from google.colab import runtime; runtime.unassign()` 释放实例，彻底杜绝忘关网页白扣 Google AI Ultra CU。

---

## 3. Colab 常见环境地雷（所有新模型通用）

1. **宿主 Python 3.13 轮子缺失**：
   - Colab 宿主已升级 Python 3.13，大量开源视觉仓库（`see-through`、`LivePortrait`、`UniRig`）依赖的 `onnxruntime` / `mediapipe` / 旧版 `torch` 尚无 3.13 预编译 wheel。
   - **标准解**：用 `uv venv /content/venvs/<engine> --python 3.12`（或 `3.10`）创建隔离虚拟环境，主进程只跑轻量的 FastAPI 网关，重模型一律由隔离 venv 子进程拉起并在退出后自然释放显存。
2. **`MPLBACKEND=module://matplotlib_inline.backend_inline` 污染子进程**：
   - Colab Jupyter 宿主会自动设置 `MPLBACKEND`，子进程若未安装 `matplotlib-inline`，一 `import matplotlib` 立刻 `ValueError` 崩溃。
   - **标准解**：在自检及所有 `subprocess.run(..., env=env)` 中强制 `env["MPLBACKEND"] = "Agg"`。
3. **Google Drive FUSE 缓存损坏**：
   - Colab 意外断连时，正在写入 Drive 的 `.safetensors` 文件可能未 flush 完整，下次加载直接报 `SafetensorError: header too large`。
   - **标准解**：权重加载捕获 `SafetensorError` 后自动 `shutil.rmtree` 对应模型缓存目录并用 `force_download=True` 重拉。
4. **单卡多模型互斥卸载**：
   - 宿主进程常驻小模型（如 BiRefNet 2.5GB）时，调度子进程大模型（See-Through / LivePortrait / Qwen）前必须先 `MODEL.to("cpu"); torch.cuda.empty_cache()`。
5. **本机代理访问隧道域名**：
   - 本机网络直连 Cloudflare 隧道偶发超时或 524 时，统一走本机 Clash 端口 `HTTPS_PROXY=http://127.0.0.1:7897`。
6. **Cloudflare Quick Tunnel `429: Tunnelstore request failed` 限流 & 重复运行端口冲突**：
   - Colab 共享出口 IP 偶发触发 `trycloudflare.com` 429 限流；Notebook 已内置 `cloudflared` 自动重试 + 无缝降级到 `ssh -R 80:127.0.0.1:<PORT> nokey@localhost.run`（产出 `https://*.lhr.life`，零账号零安装），并自动递增检测空闲端口防止同内核重跑 Step 3 导致旧 `uvicorn` 占用端口返回 `401 Invalid token`。

---

## 4. 向本技能扩展新模型清单（持续演进指南）

后续新增 Colab 开源模型（例如 **UniRig 3D 自动绑骨**、**SAM 2 交互分割**、**Depth/Normal 法线图生成**、**Wan 2.2 图生视频**）时，按以下清单演进，**不新增顶层 Skill**：

1. **隔离环境**：新增 `ensure_venv("<model>", "3.12" 或 "3.10")`，显式锁定 PyTorch CUDA wheel（`cu128/cu126/cu124` 依次回退）。
2. **明确显存基线**：实测 T4 / L4 / A100 实际峰值显存与耗时，写入对应 `references/*.md`。
3. **单资产真机闭环验证**：先用 1 个代表资产走完「Colab 推理 → 导入游戏引擎 → 真机/编辑器肉眼验收」，记录优缺点与退回条件，确认达到项目品质底线后再批量化。
4. **同步演进台账**：更新 `dev-skill/evolution/changelog.md` 与 `backlog.json`，执行 `python3 scripts/skillctl.py doctor` 确保全绿。
