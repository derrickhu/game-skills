# 轨道 C：Hunyuan3D-2 / 2mini + Blender 5.2.1 2D 转 3D 漫画资产管线（实机验证）

经 `mori-rosa`（《末日囤货狂》）9 件硬表面载具/炮塔（T1/T2/T3 三阶战车、双联机枪炮塔、加特林榴弹炮塔、押运金库车、废弃警车、废弃出租车、超频空投舱）全流程实产与 **Unity MCP Play Mode 双分辨率实机截图对比** 验证，已沉淀出稳定可复用的免费/低成本 AI 3D 工业化流程。

---

## 1. 为什么在 2D 漫画游戏里引入 AI 3D（实机结论：B1 完胜 B2）

在 2:1 等距俯视（`Euler(-30°, 0, 0)`）的 2D 美漫游戏中，对于需要 **360° 连续漂移旋转** 与 **独立炮塔索敌** 的核心主角载具，对比了两条技术路线（均由同一份 Hunyuan3D `.glb` 经本机 Blender 5.2.1 自动产出）：

| 对比维度 | B1：实时 3D FBX 进离屏 `512×512 4×MSAA` 2:1 舞台 + `MoriComicToon` 描边着色 | B2：Blender 预渲染 32 向（8×4）`2048×1024` 2D 转盘精灵表 |
|---|---|---|
| 实机清晰度（`1170×2532` Retina） | **极锐利**：每帧 `512×512 4×MSAA` 实时渲染，描边与铆钉细节不发虚 | 偏糊：单帧仅 `256×256`，放大至大尺寸战车后边缘显柔和 |
| 转向与手感表现 | **360° 无级漂移侧滑 + 真 3D 悬挂俯仰/侧倾 + 独立 360° 3D 炮塔后坐力** | 11.25° 离散跳帧，无法挂独立旋转炮塔 |
| 实机性能（Unity MCP 实测） | **46~51 DrawCalls，稳 60 FPS**；4,800 面无嵌图 FBX 仅 **~280 KB** | 53 DrawCalls，省掉 1 张 RT 但图集本身 1.8 MB |
| 画风融合度 | 与手绘 2D 建筑/押运金库车同屏 **肉眼几乎无法分辨 2D/3D 边界** | 纯 2D 纸片感，但低分辨率损质感 |

**落地建议**：
- **主角载具 & 可独立旋转武器炮塔** → 一律走 **B1 实时 3D FBX + 离屏 2:1 漫画舞台**（`4,000~5,000 tris` + 无嵌图 FBX + 侧边 `1024` ASTC 4×4 风格化贴图）。
- **静态多朝向街景车辆（废弃警车/出租车）** → 用同一份 `.glb` 在本机 Blender 5.2.1 离线渲染正交 2:1 多视角透明 PNG（保留统一左上光照，绝不用 `flipX` 镜像破坏光向）。

---

## 2. Colab 部署 5 大实测深坑与根治方案（已全部固化进 `notebooks/colab_hunyuan3d.ipynb`）

1. **`uv pip install -r requirements.txt` 暗升 `torch` 引发 `RuntimeError: operator torchvision::nms does not exist`**
   - **根因**：先装了 `torch==2.5.1 + torchvision==0.20.1`，随后依赖解析把 `torch` 升级到 2.10+ 而未动 `torchvision`。
   - **根治**：装完 PyTorch 后立即导出 `torch_constraints.txt` 并在后续所有 `uv pip install` 传 `-c torch_constraints.txt --extra-index-url ...`；安装完强制 `import torch, torchvision` 自检。
2. **`transformers 5.x` 破坏 DINOv2 权重键名（`Missing key(s): main_image_encoder.model.encoder.layer.39.mlp.weights_out.weight`）**
   - **根治**：在独立 Python 3.11 环境中强制锁定 `transformers==4.46.3 diffusers==0.31.0 huggingface-hub==0.30.2 accelerate==1.1.1`。
3. **Google Drive FUSE 缓存导致 `SafetensorError: Error while deserializing header: header too large`**
   - **根治**：**默认关闭 Drive 权重缓存**（`USE_GOOGLE_DRIVE_CACHE = False`），改存 Colab 本地 NVMe（`/content/hy3d_local_hf` 与 `/content/hy3d_local_models`）；Colab 拉取 HuggingFace 速度高达 ~500 MB/s（仅 ~10 秒），既快 10 倍又彻底杜绝 Drive FUSE 软链损坏。
4. **残留 `HF_HUB_ENABLE_HF_TRANSFER=1` 导致 `ValueError: 'hf_transfer' package is not available`**
   - **根治**：子进程环境显式 `env.pop("HF_HUB_ENABLE_HF_TRANSFER", None)`。
5. **T4 16GB / L4 22GB 显存隔离与 `Hunyuan3DPaintPipeline` 接口**
   - **根治**：Shape 与 Paint 拆分为**两个独立 Python 子进程**（阶段 1 几何完成立即退出进程归还 100% 显存 → 阶段 2 再加载贴图烘焙）；`Hunyuan3DPaintPipeline.from_pretrained("tencent/Hunyuan3D-2")` 不传多余 `subfolder` 参数；L4 22GB 上 `octree=320 / max_faces=28000` 单车约 3 分钟，`octree=256 / max_faces=18000` 约 2 分钟。

---

## 3. 本机 Blender 5.2.1 + Unity 集成 5 大必防深坑

1. **Blender 5.x 渲染引擎名**：已回调为 `BLENDER_EEVEE`（不再是 4.x 的 `BLENDER_EEVEE_NEXT`）。
2. **glTF 导入默认四元数旋转锁**：`bpy.ops.import_scene.gltf()` 导入的对象默认 `rotation_mode = 'QUATERNION'`，直接改 `obj.rotation_euler` 会静默失效导致 32 帧全同一角度！必须立刻强制 `obj.rotation_mode = 'XYZ'`。
3. **Blender Freestyle 墨线策略**：
   - 空场景新建 `linesets.new(...)` 时 `ls.linestyle` 为 `None`，必须先 `ls.linestyle = bpy.data.linestyles.new(...)`。
   - 对自带手绘漫画贴图的高模 AI 网格，**只开 `select_external_contour = True`**（外部大剪影墨线），关闭内部 `crease/contour`，防止细碎三角面把车顶/车身糊黑。
4. **FBX 瘦身与 Unity `isReadable` 红线**：
   - 导出 FBX 务必设 `embed_textures=False`（贴图走侧边 PNG），4,800 面战车可从 3.0 MB 压至 **~280 KB**。
   - Unity `AssetPostprocessor.OnPreprocessModel()` 必须对 `Resources/Models/*.fbx` 强制设 `mi.isReadable = true` 且 `materialImportMode = None`，否则运行时为 `Inverted-Hull` 漫画描边烘焙平滑平均法线到 `mesh.tangents` 会在微信小游戏真机抛出不可读异常（同时注意：切勿用 `mr.bounds` 世界包围盒归一化倾斜 30° 舞台下的模型，应使用 `mesh.bounds` 局部包围盒！）。
5. **朝向质检红线**：Hunyuan3D 单图生成默认大概率车头朝 `-Y`（需 `--yaw-offset 180` 对齐 Unity `+Z`），但偶发个别模型偏 90°（如 T3 需 `--yaw-offset 270`），务必先看 4 视角拼图核对朝向一致后再入游戏。
