---
name: game-anim-pipeline
description: 用视频生成给游戏角色做逐帧循环动画（走路、飞行等），抽帧对齐到游戏现有帧，在本地展示台做新旧对比并一键导入游戏。Use when the user asks to make or redo character walk/fly/move animation frames, says 走路帧、飞行帧、帧动画、动作循环、重做走路、处理展示台队列, or wants to preview/import character animation frames for code_2 or other games in dk_proj.
---

# 游戏角色帧动画管线（视频抽帧）

管线代码在 `/Users/huyi/dk_proj/game_art_pipeline`（下文简称 `PIPE`）。原理：用角色在游戏里的第 0 帧做图生视频，让角色原地做动作，再自动找出一个动作周期、抠图、抽 N 帧，并按现有帧的身高和脚底对齐。

## 关键路径

| 用途 | 路径 |
|---|---|
| 展示台服务 | `PIPE/studio/server.py`，地址 http://127.0.0.1:8765 |
| 批量步骤脚本 | `PIPE/pipeline/walk_batch.py`（prep / extract / done） |
| 抽帧脚本 | `PIPE/pipeline/video_cycle.py` |
| 产出 | `PIPE/output/<游戏>/<角色>/<动作>/<角色>_<动作>_<N>.png`，另有 `contact.png` 联系表 |
| 批量队列 | `PIPE/requests.json` |
| code_2 帧目录 | `code_2/Assets/ArtCdn`（逐帧图走 CDN 图包按需加载；立绘 `<角色>.png` 仍在 `Assets/Resources/Art`。`ArtImporter` 会自动按 Sprite 导入，只需拷 PNG） |

## 生成流程（每个角色）

```
- [ ] 1. prep：生成白底参考图，拿到提示词
- [ ] 2. GenerateVideo：一个一个提交，不要并发
- [ ] 3. extract：抽帧
- [ ] 4. 看 contact.png 检查质量，不行就重生成
- [ ] 5. 告诉用户去展示台看红点、点导入
```

**1. prep**

```bash
cd /Users/huyi/dk_proj/game_art_pipeline
python3 pipeline/walk_batch.py prep <角色>      # 例如 en_soldier
```

输出 `output/code_2/<角色>/source/ref_white.png` 和提示词。外观描述在 `walk_batch.py` 的 `WHO` 字典里；新角色先补一条，描述越具体，生成越稳。飞行单位（`is_fly`）自动用扇翅提示词。骑兵等特殊步态单独写提示词，不要套"knees lift"这种针对人的描述。

**2. GenerateVideo**（Cursor 内置工具，经 `cursor` 命名空间调用）

- `image_path` = 上一步的 `ref_white.png`
- `duration` 4，`aspect_ratio` "1:1"
- **不要传 `last_frame_path`**：传了大概率报服务端内部错误。循环靠抽帧时找周期，不依赖首尾帧相同。
- **一次只提交一个**：并发提交十几个几乎全部失败。报 internal error 就隔一会儿单独重试。

**3. extract**

```bash
python3 pipeline/walk_batch.py extract <角色> <视频路径>
```

视频会移到 `output/.../video/`，帧写进 `output/<游戏>/<角色>/walk/`，飞行单位写进 `fly/`。打印的"周期 N 帧"正常在 20～45 帧之间（24fps，约 1～2 秒一个循环）。

**4. 质检**：读 `contact.png`。出现下面任一情况就重生成：身体明显转向侧面、武器或装备丢失、周期只有 10 几帧（可能只抽到半个循环）、尺寸忽大忽小。

**5. 交给用户**：新帧在展示台亮红点。用户点顶栏「一键导入到游戏」，或单个角色页的「导入这个角色到游戏」，帧就会拷进游戏。红点只表示"有新帧没进游戏"，不是审核标注，不要让用户逐个确认。

## 处理展示台队列

用户说"处理展示台队列"时，读 `PIPE/requests.json` 里 `status` 为"待处理"的条目：

- `action`: `walk`（生成走路或飞行循环）、`redo`（按 `note` 重做）、`new_anim`（新增动作，按 `note` 理解）
- `assets`: 角色列表；`note`: 用户写的要求，要体现到提示词里（如"步子迈大一点"）

每个角色按上面的生成流程跑完后，标记完成：

```bash
python3 pipeline/walk_batch.py done <请求id> "<结果说明>"
```

## 展示台

没在跑就后台启动（`block_until_ms: 0`），不要用 nohup，命令结束时会被一起杀掉：

```bash
cd /Users/huyi/dk_proj/game_art_pipeline && python3 studio/server.py
```

重启前先 `lsof -ti tcp:8765 | xargs kill`。旧进程退出码 143 是正常的。

页面：总览、单个角色（上排游戏现在 / 下排新生成，按动作对齐）、走路对比。游戏配置在 `server.py` 的 `GAMES`。

## 游戏侧约定（code_2）

- 资源名：`<角色>_walk_0..7.png` 是走路，`<角色>_fly_0..7.png` 是飞行，画布与 `<角色>_0.png` 相同。
- 读取：`Art.WalkFrames` / `Art.FlyFrames`（`Art.Clip(name, act)`）。
- `BattleView.EnemyView.Tick`：有走路帧时按实际移动距离切帧（一个循环两步），并关掉腿部形变；飞行时 10 帧/秒循环；攻击仍用 `_2`（蓄力）和 `_3`（出手）帧。
- 没有新帧的角色行为不变，可以一个一个导入。
- 改了游戏代码后编译检查：`/Applications/Tuanjie/Tuanjie.app/Contents/MacOS/Tuanjie -batchmode -nographics -quit -projectPath /Users/huyi/dk_proj/code_2 -logFile /tmp/c2.log`，然后在日志里搜 `error CS`。如果报"another Tuanjie instance is running"，说明用户开着编辑器，让用户切回编辑器编译即可。

## 扩展到新动作或新游戏

- **新的循环动作**（跑、游泳等）：在 `walk_batch.py` 加提示词和动作名，`extract` 输出到 `output/<游戏>/<角色>/<动作>/`。展示台和导入会自动识别：任何 `<角色>_<动作>_N.png` 都算新帧，导入时拷贝同名文件。动作名要加进 `server.py` 的 `ACTION_WORDS`，游戏侧用 `Art.Clip(name, "<动作>")` 读取。
- **非循环动作**（攻击、受击、倒下）：现有抽帧按周期取，不适用，需要另写"按关键姿势挑帧"的规则，动手前先和用户确认。
- **新游戏**：在 `server.py` 的 `GAMES` 和 `walk_batch.py` 的 `GAMES` 里加帧目录。一键导入目前只放行 `preset == "code_2"`，新游戏要确认它的帧格式和读取代码后再放开。

## 已知限制

- 视频是 480p，768 画布的大角色放大后会稍糊。
- 每个角色多 8 张帧图，会增加小游戏包体，批量导入前提醒用户留意包大小。
- 视频只能由 Agent 在对话里调用生成，没有脚本能直接调用的接口。
