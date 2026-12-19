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
6. **Colab 新版镜像贴图插件编译遇阻（`kernels` 孤儿包毒害 `setuptools` + CUDA 13.0 版本校验 + `.ipynb` 内联 `-c` 换行转义）**
   - **根因**：`Hunyuan3D-2/requirements.txt` 会拖入新版 HuggingFace `kernels` 包；随后降级 `huggingface-hub==0.30.2` 后 `kernels` 仍残留在 `site-packages` 中并注册了 `setuptools` 入口插件，导致每次 `setup.py install` 均在导入阶段报 `ModuleNotFoundError: No module named 'huggingface_hub.dataclasses'` 并静默降级为纯白模（`texture_ready: false`）。此外 Colab 升级至 CUDA 13.0 后 `torch 2.5.1 (cu124)` 的 `_check_cuda_version` 会拦截 `custom_rasterizer` 编译。
   - **根治**：装完核心锁版本包后立刻 `uv pip uninstall kernels`；编译 `custom_rasterizer` / `differentiable_renderer` 时优先探测 `/usr/local/cuda-12*`，并注入 `ce._check_cuda_version = lambda *a, **k: None` + `TORCH_CUDA_ARCH_LIST="7.5;8.0;8.6;8.9"`；所有 `.ipynb` 内的 `python -c` 短脚本严禁使用 `\n`（改用多条 `print(...)` 防 JSON→Python 二次展开截断），且客户端批量拉模前必须断言 `/v1/health` 返回 `"texture_ready": true`。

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

---

## 4. AI 3D 载具自动拆轮、独立转向滚转与 360° 零悬浮贴地投影（实机验证）

Hunyuan3D 产出的战车默认是**单块融合网格（轮胎与车体焊死）**，直接入游会出现“轮子不转 + 2D 固定椭圆影错位导致悬浮感”。经 `mori-rosa` 三阶战车（T1/T2/T3）实机验证的工业化根治方案（参考脚本 `scripts/rig_truck_wheels.py`）：

1. **Blender 5.2.1 D 形轮拱布尔挖空 + 外侧碎壳清理**：
   - 切勿用过宽圆柱或双几何自交体切轮拱（易误伤保险杠/格栅或产生非流形伪影）；应构造**单个无自交 D 形截面体**（上半平滑圆拱 + 下半向下敞口切槽至 `z = -0.18`），且严格把内侧 X 边界锁在车架大梁之外（`|x| >= inner_x`，如 `0.335~0.355`），仅向外侧延伸切净旧融合胎。
   - 布尔采用 `solver = "EXACT"`，完成后用 `bmesh` 连通分量遍历仅剔除 `< 120` 面且质心位于轮拱外侧（`|cx| > 0.34, cz < wr * 1.15`）的浮空轮胎碎壳，100% 保留前防撞铲与排气管。
2. **高转速辨识度 3D 漫画越野轮（顶点色保留）**：
   - 为每个轮位生成独立子件 `Wheel_FL / Wheel_FR / Wheel_RL / Wheel_RR`（半履带车型保留后履带，在后驱轮位装独立旋转驱动轮毂盖），包含 **12 枚真实 3D 越野胎块 + 凹面轮毂 + 5 颗螺栓（其中 1 颗涂亮黄防滑标记色）**，颜色写入顶点色层 `Col`。
   - Unity 运行时为 `Wheel_*` 烘焙 `Inverted-Hull` 平滑描边法线时，**必须保留原 `mesh.colors32` 的 RGB 仅覆写 Alpha 描边权重**，并配用 `Texture2D.whiteTexture` 的 `MoriComicToon` 材质。
3. **多子件 FBX 坐标陷阱（`bake_space_transform=False` 必防 180° 反转）**：
   - 为保留每个 `Wheel_*` 的局部原点在精确轮轴心，FBX 导出必须设 `bake_space_transform=False`；但在此模式下 Blender `(X, Y, Z)` 导入 Unity 会映射为 `(-X, Z, -Y)`——若车头在 Blender 朝 `+Y`，进 Unity 会整车倒退 180° 且炮塔悬到引擎盖前！
   - **根治**：在 `export_scene.fbx` 前统一对 `Body` 网格与所有 `Wheel_*` 的 `(x, y)` 与 `rotation_euler[2]` 绕世界 Z 轴旋转 180°，导入 Unity 后即可精确满足 `Wheel_FL = (-X, +Y, +Z)`、`Body` 正面向 `+Z`！
4. **Unity 轮体分离挂载与局部空间包围盒归一化**：
   - 严禁仅靠子网 raw `mesh.bounds` 归一化带 `-90° X` 子件旋转的多子件 FBX；必须将各子网 8 个角点经 `inst.InverseTransformPoint(mf.TransformPoint(corner))` 统一投影回根局部空间求总包围盒。
   - 缩放定位完成后，将 `Wheel_FL/FR/RL/RR` 从弹簧悬挂体 `_suspBody` 剥离，挂到 `_yawRoot` 下的轴对齐 `SteerPivot`（绕 `+Y` 前轮转向 ±34°）与 `SpinPivot`（绕 `+X` 正向滚动，再 `wTr.SetParent(spinPivot, worldPositionStays: true)`）：实现**车体随加减速/弯道/路沿颠簸侧倾回弹，四轮始终死死贴地滚转转向**！
5. **离屏 RT 内置 360° 锁定 3D 贴地投影 + 四轮 Contact AO（根治悬浮感）**：
   - 彻底弃用固定角度的 2D 软椭圆阴影；直接在离屏 `_rigCam` 舞台绘制三层水平阴影面片（使用 `Sprites/Default`，`renderQueue = 2990~2995`，`ZTest LEqual` 让不透明轮胎自动遮挡投影，且天然输出预乘 Alpha 与 `MoriPremulQuad` 零黑边无缝合成）：
     - `_isoStage` 下沿太阳光方向偏斜 `(+0.22, -0.025, -0.20)` 并随 `_currentYawDeg` 同步旋转的 **360° 车体斜投矩形影（alpha 0.68）**；
     - `_yawRoot` 正下方 `Y = -0.015` 的 **车底深暗 AO（alpha 0.80）**；
     - 四轮轴心正底 `Y = -0.008` 的 **4 枚超暗轮胎接触阴影（alpha 0.88，前两轮随转向角同步微偏）**。

---

## 5. AI 3D 人形怪/角色自动绑骨与 8 向多动作赛璐璐图集管线（大群同屏 60FPS 实机验证）

当 2D 割草/动作游戏同屏需要 **60~100 只怪物** 与 3D 载具/场景完全统一画风与立体光影，又不愿承受 100 个实时 SkinnedMesh 的移动端 WebGL 开销时，采用 **「A-Pose 概念图 → BiRefNet 透明抠图 → Hunyuan3D-2 带贴图 GLB → 本机 Blender 5.2.1 自动绑骨烘焙 2048×2048（8 向×12 帧）漫画精灵图集」**（参考脚本 `scripts/bake_humanoid_8dir_atlas.py`，已于 `mori-rosa` 5 大丧尸兵种 + Boss 实机验证，85 只同屏仅 **93~96 DrawCalls**）：

1. **输入稿铁律（决定 3D 建模与绑骨成功率 95% 以上）**：
   - 必须使用**严格正面、左右对称的 A-Pose 全身图**（双臂外展 40°~45°、双腿明显分叉、腋下与裆部留出清晰白缝），经 `rembg` **`birefnet-general`** 抠为 1024×1024 透明 PNG。
   - **Boss/精英武器严禁画在 2D 概念图手里**（AI 3D 会把武器与手臂粘连畸变）；让角色空手握拳建模，在 Blender 中将硬表面 3D 武器（如工字钢巨锤）作为独立刚体挂接到 `Hand.R` 骨骼，挥砸棱角锋利且绝不形变！
2. **17 骨人形骨架拟合 + 角色空间骨骼方向求解（彻底消灭反向弯膝与斜臂乱飞）**：
   - 按顶点高度切片自动测量肩宽、腕高与胯宽拟合 17 根人形骨；优先 `ARMATURE_AUTO` 热权重蒙皮（A-Pose 洁净网格实测 5/5 一次成功），失败自动回退「分肢隔离胶囊平滑权重」。
   - **严禁对斜向 A-Pose 手臂直接写死骨骼局部 Euler 角**（不同 AI 模型外展角不同必致手肘/膝盖反折）；统一在角色空间（`+X` 右 / `+Y` 前 / `+Z` 上）通过 `aim_bone_char_dir` 用四元数最短弧把骨骼直接指向目标解剖方向，实现 100% 跨模型稳定的屈膝迈步、低重心前倾狂奔、过顶砸锤与空中大字翻滚。
3. **双层漫画墨线（比 Freestyle 快 5 倍且 100% 免疫 AI 非流形网格）**：
   - 在骨架修改器之后叠加 **3D Inverted-Hull Solidify**（`offset=1.0`, `use_flip_normals=True`, `use_backface_culling=True`）提供手臂/头胸交叠处的立体内墨线；
   - 再对单帧 RGBA 叠加 **1.8~2.0px 抗锯齿外部描边**，保证 8 个方向轮廓绝对不断线（5 兵种 × 96 帧 = 480 帧在 M 系 Mac 上总烘焙仅 ~1 分 40 秒）。
4. **2048×2048 POT 黄金打包与零漂移脚底锚点**：
   - **绝不 `flipX` 镜像**（会反转左上主光方向）；原生渲染 8 个真实方向 × 12 帧（`6f 步态 + 4f 攻击/蓄力重砸 + 1f 受击后仰 + 1f 撞飞滞空翻滚` = 96 帧），排入 `10×10` 网格 @ `204×204px`（96% 空间利用率，精确 2 次幂 `ASTC_4x4` 友好）。
   - Unity 端按 Blender 30° 俯视正交相机精确推导脚底锚点 `pivotY = 0.5 - (0.48 * cos(30°)) / orthoPad` 与统一像素密度 `ppu = (cellSize * cos(30°) / orthoPad) / targetWorldHeight`，并配合 `seedIdx` 生成 ±6% 体型微差 + 3 组自然冷暖色偏消灭尸群克隆感；同时**务必先跑 20 秒 `--fast-preview` 4 向拼图**验明朝向与武器不裁边，再全量烘焙。

---

## 6. 3D 黏土人纸娃娃「手指断开 / 袖口与手臂断层」根治铁律（`game2D_cat` v1.0.20 真机验收）

真机特写反馈「手指和手臂-袖子连接处断开、不流畅」，在 Mode B（3D 直渲 + Inverted-Hull 外描边）下被放大成肉眼可见的描边断点。根因与固化做法：

1. **拇指禁止 `extrude_face_region` 二次挤出**：挤出会产生 5 价星点与 V 形凹折，Subsurf 后像吊在掌缘的小肉瘤，描边在拇指根部断开。改为在掌部 2~3 个截面环上用宽基余弦幂次凸弧（`max(0, cos(Δθ·1.15))^2.4`）径向鼓出拇指，整只手保持纯四边面单管放样 + Catmull-Clark L2，手部 `non_manifold = 0`，外描边是一条完整曲线。
2. **上臂/下臂分件切面必须深藏袖内，且垂直于手臂轴线**：旧版用 `|x| = 0.236` 竖直平面切分，正好落在袖口下沿外侧，袖口下方露出切缝和描边台阶。改为沿手臂贝塞尔轴线 `t≈0.42` 的法平面切分（离所有袖口内侧 ≥ 5cm），无袖裙裸臂两段也共用同一 `UVMap` 和同一肤色 UV 点，避免出现色阶或接缝线。
3. **袖身和袖口必须是一根焊接单管**：袖身、白色袖口分成两个 `_add_revolved_tube` 时首尾环是重复顶点，Subsurf 会把它们拉开，形成锯齿缺口和裂缝。改为一套顶点环连续建面，袖身和袖口只在 UV/顶点色上区分；袖口做「外沿 → 圆润卷边弧顶 → 内壁 → 深入袖筒」的双层卷边，任何仰视、侧视角度都看不到纸片薄边。
4. **袖管与手臂必须共用同一条轴线和逐环 Frenet 截面**：袖子用恒定斜轴，手臂用贝塞尔曲线，两者偏心后袖口会歪向一侧、贴臂一侧穿模。统一成同一条二次贝塞尔（`p0/p1/p2` 常量共享），每个截面环按局部切线构建；袖口外径与手臂半径保持 13~16mm 间隙。
5. **素体手臂与所有有袖裙的肩-臂权重曲线必须逐数值一致**：例如统一为 `|x| ∈ [0.115, 0.190]` 内 `Chest → UpperArm` smoothstep，`|x| ≥ 0.190` 时 `100% UpperArm`。权重不一致时（例如袖口 70%、手臂 100%），呼吸、招手动作中袖口会和手臂错位分离。AI 生成的混元裙子重新蒙皮时也要套同一条曲线。
6. **交付前用 Blender 模拟描边做特写 QA**：把裙子、头的 Armature 重定向到同一 HeroRig，摆待机臂姿，加 `Solidify(offset=1, flip_normals, material_offset)` + 背面剔除深可可色材质，模拟 Unity Inverted-Hull，以 250% 正交特写渲染双手、双袖口和 3/4 仰视，用 `read_file` 肉眼验收后再交 Unity MCP 复测。

## 7. AI 生成发型头「脸小、脸丑、不像同一个人」根治：锁定金标准脸面板嫁接（`game2D_cat` Wave-2 10 头实测）

用户反馈 Hunyuan3D 逐张生成的 10 个发型头「又小又丑，都不是一个人」：每次生成的五官、脸型都在漂移，头颅比金标准矮（头顶 1.37 对金标准 1.50）。解决办法是**只从 AI 网格里取头发，脸统一用金标准**（`Tools/ai3d/graft_heads_faceplate.py`）：

1. **Part A 双封闭水密架构（严禁切开开放脸片 + 独立颅骨球！）**：早期把金标准头在 `Z=1.18` 切开成开放脸片并套独立颅骨球时，Unity Mode B `Cull Front` Inverted-Hull 描边 Pass 会在开放切口处外扩出黑色横条、且独立颅骨球下沿（或法线反向）会直接渲染成「额头黑杠 + 下巴黑月牙」。正确做法是**0 删除、双封闭水密**：
   - **水密底头**：完整保留金标准头全部三角面（如 `hair_apricot.fbx` 5400 面，仅藏在领口内的 36 边颈口），将眼/眉/颊/嘴/下巴/颈口 100% 冻结不动，仅把金标准原刘海/侧马尾/发夹平滑向内收进紧凑秃顶穹顶（底面高出下巴 ≥ 6cm），并对 `Z=1.115~1.24` 额头原刘海折痕做 10 次 Laplacian 熨平；正面半球无损投影采样原版 `face_tile`（额头淡阴影向上渐溶为纯净瓷肌），后半球映射可染发色。
   - **水密发套**：同样 0 删除保留 AI 发型壳全部 6000 面；原本要删掉的 AI 脸/眼/嘴/颈三角面改为向内缩进底头颅腔核心（高出下巴 ≥ 10cm、退到脸后 ≥ 20cm、颈后 `Y≥+0.045`），并将这些内缩面 UV 统一改涂可染发色，导出前逐壳调用 `bmesh.ops.recalc_face_normals` 确保法线全部朝外。这样从正面/3/4/仰视绝不会透过镂空看到背面，彻底消灭 `Cull Front` 描边黑斑与下巴黑洞。
2. **Part B 头发壳按颅骨地标非均匀缩放**：只量头发色头皮的宽度、头顶高度、后脑深度，不量马尾、发髻、蝴蝶结、皇冠。以 `(0, 前额 Y, 眼高)` 为锚点缩放，钳制在 0.95~1.40。这样头只会放大到金标准体量，不会被缩小。
3. **「金标准可见皮肤窗口 + 眼瞳孤岛吸收」决定内缩还是重涂**：从正面射线投射金标准头，第一次命中是皮肤的格子记为 window（4mm 网格，膨胀 1 格），并对中分高额区补充额头窗口：
   - AI 头的皮肤、非头发面、**以及中央眼嘴核心区（必须无条件纳进内缩，且对未内缩连通分量 `<80` 面的孤岛强制吸收，防止低亮度深棕瞳孔被误判为头发而浮在眼球上！）**全部内缩进颅腔。
   - **在 window 外**（侧脸颊、耳朵、被金标准头发盖住的区域）**保留外层几何，把贴图重涂成邻域头发色并设 Alpha=1**。
4. **皮肤判定靠饱和度，不靠 Alpha**：Hunyuan 软发丝遮罩会把侧脸皮肤标成 Alpha=1 的「头发」。橙发饱和度约 0.45，烘焙皮肤是高亮、低饱和、暖色（约 0.21，且 G>B）。判定式为 `lum>0.66 & 0.10<sat<0.33 & R≥G & G-B>0.02 & R-B>0.10`，可以自然排除白色/粉色饰品；每个面取质心加 3 个内缩角点共 4 次采样，至少 2 票才算皮肤。头顶（眼高 +0.16 以上）的 UV 岛不重涂，用来保护奶油色花环、发箍等饰品（但下刘海 `Z < 眼高 + 0.13` 仍允许修补零星苍白杂点）。
5. **「假发帽」**：脸面板 tile 里 window（扩展至 `Z ≤ 眼高 + 0.195` 以覆盖中分高额头，加约 12mm 余量）以外的所有 texel，以及后脑色块，都涂成头发中值色 ×0.93，并设 Alpha=1，成为可染色的头发。真头发面（4 次采样中至少 3 票是可染色头发）UV 岛内的低 Alpha、肤色、高亮低饱和（lum>0.76 & sat<0.24）杂点，全部重涂成邻域发色。
6. **QA（含 Unity Mode B 背面射线门禁）**：除 Blender 正面/3/4 渲染外，**必须在 Blender 导出时用 `+0°` 与 `+4.5°` 实机俯角正面射线统计 `front_backfaces`**（`dot(face_normal, ray_dir) > 0.05`，防 Blender EEVEE 默认关闭背面剔除掩盖 Unity `Cull Front` 描边黑块），并**必须经 Unity MCP 实机 Mode B 截图逐头验真**（正面 + 3/4 视角 + 闭眼/笑眼 `UVFaceExpr` 表情）。
