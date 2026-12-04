# 2D 美术拆层 / 抠图 / 微动效四合一工作站实战与复盘手册

本手册沉淀 `colab_2d_studio.ipynb`（`See-Through` · `BiRefNet` · `LivePortrait` · `Qwen-Image-Layered`）在 Colab L4 / T4 上的全部真实部署踩坑修复，以及**最重要的实机美术验收复盘**，确保后续项目不走回头路。

---

## 1. 四大引擎部署踩坑与已固化修复（均已合入 `colab_2d_studio.ipynb`）

| 序号 | 真实报错现象 | 根因定位 | 固化解决方案 |
|---|---|---|---|
| **1** | See-Through / LivePortrait `uv pip install` 缺少 wheel 或 C++ 编译失败 | Colab 宿主已升级 **Python 3.13**，两仓库依赖尚未适配 3.13 | 用 `uv venv --python 3.12`（See-Through / Qwen）与 `--python 3.10`（LivePortrait）完全隔离 |
| **2** | See-Through 安装依赖报 `Distribution not found at: file:///content/common` | `requirements.txt` 含相对路径 `-e ./common`，把清理后的 req 放进 `/tmp` 执行会丢失相对基准目录 | 将 `.req_clean.txt` 写在 `SEETHROUGH_DIR` 内并传 `cwd=str(SEETHROUGH_DIR)` |
| **3** | See-Through 自检 `ValueError: Key backend: 'module://matplotlib_inline.backend_inline' is not a valid value` | Colab 宿主注入 `MPLBACKEND`，隔离 venv 内未装 `matplotlib-inline` | Cell 2 与所有子进程 `env` 强制设置 `MPLBACKEND=Agg` |
| **4** | BiRefNet 推理报 `Input type (float) and bias type (c10::Half) should be the same` | BiRefNet 权重在部分版本下为 fp16/bf16，而 `ToTensor()` 默认输出 fp32 | 输入张量显式对齐模型 dtype：`.to("cuda", dtype=next(BIREFNET_MODEL.parameters()).dtype)` |
| **5** | BiRefNet 加载报 `SafetensorError: Error while deserializing header: header too large` | 上次 Colab 断连时 Google Drive FUSE 缓存的 `model.safetensors` 写入不完整 | 捕获 `SafetensorError` 自动 `shutil.rmtree` Drive 对应缓存目录并 `force_download=True` 重拉 |
| **6** | **T4 (`sm_75`) 跑 See-Through 无论输入分辨率大小均报 `CUDA out of memory. Tried to allocate 19.84 GiB`** | See-Through 内部固定高分辨率 ~20 层 3D 注意力；T4 不支持 `bf16` FlashAttention-2 / MemEfficient SDPA，退化为 $O(N^2)$ Math 注意力 | 当 `cc_major < 8`（T4）时自动注入轻量 SDPA 包装器：长序列 `bf16/fp32` 临时转 `fp16` 走 Cutlass `mem_efficient_sdp`（显存从 19.84GB 降至 <0.5GB）再转回原 dtype，同时叠加 `--resolution 1024 --group_offload` |
| **7** | **L4 (`22GB VRAM`, `53GB RAM`) 跑 See-Through 在 `marigold 4/4` 结束后 `HTTP 530`；或切 `inference_psd_quantized.py` 报 `bitsandbytes: CUBLAS_STATUS_NOT_INITIALIZED`** | 真正导致 L4 崩溃的**不是 See-Through 本身**（已实证 `[ST] psd saved to .../input_rgb.psd` 100% 完成！），而是后续在 Colab 宿主进程里用 `psd-tools` 解包 23 层大图触发内存峰刺重启内核；且 `bitsandbytes 4-bit` 在 Colab CUDA 13.0 下存在 cuBLAS 兼容 Bug；另 `st_out/` 会同时产出 `input_rgb.psd` 与 `input_rgb_depth.psd`，按修改时间易误选 `_depth.psd` | ① L4 直接用纯 PyTorch `bf16` 的 `inference_psd.py --resolution 1024`（3.2–3.8s/it，全程仅约 11 分钟）；② Colab **严禁在远端解包 PSD**，过滤排除 `*_depth.psd` 后直接回传原始彩色 `.psd`（~5MB），由本机 `studio_2d.py` 1 秒完成 `psd-tools` 解包与预览图生成；③ 节流 `tqdm` 日志防浏览器刷屏卡顿 |

---

## 2. 实机美术验收血泪复盘（极其重要！）

在 `game2D_duanju` 中，我们曾用 L4 跑通全 9 位男主与全 9 套女主的 LivePortrait 动态图集，并结合 PixiJS `SimplePlane` 柔体网格做了首页互动动作，**最终用户真机验收反馈「效果非常不好」并全部回退至原版高清立绘**。核心教训永久固化如下：

### 教训 A：LivePortrait + 局部贴头图集在风格化 2D 立绘上的硬伤
1. **单帧截图好看 ≠ 实机动态高级**：
   - 在 `1:1` 静态抽帧拼图里，LivePortrait 的眨眼和微笑看似清晰无接缝；但在游戏 60fps 连续播放时，**写实人脸微表情算法驱动二次元/2.5D 精绘立绘**容易产生「恐怖谷/塑料感/五官轻微扭曲」，反而破坏原画本身的冷艳高级质感。
2. **二次驱动会严重衰减眨眼幅度**：
   - 若用「已驱动过的卡通视频」再去驱动其他角色，眨眼幅度会折损约 50%（只剩半睁眼）；必须始终由真人预设（如 `d1.pkl`、`d14.mp4`、`d0.mp4`）直驱。
3. **长发/局部贴片与全局网格的违和感**：
   - 在没有真实分层骨骼的整张立绘上，用 `SimplePlane` 做整体摇曳和裙摆波浪，在强线条/高对比度立绘上容易呈现「果冻变形感」，不如静止高清原画 + 极克制像素级原位眨眼（`v17` 方案）耐看。

### 教训 B：现有多姿态整图立绘无法直接做「纸娃娃换装」
- 对苏晚 9 套服装做真实交叉拼接测试后证实：
  - 前 3 套为垂手站立，其余包含插兜、举折扇遮肩、披肩大衣、叉腰大拖尾（画布宽 `348px` ~ `756px` 差异巨大）；
  - 长发垂覆肩胸与盘发混杂，且跨批次立绘（`v10` 冷白光 vs `v13` 暖象牙光）肤色不统一。
- **工程结论**：要做真正高质量的纸娃娃换装，**必须**从源头建立「统一锁定姿势的素体 + 像素级对齐的分层衣物」；在现有整图立绘上，最多只适合叠加不切躯干的**独立配饰层**（皇冠、发饰、耳饰、光环）。

### 教训 C：铁律——「1 角色真机验收过关 → 再批量铺开」
- 未来任何角色动态升级（包括下一步的 **See-Through 拆件绑骨骼**），**绝对禁止**在未让用户于真实游戏运行画面（微信开发者工具 / Unity 编辑器）肉眼确认 1 个标杆角色前，就批量跑全角色并改动全仓代码！

---

## 3. 实测验证结果与演进路线：See-Through 自动拆件 → 真·骨骼绑定

已在 `game2D_duanju` 女主 `v10_suwan_tee.png` 上跑通完整 See-Through 拆层并完成 4 姿态旋转绑骨实测（`1024×1024` 16 层彩色 PSD，`5.03 MB`）：

1. **拆件质量实证（超出预期，达到准 Live2D 拆件水准）**：
   - 自动拆出 16 个语义部件并完成遮挡补全：`back hair`、`footwear`、`handwear`（双臂+短袖，按中心 X 一刀拆分左右臂）、`legwear`（牛仔裤+光脚）、`neck`（完整圆柱颈部承托）、`topwear`（无臂上衣+围裙，**背后被长发与双臂遮挡的区域 100% 无孔补全**）、`ears`、`face`（纯净无五官底脸）、`nose`、`mouth`、`headwear`（星形发夹）、`front hair`（独立垂肩长刘海）、`eyebrow`、`eyelash`、`eyewhite`、`irides`（完整 3 层眼部结构）。
   - **实测旋转验证**：肩部外摆手臂 `-26°/+14°`、头部歪头 `±6.5°`、前后发分层甩动、眼球独立平移时，**上衣、围裙、颈部零破洞、零双层重影**。
2. **必须处理的 3 个小瑕疵与落地配方（混合高精绑骨法）**：
   - **Z 序修正**：Marigold 偶发把 `footwear` 排在 `legwear` 下方导致露脚趾，导入引擎/Spine 时强制将 `footwear` 置顶于 `legwear` 之上即可。
   - **脸部高清保真（核心技巧）**：全身跑 `--resolution 1024` 时面部仅占约 `76×93px` 会比 `1335px` 原画略柔和，且细耳环易丢失。**最佳实践**：躯干/双臂/前后发/衣裙/鞋直接用 See-Through 遮挡补全层，**头部人脸底图与五官优先叠加原画 1335px 高清裁剪（或单独再跑一次半身特写 See-Through）**，即可兼得「100% 原画精致颜 + 100% 无破洞骨骼动作」！
   - **领口接缝修边**：`topwear` 上缘偶带一小块肤色羽化阴影，导入 Spine/Live2D 前把 `topwear` 领口内侧肤色像素抠透并让 `neck` 层垫底即可完全隐形。
   - **肘部弯曲动作**：`handwear` 默认整臂一体，要做挥手/叉腰/端盘等大动作，将此 16 层 PSD 直接拖入 **Spine 2D / Live2D Cubism** 给双臂建 2 节网格权重（约 5 分钟），比在 PixiJS 里手写纯刚体旋转自然一个量级。
3. **3D 游戏并行路线（待演进）**：对于 Unity 3D 角色模型，后续可在同体系下扩展 **`UniRig`**（Colab L4/A100 自动生成骨骼与蒙皮权重导出 FBX/GLB），统一沉淀到本技能 `notebooks/` 与 `references/`。
