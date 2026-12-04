# 2-Bone Analytical IK & Foot-Lock 参考实现

## 1. 解析两段式 IK（余弦定理，零迭代开销）

适用于 Unity C# 与 TypeScript/PixiJS，每帧每条肢体仅需 1 次 `Sqrt` + 1 次 `Atan2`：

```csharp
/// <summary>
/// bendSign = +1：角色朝右时膝盖向 +X 前方弯曲；
/// bendSign = -1：手臂自然屈肘向后下方弯折。
/// </summary>
static void SolveTwoBoneIK(
    Vector2 rootPos, Vector2 targetPos,
    float l1, float l2, float bendSign,
    out Vector2 midPos, out Vector2 endPos, out float stretchScale)
{
    Vector2 delta = targetPos - rootPos;
    float dist = delta.magnitude;
    if (dist < 0.001f) { delta = new Vector2(0f, -0.001f); dist = 0.001f; }
    Vector2 dir = delta / dist;
    float minDist = Mathf.Abs(l1 - l2) + 0.02f;
    float maxDist = (l1 + l2) * 0.996f;

    if (dist > maxDist)
    {
        // 大箭步/极限甩直时允许最多 12% 柔顺伸展，绝不脱节留空
        stretchScale = Mathf.Clamp(dist / (l1 + l2), 1f, 1.12f);
        float sl1 = l1 * stretchScale, sl2 = l2 * stretchScale;
        float clamped = Mathf.Min(dist, (sl1 + sl2) * 0.998f);
        midPos = rootPos + dir * (clamped * (sl1 / (sl1 + sl2)));
        endPos = rootPos + dir * clamped;
        return;
    }

    stretchScale = 1f;
    float d = Mathf.Max(minDist, dist);
    float cosA = Mathf.Clamp((l1 * l1 + d * d - l2 * l2) / (2f * l1 * d), -1f, 1f);
    float sinA = Mathf.Sqrt(Mathf.Max(0f, 1f - cosA * cosA));
    Vector2 perp = new Vector2(-dir.y, dir.x) * bendSign;
    midPos = rootPos + dir * (l1 * cosA) + perp * (l1 * sinA);
    endPos = rootPos + dir * d;
}
```

## 2. Q 版暗黑战士黄金解剖比例（256 PPU 基准）

| 参数 | 推荐值 | 说明 |
|---|---|---|
| `BasePelvisY` | `0.49` | 骨盆高度，配 `HipLocal = (±0.095, -0.045)` |
| `GroundFootY` | `-0.025` | 鞋底微吃进草叶 2px，彻底消灭悬空错觉 |
| `AnkleHeight` | `0.145` | 脚踝中心高出鞋底高度，深藏于战靴靴筒内 |
| `LegL1 / LegL2` | `0.215 / 0.205` | 站立时微屈膝蓄力，抬腿自动屈膝 60°+，大箭步绷直不脱节 |
| `ArmL1 / ArmL2` | `0.195 / 0.195` | 跑步自然屈肘摆臂，下劈由屈到直鞭打甩出 |
| `StrideHalf` | `0.25` | 紧凑有力的 Q 版单步半跨距（全跨距 `0.50`） |
| `RestSwordWorldRot` | `+46°` | 竖直向上为 `0°`，`+46°` 指向左上 10:30 稳扛肩后 |

## 3. 物理 Foot-Lock 步态解算

```csharp
// 步频严格锁定地面滚速：支撑脚后推速度 == 草皮向左滚速
float localGroundSpd = Mathf.Max(0.8f, runSpeed / HeroScale);
float strideScale = Mathf.Clamp(runSpeed / 3.2f, 0.55f, 1.15f);
float fullStride = StrideHalf * 2f * strideScale;
float cycleFreq = localGroundSpd / Mathf.Max(0.2f, fullStride * 2f);
_gaitPhase += dt * cycleFreq;

// 跑步期间双脚直接跟住精确 Foot-Lock 位置（不经慢速阻尼插值），确保滑移 = 0
static void EvalFootLockCycle(float phase, float strideScale, out Vector2 footPos, out float footRot)
{
    float p = phase - Mathf.Floor(phase);
    float half = StrideHalf * strideScale;
    if (p < 0.5f)
    {
        float u = p * 2f;
        footPos = new Vector2(Mathf.Lerp(half, -half, u), GroundFootY);
        footRot = Mathf.Lerp(-12f, 22f, u);
    }
    else
    {
        float u = (p - 0.5f) * 2f;
        float sx = u * u * (3f - 2f * u);
        footPos = new Vector2(Mathf.Lerp(-half, half, sx), GroundFootY + Mathf.Sin(u * Mathf.PI) * 0.18f * strideScale);
        footRot = Mathf.Lerp(24f, -14f, u);
    }
}
```

## 4. 热换装事件防吞双保险（Sim ↔ View）

UI 点击「穿戴」往往发生在 `Sim.Tick()` 之外；如果 `Sim.Tick()` 开头执行 `Events.Clear()`，会直接吞掉换装事件导致角色外观不刷新。必须在模拟层同时落两道保险：

1. **缓冲队列**：在 `BattleSim` 中维护 `_outOfTickEvents`，`Tick()` 开头先 `Events.Clear()` 再 `Events.AddRange(_outOfTickEvents); _outOfTickEvents.Clear();`，`Tick()` 外调用 `EmitEvent()` 写入 `_outOfTickEvents`。
2. **版本号兜底**：每次穿戴递增 `EquipVisualRevision`，渲染层每帧比对 `_lastSyncedEquipRev != _sim.EquipVisualRevision` 兜底调用 `SyncAllEquipment`。

## 5. 连续帧质检命令模板（macOS + ffmpeg）

```bash
# 统一缩放并裁出角色特写 4x2 网格（避免 Retina 尺寸变动导致 ffmpeg 截断）
for i in 00 01 02 03 04 05 06 07; do
  ffmpeg -y -i walk_${i}.png -vf "scale=540:960,crop=280:250:0:345" norm/w_${i}.png -loglevel error
done
ffmpeg -y -i norm/w_%02d.png -vf "tile=4x2" ik_walk_grid.jpg -loglevel error
# 2.5 倍关节高清局部放大特写
ffmpeg -y -i walk_03.png -vf "scale=1080:1920,crop=520:460:0:700" ik_closeup.png -loglevel error
```
