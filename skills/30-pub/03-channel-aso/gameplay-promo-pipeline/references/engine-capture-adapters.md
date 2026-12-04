# Stage 1：分引擎实机 30fps 采集适配器指南

Stage 1 与后续渲染/剪辑/审计阶段完全解耦。无论你的游戏使用何种引擎，只要最终把实机素材输出成以下标准文件约定，即可无缝接入 Stage 2–4：

```text
<capture_dir>/
  ├── shots/                     # 静态高分辨率实机截图（PNG/JPG，用于封面/推广图/分享卡）
  │     ├── shot_battle.png
  │     └── shot_upgrade.png
  └── clips/                     # 连续流畅实机视频源（二选一，均要求 >= 30fps）
        ├── c1_core_0000.jpg ... # 方式 A：恒定 30fps 逐帧序列（推荐，零跳帧）
        └── c2_boss.mp4          # 方式 B：>=30fps 原生 MP4/MOV 实机录屏
```

---

## 适配器 A：Unity / 团结引擎（Tuanjie 2022.3 LTS）——零权限、零跳帧、不关 GUI 方案

### 为什么不推荐 macOS `screencapture -v`？
- 终端进程往往没有 macOS TCC「屏幕录制」权限，调用 `screencapture -v -l <wid>` 会直接报 `rc=1 这项操作无法完成`；
- 即使授权，窗口录屏仍受宿主机帧率抖动与缩放影响。

### 推荐方案：APFS 影子克隆 + `Time.captureFramerate = 30` 锁帧逐帧导出

1. **秒级克隆影子工程（绝对不动用户开着的 GUI 编辑器与原工程 Git 工作区）**：
   ```bash
   # macOS APFS 写时复制克隆，秒级完成且几乎不占额外磁盘空间
   rm -rf /tmp/<proj>_rec_shadow
   cp -cR <PROJECT_ROOT> /tmp/<proj>_rec_shadow
   rm -f /tmp/<proj>_rec_shadow/Temp/UnityLockfile /tmp/<proj>_rec_shadow/Library/*-lock
   ```
   *(若非 APFS 文件系统，改用 `rsync -a --exclude='.git' --exclude='Temp' <PROJECT_ROOT>/ /tmp/<proj>_rec_shadow/`)*

2. **仅在影子工程内**挂载一个极简录屏协程（命令行参数 `-promorecord -out <dir>` 触发）：
   ```csharp
   // 关键核心：Time.captureFramerate = 30 锁定物理/动画步进为精确 1/30 秒每帧，
   // 无论机器渲染一帧耗时 5ms 还是 80ms，导出的序列在 30fps 播放时永远 100% 丝滑零跳帧！
   IEnumerator RecordClip(string outDir, string prefix, int frameCount)
   {
       Directory.CreateDirectory(outDir);
       Time.captureFramerate = 30;
       yield return null; // 稳定一帧
       var tex = new Texture2D(Screen.width, Screen.height, TextureFormat.RGB24, false);
       try
       {
           for (int i = 0; i < frameCount; i++)
           {
               yield return new WaitForEndOfFrame();
               tex.ReadPixels(new Rect(0, 0, Screen.width, Screen.height), 0, 0, false);
               tex.Apply(false, false);
               File.WriteAllBytes(
                   Path.Combine(outDir, $"{prefix}_{i:D4}.jpg"),
                   ImageConversion.EncodeToJPG(tex, 93)
               );
           }
       }
       finally
       {
           UnityEngine.Object.Destroy(tex);
           Time.captureFramerate = 0;
       }
   }
   ```

3. **在影子工程构建独立桌面包并自动录屏**（需窗口图形上下文，如在沙箱中报 Metal/NullGfxDevice 崩溃，仅将该单条执行命令提权）：
   ```bash
   # 构建 Mac Standalone（示例，方法名按项目 Editor 工具替换）
   /Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie \
     -batchmode -nographics -quit \
     -projectPath /tmp/<proj>_rec_shadow \
     -executeMethod <YourNamespace.BuildMacMethod> \
     -logFile /tmp/<proj>_build.log

   # 运行桌面包以 720x1280（或 1080x1920）锁定 30fps 导出 3-4 段高光（每段 120-150 帧 = 4-5 秒）
   /tmp/<proj>_rec_shadow/Build/<AppName>.app/Contents/MacOS/<BinName> \
     -promorecord -out /tmp/<proj>_promo_frames \
     -screen-width 720 -screen-height 1280 -screen-fullscreen 0
   ```

4. **录完即可销毁影子目录**，原工程与 GUI 编辑器零改动。

---

## 适配器 B：PixiJS / TypeScript / Web 小游戏

1. 启动本地开发服（如 `npm run dev`）或打开构建产物预览页；
2. 推荐两种真 30fps 采集方式：
   - **方式 B1（确定性步进抓帧，最丝滑）**：通过 Playwright 打开目标视口（`720×1280` 或 `1280×720`），若游戏支持测试钩子按固定 `dt = 1000/30` 步进渲染并调用 `canvas.toDataURL('image/jpeg', 0.93)` 或 `page.screenshot()` 存为 `c1_%04d.jpg`；
   - **方式 B2（Canvas MediaRecorder 录屏）**：在浏览器注入 `canvas.captureStream(30)` + `MediaRecorder`（`video/webm;codecs=vp9`，比特率 `6Mbps`）录制 4–6 秒高光片段，直接作为 `video_file` 喂给 `compose_promo_video.py`（自动转码标准化为 30fps H.264）。

---

## 适配器 C：通用录屏输入（Godot / Cocos / Unreal / 真机录屏）

- 直接将真机录屏（iOS 屏幕录制 / Android `adb shell screenrecord` / OBS 30fps 或 60fps MP4）放入 `<capture_dir>/clips/`；
- 在 `video_manifest.json` 的每个 clip 中填写 `"video_file": "clips/raw.mp4", "start_sec": 12.5, "duration_sec": 4.2`，Stage 3 会自动精准截取、缩放裁切、统一 30fps 并叠加字幕与音轨。

---

## 选景黄金法则（保证高转化）

无论哪个引擎，建议只挑 **3–4 段最具代表性的 4 秒高光**（总净实机 14–16 秒）：
1. **核心操作瞬间（0–4s）**：一眼看懂「手怎么操作 + 反馈有多爽」（如二合升星、连消爆破、闪避反击）；
2. **满屏战斗高潮（4–8s）**：弹幕、技能特效、伤害数字最密集的一帧与片段；
3. **高压反转/Boss 战（8–12s）**：制造紧张情绪钩子；
4. **养成/抽卡/大收获（12–16s）**：展示内容厚度与多巴胺正反馈。
