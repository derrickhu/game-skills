#!/usr/bin/env python3
"""Blender 5.2.1 丧尸 3D 自动绑骨 + 多动作 8 向美漫赛璐璐精灵图集烘焙器。

特性：
1. 与 3D 武装战车（ForestCityToonTruckRig）完全统一的 30° 俯视 2:1 正交相机 + 左上暖光三阶赛璐璐 + Freestyle 外部剪影墨线，
   彻底消除 2D 纸片怪与 3D 战车的次元割裂！
2. 自动测量网格肢体截面并拟合 17 根标准人形骨骼（骨盆/脊柱/胸腔/颈/头 + 左右肩/大臂/小臂/手 + 左右大腿/小腿/脚），
   支持热权重自动蒙皮 + 几何分肢胶囊权重无缝兜底（确保非流形 AI 网格 100% 不撕裂、膝盖手肘自然屈伸）。
3. 针对 5 大兵种定制差异化骨骼动作循环（单向 12 帧：6 帧走路/冲刺 + 4 帧攻击扑咬/砸锤 + 2 帧受击后仰/空中翻滚）：
   - zombie_shambler：瘸腿不对称蹒跚 + 双臂前抓
   - zombie_runner  ：低重心 28° 前倾狂奔 + 猛烈扑抓
   - zombie_riot    ：重甲沉重踏步 + 铁臂重砸
   - zombie_boomer  ：大肚左右摇摆晃步 + 挺腹毒爆蓄力
   - zombie_boss    ：右手骨骼刚体挂载 3D 工字钢巨锤，双持高举过顶蓄力砸地！
4. 自动按 8 个真实方向（0°, 45°, 90°, 135°, 180°, 225°, 270°, 315°，绝不镜像破坏光向！）打包为单张
   2048×2048（10×10 格，单帧 204×204px，96% 空间利用率，精确 2 次幂 WebGL ASTC 4×4 友好）高清图集与 JSON 元数据，
   并输出 4 视角+动作质检拼图。

用法：
  # 干跑验证本机 Blender 5.2 绑骨/动作/赛璐璐渲染/打包全链路（无需 Colab 模型）：
  /Applications/Blender.app/Contents/MacOS/Blender --background \
    --python tools/ai3d/bake_zombies_3d_atlas.py -- --dry-run-proxy

  # 正式批量烘焙 Colab 生成的 5 类丧尸 GLB：
  /Applications/Blender.app/Contents/MacOS/Blender --background \
    --python tools/ai3d/bake_zombies_3d_atlas.py -- --all

  # 若个别模型正面朝向偏移，可单指定修正角（默认 180°）：
  /Applications/Blender.app/Contents/MacOS/Blender --background \
    --python tools/ai3d/bake_zombies_3d_atlas.py -- --only zombie_boss --yaw-overrides zombie_boss:270
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import bmesh
import bpy
import mathutils
import numpy as np


# 统一动作帧表（每方向 12 帧 × 8 方向 = 96 帧，排入 10×10 网格 @ 204×204px -> 2048×2048 精确 POT 图集！）
# 方向索引 0..7 顺时针/数学角映射（与 Unity 世界速度 atan2(dy, dx) 一一对应）：
#   dir 0: E  (+X,  0°), dir 1: NE ( 45°), dir 2: N (+Y 远离镜头, 90°), dir 3: NW (135°),
#   dir 4: W  (-X, 180°), dir 5: SW (225°), dir 6: S (-Y 朝向镜头, 270°), dir 7: SE (315°)
DIR_YAWS_DEG = [90.0, 45.0, 0.0, 315.0, 270.0, 225.0, 180.0, 135.0]
WALK_FRAMES = 6
ATTACK_FRAMES = 4
TUMBLE_FRAMES = 2
FRAMES_PER_DIR = WALK_FRAMES + ATTACK_FRAMES + TUMBLE_FRAMES  # 12
GRID_COLS = 10
GRID_ROWS = 10
ATLAS_SIZE = 2048
CELL_SIZE = 204  # 10 * 204 = 2040 <= 2048

ROLE_SPECS = {
    "zombie_shambler": {"height": 1.75, "tris": 7200, "ortho_pad": 1.38, "outline_3d": 0.013, "outline_2d": 1.8, "boss_hammer": False},
    "zombie_runner":   {"height": 1.72, "tris": 7200, "ortho_pad": 1.44, "outline_3d": 0.013, "outline_2d": 1.8, "boss_hammer": False},
    "zombie_riot":     {"height": 1.82, "tris": 7800, "ortho_pad": 1.40, "outline_3d": 0.014, "outline_2d": 1.9, "boss_hammer": False},
    "zombie_boomer":   {"height": 1.78, "tris": 7800, "ortho_pad": 1.46, "outline_3d": 0.014, "outline_2d": 1.9, "boss_hammer": False},
    "zombie_boss":     {"height": 2.25, "tris": 9600, "ortho_pad": 1.74, "outline_3d": 0.014, "outline_2d": 1.8, "boss_hammer": True},
}


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="处理 tools/ai3d/out/zombies/ 下全部 5 类丧尸 GLB")
    ap.add_argument("--only", nargs="+", default=[], help="仅处理指定兵种名列表")
    ap.add_argument("--dry-run-proxy", action="store_true", help="使用程序生成人形测试模型干跑全管线验证")
    ap.add_argument("--yaw-overrides", nargs="*", default=[], help="覆盖默认正面旋转角，如 zombie_boss:270")
    ap.add_argument("--cell-size", type=int, default=CELL_SIZE)
    ap.add_argument("--fast-preview", action="store_true", help="仅渲染 4 方向质检图，不写完整 96 帧大表")
    return ap.parse_args(argv)


# =====================================================================
# 1. 程序化人形测试白模（供 --dry-run-proxy 离线零成本自测全流程）
# =====================================================================
def build_proxy_humanoid(name: str, height: float) -> bpy.types.Object:
    bm = bmesh.new()

    def add_limb(p0: Tuple[float, float, float], p1: Tuple[float, float, float], r0: float, r1: float, segs: int = 10):
        v0 = mathutils.Vector(p0)
        v1 = mathutils.Vector(p1)
        axis = v1 - v0
        length = axis.length
        if length < 1e-4:
            return
        quat = mathutils.Vector((0, 0, 1)).rotation_difference(axis.normalized())
        mat = mathutils.Matrix.Translation((v0 + v1) * 0.5) @ quat.to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r0, radius2=r1, depth=length, matrix=mat)

    s = height / 1.80
    # 躯干与头
    add_limb((0, 0, 0.84 * s), (0, 0, 1.38 * s), 0.19 * s, 0.23 * s, 14)
    add_limb((0, 0, 1.38 * s), (0, 0, 1.48 * s), 0.08 * s, 0.075 * s, 10)
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=0.17 * s,
                              matrix=mathutils.Matrix.Translation((0, 0.02 * s, 1.63 * s)))
    # 双腿（A-Pose 清晰分叉）
    for side in (-1.0, 1.0):
        add_limb((side * 0.13 * s, 0, 0.86 * s), (side * 0.16 * s, 0, 0.45 * s), 0.095 * s, 0.075 * s)
        add_limb((side * 0.16 * s, 0, 0.45 * s), (side * 0.17 * s, 0, 0.06 * s), 0.072 * s, 0.062 * s)
        add_limb((side * 0.17 * s, -0.02 * s, 0.05 * s), (side * 0.17 * s, 0.14 * s, 0.05 * s), 0.065 * s, 0.055 * s)
        # 双臂（42° 外展 A-Pose）
        add_limb((side * 0.24 * s, 0, 1.33 * s), (side * 0.44 * s, 0, 1.07 * s), 0.072 * s, 0.060 * s)
        add_limb((side * 0.44 * s, 0, 1.07 * s), (side * 0.62 * s, 0.03 * s, 0.82 * s), 0.058 * s, 0.048 * s)

    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=1, use_grid_fill=True)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_mode = "XYZ"
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    # 赋简易双色测试材质
    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    obj.data.materials.append(mat)
    return obj


# =====================================================================
# 2. 导入与归一化 Hunyuan3D GLB + 贴图提亮 + 网格清洗
# =====================================================================
def import_and_normalize_glb(name: str, glb_path: Path, target_height: float, target_tris: int, yaw_deg: float) -> Tuple[bpy.types.Object, bpy.types.Image | None]:
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"GLB 中无网格对象: {glb_path}")
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_mode = "XYZ"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # 旋转正面到 Blender +Y（Hunyuan3D 默认常朝 -Y，故默认转 180°）
    obj.rotation_euler[2] = math.radians(yaw_deg)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # 归一化脚底贴 Z=0、身高对齐 target_height、水平居中
    coords = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs, ys, zs = [c.x for c in coords], [c.y for c in coords], [c.z for c in coords]
    cx = (min(xs) + max(xs)) * 0.5
    cy = (min(ys) + max(ys)) * 0.5
    min_z = min(zs)
    cur_h = max(max(zs) - min_z, 1e-4)
    sc = target_height / cur_h
    obj.location = (-cx * sc, -cy * sc, -min_z * sc)
    obj.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # 清理重顶点与法线，减面至合适绑骨密度（保留关节流畅形变）
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0025)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()

    obj.data.calc_loop_triangles()
    cur_tris = len(obj.data.loop_triangles)
    if cur_tris > target_tris:
        mod = obj.modifiers.new("Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.05, target_tris / float(cur_tris))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))

    # 提取原贴图并做美漫提亮增饱和
    styled_img = None
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image is not None:
                src = n.image
                w, h = src.size[0], src.size[1]
                if w > 0 and h > 0:
                    px = np.empty(w * h * 4, dtype=np.float32)
                    src.pixels.foreach_get(px)
                    rgba = px.reshape((h, w, 4))
                    rgb = np.clip(rgba[..., :3], 0.0, 1.0)
                    luma = rgb[..., 0:1] * 0.299 + rgb[..., 1:2] * 0.587 + rgb[..., 2:3] * 0.114
                    rgb = np.clip(luma + (rgb - luma) * 1.22, 0.0, 1.0)
                    rgb = np.clip(np.power(rgb, 0.92) * 1.06, 0.0, 1.0)
                    rgba[..., :3] = rgb
                    styled_img = bpy.data.images.new(name + "_comic_tex", width=w, height=h, alpha=True)
                    styled_img.pixels.foreach_set(rgba.ravel())
                break
        if styled_img is not None:
            break

    return obj, styled_img


# =====================================================================
# 3. 17 骨人形骨架自动比例拟合 + 双重蒙皮（热权重 -> 分肢胶囊平滑兜底）
# =====================================================================
def measure_body_landmarks(obj: bpy.types.Object) -> Dict[str, float]:
    verts = np.array([v.co[:] for v in obj.data.vertices], dtype=np.float32)
    z_min, z_max = float(verts[:, 2].min()), float(verts[:, 2].max())
    H = max(z_max - z_min, 0.5)

    # 测量不同高度层的横向跨度以精准定位肩宽、腕尖、胯宽
    def slice_max_abs_x(z0_frac: float, z1_frac: float, default_v: float) -> float:
        m = (verts[:, 2] >= z_min + H * z0_frac) & (verts[:, 2] <= z_min + H * z1_frac)
        if m.sum() < 8:
            return default_v
        return float(np.percentile(np.abs(verts[m, 0]), 97))

    arm_tip_x = slice_max_abs_x(0.40, 0.68, H * 0.36)
    hip_w = min(slice_max_abs_x(0.42, 0.54, H * 0.14), H * 0.22)
    shoulder_x = max(H * 0.11, min(arm_tip_x * 0.42, H * 0.18))
    leg_x = max(H * 0.075, min(hip_w * 0.62, H * 0.13))
    # 估算手腕实际 Z 高度（取最外侧 10% 顶点的平均 Z）
    outer_mask = np.abs(verts[:, 0]) >= arm_tip_x * 0.85
    wrist_z = float(np.median(verts[outer_mask, 2])) if outer_mask.sum() >= 6 else (z_min + H * 0.48)
    wrist_z = max(z_min + H * 0.36, min(wrist_z, z_min + H * 0.64))

    return {
        "z_min": z_min,
        "H": H,
        "pelvis_z": z_min + H * 0.48,
        "spine_z": z_min + H * 0.61,
        "chest_z": z_min + H * 0.75,
        "neck_z": z_min + H * 0.82,
        "head_top_z": z_min + H * 0.99,
        "shoulder_z": z_min + H * 0.74,
        "shoulder_x": shoulder_x,
        "wrist_x": max(shoulder_x + H * 0.14, arm_tip_x * 0.96),
        "wrist_z": wrist_z,
        "leg_x": leg_x,
        "knee_z": z_min + H * 0.26,
        "ankle_z": z_min + H * 0.055,
    }


def create_humanoid_rig(obj: bpy.types.Object, lm: Dict[str, float]) -> bpy.types.Object:
    arm_data = bpy.data.armatures.new(obj.name + "_Armature")
    arm_obj = bpy.data.objects.new(obj.name + "_Rig", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname: str, head: Tuple[float, float, float], tail: Tuple[float, float, float], parent_name: str | None = None, connected: bool = False):
        b = eb.new(bname)
        b.head = mathutils.Vector(head)
        b.tail = mathutils.Vector(tail)
        if parent_name:
            b.parent = eb[parent_name]
            b.use_connect = connected
        return b

    H = lm["H"]
    add_bone("Pelvis", (0, 0, lm["pelvis_z"]), (0, 0, lm["spine_z"]))
    add_bone("Spine", (0, 0, lm["spine_z"]), (0, 0, lm["chest_z"]), "Pelvis", True)
    add_bone("Chest", (0, 0, lm["chest_z"]), (0, 0, lm["neck_z"]), "Spine", True)
    add_bone("Neck", (0, 0, lm["neck_z"]), (0, 0, lm["neck_z"] + H * 0.055), "Chest", True)
    add_bone("Head", (0, 0, lm["neck_z"] + H * 0.055), (0, 0, lm["head_top_z"]), "Neck", True)

    for tag, sx in (("L", -1.0), ("R", 1.0)):
        sh_x = sx * lm["shoulder_x"]
        wr_x = sx * lm["wrist_x"]
        el_x = (sh_x + wr_x) * 0.52
        sh_z = lm["shoulder_z"]
        wr_z = lm["wrist_z"]
        el_z = (sh_z + wr_z) * 0.52
        hand_tip_x = wr_x + sx * H * 0.06
        hand_tip_z = wr_z - H * 0.04

        add_bone(f"Shoulder.{tag}", (sx * H * 0.03, 0, sh_z), (sh_x, 0, sh_z), "Chest", False)
        add_bone(f"UpperArm.{tag}", (sh_x, 0, sh_z), (el_x, -H * 0.015, el_z), f"Shoulder.{tag}", True)
        add_bone(f"ForeArm.{tag}", (el_x, -H * 0.015, el_z), (wr_x, H * 0.015, wr_z), f"UpperArm.{tag}", True)
        add_bone(f"Hand.{tag}", (wr_x, H * 0.015, wr_z), (hand_tip_x, H * 0.025, hand_tip_z), f"ForeArm.{tag}", True)

        lx = sx * lm["leg_x"]
        add_bone(f"Thigh.{tag}", (lx, 0, lm["pelvis_z"] - H * 0.01), (lx * 1.06, H * 0.018, lm["knee_z"]), "Pelvis", False)
        add_bone(f"Shin.{tag}", (lx * 1.06, H * 0.018, lm["knee_z"]), (lx * 1.08, -H * 0.008, lm["ankle_z"]), f"Thigh.{tag}", True)
        add_bone(f"Foot.{tag}", (lx * 1.08, -H * 0.008, lm["ankle_z"]), (lx * 1.08, H * 0.11, lm["z_min"] + H * 0.02), f"Shin.{tag}", True)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def assign_capsule_fallback_weights(obj: bpy.types.Object, arm_obj: bpy.types.Object, lm: Dict[str, float]):
    """基于骨骼胶囊距离 + 分肢隔离的平滑蒙皮兜底（永不报错、绝无未绑顶点、膝肘平滑弯折）。"""
    obj.vertex_groups.clear()
    bones = list(arm_obj.data.bones)
    vgs = {b.name: obj.vertex_groups.new(name=b.name) for b in bones}
    segs = [(b.name, b.head_local.copy(), b.tail_local.copy()) for b in bones]

    H = lm["H"]
    pelvis_z = lm["pelvis_z"]
    sh_x = lm["shoulder_x"]
    sharpness = 26.0 / max(H * H, 0.5)

    for v in obj.data.vertices:
        p = v.co
        in_lower = p.z < pelvis_z + H * 0.02
        is_left = p.x < 0.0
        out_arm_zone = (abs(p.x) > sh_x * 0.92) and (p.z > pelvis_z - H * 0.08) and (p.z < lm["neck_z"])

        scores: List[Tuple[str, float]] = []
        for bname, h_pt, t_pt in segs:
            # 严格防止左腿拉右腿、手臂拉肋骨！
            if ".L" in bname and not is_left and abs(p.x) > H * 0.025:
                continue
            if ".R" in bname and is_left and abs(p.x) > H * 0.025:
                continue
            if ("Thigh" in bname or "Shin" in bname or "Foot" in bname) and not in_lower:
                continue
            if out_arm_zone and bname in ("Pelvis", "Spine", "Chest"):
                continue
            if not out_arm_zone and ("UpperArm" in bname or "ForeArm" in bname or "Hand" in bname) and abs(p.x) < sh_x * 0.78:
                continue

            ab = t_pt - h_pt
            ab_len2 = ab.length_squared
            t = max(0.0, min(1.0, (p - h_pt).dot(ab) / ab_len2)) if ab_len2 > 1e-6 else 0.0
            closest = h_pt + ab * t
            d2 = (p - closest).length_squared
            w = math.exp(-d2 * sharpness)
            if w > 1e-4:
                scores.append((bname, w))

        if not scores:
            scores.append(("Chest" if p.z >= pelvis_z else "Pelvis", 1.0))
        scores.sort(key=lambda x: x[1], reverse=True)
        top = scores[:3]
        total_w = sum(w for _, w in top)
        for bname, w in top:
            vgs[bname].add([v.index], w / total_w, "REPLACE")


def bind_mesh_to_rig(obj: bpy.types.Object, arm_obj: bpy.types.Object, lm: Dict[str, float]):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    heat_ok = False
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        weighted = sum(1 for v in obj.data.vertices if len(v.groups) > 0)
        heat_ok = weighted >= int(len(obj.data.vertices) * 0.95)
    except Exception:
        heat_ok = False

    if not heat_ok:
        print(f"⚙️ [{obj.name}] 热权重未全覆盖，启用分肢胶囊平滑权重兜底...")
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        arm_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.parent_set(type="ARMATURE")
        assign_capsule_fallback_weights(obj, arm_obj, lm)
    else:
        print(f"✅ [{obj.name}] 热权重自动蒙皮成功 ({len(obj.data.vertices)} verts)")


def make_ink_outline_material(name: str = "ComicInkOutlineMat") -> bpy.types.Material:
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        emit = nt.nodes.new("ShaderNodeEmission")
        emit.inputs["Color"].default_value = (0.045, 0.035, 0.055, 1.0)
        emit.inputs["Strength"].default_value = 1.0
        nt.links.new(emit.outputs["Emission"], out_n.inputs["Surface"])
        mat.use_backface_culling = True
    return mat


def add_inverted_hull_outline(obj: bpy.types.Object, thickness: float):
    """在骨架变形之后叠加 3D 反面外扩黑边（肢体交叉处产生立体美漫内墨线，100% 免疫非流形 AI 网格！）。"""
    ink_mat = make_ink_outline_material()
    mat_idx = len(obj.data.materials)
    obj.data.materials.append(ink_mat)
    mod = obj.modifiers.new("ComicInkHull", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.use_rim = False
    mod.material_offset = mat_idx


def add_2d_comic_outer_ink(tile: np.ndarray, radius_px: float = 1.8) -> np.ndarray:
    """对单帧 RGBA 叠加 1.8~2.1px 抗锯齿外部漫画墨线，确保 8 向任意角度外轮廓绝对不断线！"""
    h, w, _ = tile.shape
    a = np.clip(tile[..., 3], 0.0, 1.0)
    r = max(1, int(math.ceil(radius_px)))
    dil = a.copy()
    padded = np.pad(a, r, mode="constant", constant_values=0.0)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            d = math.hypot(dx, dy)
            if d == 0.0 or d > radius_px + 0.45:
                continue
            weight = 1.0 if d <= radius_px - 0.35 else max(0.0, (radius_px + 0.45 - d) / 0.8)
            shifted = padded[r + dy : r + dy + h, r + dx : r + dx + w] * weight
            np.maximum(dil, shifted, out=dil)
    out = np.empty_like(tile)
    ink_rgb = np.array([0.045, 0.036, 0.055], dtype=np.float32)
    out_a = np.maximum(a, dil)
    # 前景覆盖在墨线之上（标准 straight-alpha 合成）
    safe_a = np.maximum(out_a, 1e-5)[..., None]
    fg_a = a[..., None]
    bg_a = (dil * (1.0 - a))[..., None]
    out[..., :3] = np.clip((tile[..., :3] * fg_a + ink_rgb * bg_a) / safe_a, 0.0, 1.0)
    out[..., 3] = out_a
    return out


def attach_boss_ibeam_hammer(arm_obj: bpy.types.Object, lm: Dict[str, float], outline_3d: float) -> bpy.types.Object:
    """给尸王右手骨骼垂直握持挂接一把紧凑硬朗的 3D 漫画工字钢战锤（棱角锋利、绝不出框！）。"""
    H = lm["H"]
    bm = bmesh.new()
    # 锤柄沿局部 +Z（握点深嵌拳心，绝不脱手！）
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.028 * H, radius2=0.023 * H, depth=0.45 * H,
                          matrix=mathutils.Matrix.Translation((0, -0.05 * H, 0.11 * H)))
    # 沉重工字钢锤头（三层铆钉凸缘）
    head_z = 0.32 * H
    bmesh.ops.create_cube(bm, size=1.0, matrix=mathutils.Matrix.Translation((0, -0.05 * H, head_z)) @ mathutils.Matrix.Diagonal((0.15 * H, 0.24 * H, 0.13 * H, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mathutils.Matrix.Translation((0, 0.075 * H, head_z)) @ mathutils.Matrix.Diagonal((0.18 * H, 0.036 * H, 0.16 * H, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=mathutils.Matrix.Translation((0, -0.175 * H, head_z)) @ mathutils.Matrix.Diagonal((0.18 * H, 0.036 * H, 0.16 * H, 1.0)))

    mesh = bpy.data.meshes.new("BossIBeamHammerMesh")
    bm.to_mesh(mesh)
    bm.free()
    h_obj = bpy.data.objects.new("BossIBeamHammer", mesh)
    bpy.context.scene.collection.objects.link(h_obj)

    mat = bpy.data.materials.new("BossHammerMat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out_n = nt.nodes.new("ShaderNodeOutputMaterial")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (0.15, 0.11, 0.12, 1.0)
    ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.42, (0.38, 0.29, 0.25, 1.0)
    e2 = ramp.color_ramp.elements.new(0.80)
    e2.color = (0.76, 0.66, 0.56, 1.0)
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
    nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out_n.inputs["Surface"])
    h_obj.data.materials.append(mat)
    add_inverted_hull_outline(h_obj, outline_3d * H)

    h_obj.parent = arm_obj
    h_obj.parent_type = "BONE"
    h_obj.parent_bone = "Hand.R"
    h_obj.matrix_parent_inverse = mathutils.Matrix.Identity(4)
    h_obj.location = (0.0, 0.0, 0.0)
    return h_obj


# =====================================================================
# 4. 5 大兵种专属 3D 骨骼姿势引擎（角色空间方向求解：绝不反向弯膝/飞臂！）
#    角色空间约定：+X = 角色右侧，+Y = 正前方，+Z = 正上方
# =====================================================================
def reset_pose(arm_obj: bpy.types.Object):
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()


def rotate_bone_char_space(arm_obj: bpy.types.Object, bone: str, fwd_pitch_deg: float, side_roll_deg: float, yaw_deg: float):
    """在角色空间施加直观旋转：fwd_pitch_deg > 0 必为向前倾/前弯，side_roll_deg > 0 向右侧倾，yaw_deg > 0 向左转体。"""
    bpy.context.view_layer.update()
    pb = arm_obj.pose.bones.get(bone)
    if pb is None:
        return
    pb.rotation_mode = "QUATERNION"
    parent_rot = pb.parent.matrix.to_3x3() if pb.parent else mathutils.Matrix.Identity(3)
    rest_local = (
        pb.bone.parent.matrix_local.to_3x3().inverted() @ pb.bone.matrix_local.to_3x3()
        if pb.bone.parent else pb.bone.matrix_local.to_3x3()
    )
    base_arm = parent_rot @ rest_local
    q_char = mathutils.Euler(
        (math.radians(-fwd_pitch_deg), math.radians(side_roll_deg), math.radians(yaw_deg)),
        "XYZ",
    ).to_quaternion()
    local_mat = base_arm.inverted() @ q_char.to_matrix() @ base_arm
    pb.rotation_quaternion = local_mat.to_quaternion()


def aim_bone_char_dir(arm_obj: bpy.types.Object, bone: str, target_dir: Tuple[float, float, float]):
    """将指定骨骼的 head->tail 直接对准角色空间向量 (+X右, +Y前, +Z上)，100% 适配任意 A-Pose 外展角！"""
    bpy.context.view_layer.update()
    pb = arm_obj.pose.bones.get(bone)
    if pb is None:
        return
    pb.rotation_mode = "QUATERNION"
    parent_rot = pb.parent.matrix.to_3x3() if pb.parent else mathutils.Matrix.Identity(3)
    rest_local = (
        pb.bone.parent.matrix_local.to_3x3().inverted() @ pb.bone.matrix_local.to_3x3()
        if pb.bone.parent else pb.bone.matrix_local.to_3x3()
    )
    base_arm = parent_rot @ rest_local
    cur_dir = (base_arm @ mathutils.Vector((0.0, 1.0, 0.0))).normalized()
    tgt = mathutils.Vector(target_dir).normalized()
    q_delta = cur_dir.rotation_difference(tgt)
    local_mat = base_arm.inverted() @ q_delta.to_matrix() @ base_arm
    pb.rotation_quaternion = local_mat.to_quaternion()


def pose_leg(arm_obj: bpy.types.Object, tag: str, sx: float, thigh_fwd_deg: float, knee_bend_deg: float, splay_deg: float = 4.0):
    """自然解剖腿部求解：thigh_fwd_deg > 0 大腿前迈，knee_bend_deg > 0 小腿必向后屈膝（绝不反折！）"""
    t_rad = math.radians(thigh_fwd_deg)
    s_rad = math.radians(thigh_fwd_deg - knee_bend_deg)
    sp = math.radians(splay_deg)
    aim_bone_char_dir(arm_obj, f"Thigh.{tag}", (sx * math.sin(sp), math.sin(t_rad), -math.cos(t_rad)))
    aim_bone_char_dir(arm_obj, f"Shin.{tag}",  (sx * math.sin(sp), math.sin(s_rad), -math.cos(s_rad)))
    aim_bone_char_dir(arm_obj, f"Foot.{tag}",  (sx * 0.08, 0.94, -0.32))


def apply_role_frame_pose(arm_obj: bpy.types.Object, role: str, frame_idx: int, H: float):
    """按兵种特性与帧序号（0..5 走/跑, 6..9 攻击, 10..11 受击/空中翻滚）施加精准 3D 骨骼姿势。"""
    reset_pose(arm_obj)
    pelvis = arm_obj.pose.bones["Pelvis"]

    if frame_idx < WALK_FRAMES:
        # 0..5：6 帧无缝循环步态，起始相位偏移 π/2，使 frame 0 = 左腿最大跨步、frame 3 = 右腿最大跨步！
        phase = (frame_idx / float(WALK_FRAMES)) * math.tau + math.pi * 0.5
        s = math.sin(phase)
        c = math.cos(phase)
        bob = abs(s)

        if role == "zombie_runner":
            # 狂奔尸：32° 低重心猛冲 + 剧烈屈膝蹬地 + 90° 弯肘狂摆臂！
            pelvis.location = (0.0, 0.0, -0.06 * H + bob * 0.065 * H)
            rotate_bone_char_space(arm_obj, "Pelvis", 14.0, s * 6.0, s * 10.0)
            rotate_bone_char_space(arm_obj, "Spine", 16.0, -s * 5.0, -s * 12.0)
            rotate_bone_char_space(arm_obj, "Chest", 10.0, 0.0, -s * 10.0)
            rotate_bone_char_space(arm_obj, "Head", -22.0 + c * 5.0, s * 6.0, 0.0)
            pose_leg(arm_obj, "L", -1.0, s * 42.0, 14.0 + max(0.0, -s) * 52.0 + max(0.0, c) * 24.0)
            pose_leg(arm_obj, "R",  1.0, -s * 42.0, 14.0 + max(0.0, s) * 52.0 + max(0.0, -c) * 24.0)
            # 弯肘狂奔摆臂
            aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.20, -s * 0.65 + 0.15, -0.72))
            aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.10, 0.88, -s * 0.45 + 0.25))
            aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.20,  s * 0.65 + 0.15, -0.72))
            aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.10, 0.88,  s * 0.45 + 0.25))

        elif role == "zombie_boomer":
            # 毒胖：左右剧烈晃动摇摆 + 挺肚前顶 + 双臂笨重外摆
            pelvis.location = (s * 0.045 * H, 0.0, bob * 0.03 * H)
            rotate_bone_char_space(arm_obj, "Pelvis", -4.0, s * 11.0, s * 9.0)
            rotate_bone_char_space(arm_obj, "Spine", -4.0, -s * 8.0, -s * 7.0)
            rotate_bone_char_space(arm_obj, "Head", 6.0, s * 10.0, 0.0)
            pose_leg(arm_obj, "L", -1.0, s * 24.0, 10.0 + max(0.0, -s) * 28.0, splay_deg=10.0)
            pose_leg(arm_obj, "R",  1.0, -s * 24.0, 10.0 + max(0.0, s) * 28.0, splay_deg=10.0)
            aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.48, 0.35 - s * 0.25, -0.78))
            aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.32, 0.72 - s * 0.20, -0.52))
            aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.48, 0.35 + s * 0.25, -0.78))
            aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.32, 0.72 + s * 0.20, -0.52))

        elif role == "zombie_boss":
            # 废土尸王：沉重碾压大跨步 + 左爪前探威慑 + 右手横提工字钢巨锤随步颠簸（全向 100% 框内！）
            pelvis.location = (0.0, 0.0, -0.02 * H + bob * 0.045 * H)
            rotate_bone_char_space(arm_obj, "Pelvis", 8.0, s * 6.0, s * 10.0)
            rotate_bone_char_space(arm_obj, "Spine", 10.0, -s * 5.0, -s * 12.0)
            rotate_bone_char_space(arm_obj, "Head", -12.0, s * 4.0, 0.0)
            pose_leg(arm_obj, "L", -1.0, s * 32.0, 12.0 + max(0.0, -s) * 38.0 + max(0.0, c) * 18.0, splay_deg=8.0)
            pose_leg(arm_obj, "R",  1.0, -s * 32.0, 12.0 + max(0.0, s) * 38.0 + max(0.0, -c) * 18.0, splay_deg=8.0)
            aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.30, 0.50 - s * 0.22, -0.76))
            aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.18, 0.88, -0.30 - s * 0.16))
            # 右手持巨锤稳定前斜提于胸肩右侧，绝不伸出画框外
            aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.34, 0.38 + s * 0.16, -0.82))
            aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.18, 0.90, 0.18 + s * 0.14))
            aim_bone_char_dir(arm_obj, "Hand.R",     ( 0.12, 0.92, 0.18 + s * 0.12))

        else:
            # 行尸工装 / 防暴装甲：瘸腿蹒跚迈步 + 双臂贪婪弯曲前伸抓取！
            limp = 1.20 if role == "zombie_shambler" else 1.0
            pelvis.location = (0.0, 0.0, -0.02 * H + bob * 0.036 * H)
            rotate_bone_char_space(arm_obj, "Pelvis", 8.0, s * 6.0, s * 9.0)
            rotate_bone_char_space(arm_obj, "Spine", 12.0, -s * 6.0 + (5.0 if role == "zombie_shambler" else 0.0), -s * 10.0)
            rotate_bone_char_space(arm_obj, "Head", -10.0 + c * 6.0, 9.0 if role == "zombie_shambler" else 0.0, s * 6.0)
            pose_leg(arm_obj, "L", -1.0, s * 32.0 * limp, 12.0 + max(0.0, -s) * 42.0 + max(0.0, c) * 18.0)
            pose_leg(arm_obj, "R",  1.0, -s * 28.0,       10.0 + max(0.0, s) * 34.0 + max(0.0, -c) * 14.0)
            # 丧尸标志性前抓双臂（肘部自然下垂微曲，绝非直棍！）
            aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.22, 0.72 - s * 0.18, -0.62))
            aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.10, 0.96, -0.18 + c * 0.14))
            aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.22, 0.68 + s * 0.18, -0.64))
            aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.10, 0.95, -0.22 - c * 0.14))

    elif frame_idx < WALK_FRAMES + ATTACK_FRAMES:
        # 6..9：4 帧爆发攻击（蓄力后仰 -> 高举极点 -> 凶猛前砸/扑撕 -> 收势）
        a = frame_idx - WALK_FRAMES
        if role == "zombie_boss":
            if a == 0:  # 后仰拉弓蓄力
                pelvis.location = (0.0, -0.04 * H, 0.01 * H)
                rotate_bone_char_space(arm_obj, "Spine", -14.0, 0.0, -14.0)
                pose_leg(arm_obj, "L", -1.0, 18.0, 18.0, splay_deg=10.0)
                pose_leg(arm_obj, "R",  1.0, -18.0, 16.0, splay_deg=10.0)
                aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.36, 0.42, 0.68))
                aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.18, 0.72, 0.62))
                aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.34, 0.18, 0.88))
                aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.18, 0.48, 0.82))
                aim_bone_char_dir(arm_obj, "Hand.R",     ( 0.14, 0.52, 0.80))
            elif a == 1:  # 高举巨锤蓄力巅峰
                pelvis.location = (0.0, -0.05 * H, 0.03 * H)
                rotate_bone_char_space(arm_obj, "Spine", -18.0, 0.0, -16.0)
                pose_leg(arm_obj, "L", -1.0, 22.0, 22.0, splay_deg=12.0)
                pose_leg(arm_obj, "R",  1.0, -20.0, 18.0, splay_deg=12.0)
                aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.28, 0.20, 0.90))
                aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.10, 0.46, 0.86))
                aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.24, -0.10, 0.94))
                aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.10, 0.34, 0.92))
                aim_bone_char_dir(arm_obj, "Hand.R",     ( 0.08, 0.45, 0.88))
            elif a == 2:  # 毁灭砸地瞬间！躯干深弓前压，巨锤轰向正前方地面！
                pelvis.location = (0.0, 0.08 * H, -0.09 * H)
                rotate_bone_char_space(arm_obj, "Pelvis", 14.0, 0.0, 10.0)
                rotate_bone_char_space(arm_obj, "Spine", 24.0, 0.0, 14.0)
                rotate_bone_char_space(arm_obj, "Head", -20.0, 0.0, 0.0)
                pose_leg(arm_obj, "L", -1.0, 38.0, 44.0, splay_deg=10.0)
                pose_leg(arm_obj, "R",  1.0, -28.0, 22.0, splay_deg=10.0)
                aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.34, 0.56, -0.68))
                aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.22, 0.72, -0.58))
                aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.22, 0.86, -0.44))
                aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.12, 0.78, -0.60))
                aim_bone_char_dir(arm_obj, "Hand.R",     ( 0.08, 0.52, -0.84))
            else:  # 砸地回震拉回
                pelvis.location = (0.0, 0.04 * H, -0.04 * H)
                rotate_bone_char_space(arm_obj, "Spine", 18.0, 0.0, 8.0)
                pose_leg(arm_obj, "L", -1.0, 24.0, 24.0, splay_deg=8.0)
                pose_leg(arm_obj, "R",  1.0, -16.0, 16.0, splay_deg=8.0)
                aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.32, 0.45, -0.76))
                aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.18, 0.82, -0.42))
                aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.28, 0.62, -0.68))
                aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.14, 0.88, -0.26))
                aim_bone_char_dir(arm_obj, "Hand.R",     ( 0.10, 0.86, -0.38))
        else:
            # 普尸/狂奔/防暴/毒胖：后仰张爪蓄力 -> 猛烈前扑双撕！
            if a == 0:
                pelvis.location = (0.0, -0.05 * H, -0.02 * H)
                rotate_bone_char_space(arm_obj, "Spine", -14.0, 0.0, -10.0)
                pose_leg(arm_obj, "L", -1.0, 16.0, 18.0)
                pose_leg(arm_obj, "R",  1.0, -16.0, 16.0)
                aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.42, 0.45, 0.72))
                aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.22, 0.82, 0.48))
                aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.42, 0.45, 0.72))
                aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.22, 0.82, 0.48))
            elif a == 1:
                pelvis.location = (0.0, 0.10 * H, 0.01 * H)
                rotate_bone_char_space(arm_obj, "Pelvis", 12.0, 0.0, 8.0)
                rotate_bone_char_space(arm_obj, "Spine", 22.0, 0.0, 10.0)
                rotate_bone_char_space(arm_obj, "Head", -18.0, 0.0, 0.0)
                pose_leg(arm_obj, "L", -1.0, 38.0, 42.0)
                pose_leg(arm_obj, "R",  1.0, -28.0, 26.0)
                aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.18, 0.96, 0.08))
                aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.08, 0.96, -0.18))
                aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.18, 0.96, 0.08))
                aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.08, 0.96, -0.18))
            elif a == 2:
                pelvis.location = (0.0, 0.06 * H, -0.05 * H)
                rotate_bone_char_space(arm_obj, "Spine", 22.0, 0.0, -12.0)
                pose_leg(arm_obj, "L", -1.0, 26.0, 28.0)
                pose_leg(arm_obj, "R",  1.0, -18.0, 20.0)
                aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.28, 0.65, -0.66))
                aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.14, 0.78, -0.54))
                aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.28, 0.65, -0.66))
                aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.14, 0.78, -0.54))
            else:
                pelvis.location = (0.0, 0.02 * H, -0.01 * H)
                rotate_bone_char_space(arm_obj, "Spine", 12.0, 0.0, 0.0)
                pose_leg(arm_obj, "L", -1.0, 14.0, 14.0)
                pose_leg(arm_obj, "R",  1.0, -10.0, 12.0)
                aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.24, 0.72, -0.62))
                aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.12, 0.92, -0.28))
                aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.24, 0.72, -0.62))
                aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.12, 0.92, -0.28))

    else:
        # 10..11：2 帧立体受击后仰 + 撞飞滞空四肢大字甩开（紧凑框内、立体感炸裂！）
        t_idx = frame_idx - (WALK_FRAMES + ATTACK_FRAMES)
        if t_idx == 0:
            # 受击胸口中弹仰头后折
            pelvis.location = (0.0, -0.06 * H, 0.01 * H)
            rotate_bone_char_space(arm_obj, "Pelvis", -16.0, 6.0, 10.0)
            rotate_bone_char_space(arm_obj, "Spine", -22.0, -6.0, 10.0)
            rotate_bone_char_space(arm_obj, "Head", -24.0, 14.0, 0.0)
            pose_leg(arm_obj, "L", -1.0, 26.0, 32.0, splay_deg=12.0)
            pose_leg(arm_obj, "R",  1.0, -14.0, 18.0, splay_deg=12.0)
            aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.72, 0.20, 0.56))
            aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.56, 0.42, 0.66))
            aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.72, 0.20, 0.48))
            aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.58, 0.44, 0.56))
        else:
            # 撞飞滞空四肢散甩翻腾！
            pelvis.location = (0.0, 0.0, 0.08 * H)
            rotate_bone_char_space(arm_obj, "Pelvis", -52.0, 16.0, 18.0)
            rotate_bone_char_space(arm_obj, "Spine", -16.0, -10.0, -8.0)
            rotate_bone_char_space(arm_obj, "Head", -20.0, 14.0, 10.0)
            pose_leg(arm_obj, "L", -1.0, 52.0, 56.0, splay_deg=22.0)
            pose_leg(arm_obj, "R",  1.0, -12.0, 48.0, splay_deg=22.0)
            aim_bone_char_dir(arm_obj, "UpperArm.L", (-0.76, -0.25, 0.52))
            aim_bone_char_dir(arm_obj, "ForeArm.L",  (-0.62, 0.22, 0.68))
            aim_bone_char_dir(arm_obj, "UpperArm.R", ( 0.72, -0.18, 0.56))
            aim_bone_char_dir(arm_obj, "ForeArm.R",  ( 0.58, 0.28, 0.64))

    bpy.context.view_layer.update()


# =====================================================================
# 5. 与 3D 武装战车 100% 统一的三阶赛璐璐着色 + Freestyle 外部墨线 + 30° 俯视渲染
# =====================================================================
def apply_comic_cel_material(obj: bpy.types.Object, styled_img: bpy.types.Image | None, role: str):
    fallback_cols = {
        "zombie_shambler": (0.92, 0.48, 0.16, 1.0),
        "zombie_runner":   (0.84, 0.22, 0.22, 1.0),
        "zombie_riot":     (0.24, 0.36, 0.62, 1.0),
        "zombie_boomer":   (0.76, 0.84, 0.22, 1.0),
        "zombie_boss":     (0.68, 0.24, 0.28, 1.0),
    }
    base_col = fallback_cols.get(role, (0.65, 0.72, 0.64, 1.0))

    if not obj.data.materials:
        obj.data.materials.append(bpy.data.materials.new(obj.name + "_CelMat"))

    for mat in list(obj.data.materials):
        if not mat:
            continue
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "EASE"
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (0.66, 0.70, 0.82, 1.0)
        ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.32, (1.04, 1.02, 0.98, 1.0)
        e2 = ramp.color_ramp.elements.new(0.80)
        e2.color = (1.18, 1.14, 1.05, 1.0)

        mix_mul = nt.nodes.new("ShaderNodeMix")
        mix_mul.data_type = "RGBA"
        mix_mul.blend_type = "MULTIPLY"
        mix_mul.inputs["Factor"].default_value = 1.0
        emit = nt.nodes.new("ShaderNodeEmission")

        if styled_img is not None:
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = styled_img
            nt.links.new(tn.outputs["Color"], mix_mul.inputs[6])
        else:
            mix_mul.inputs[6].default_value = base_col

        nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
        nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix_mul.inputs[7])
        nt.links.new(mix_mul.outputs[2], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out_n.inputs["Surface"])


def setup_comic_render_stage(cell_size: int, height: float, ortho_pad: float):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = cell_size
    scene.render.resolution_y = cell_size
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.render.use_freestyle = False  # 改用 3D 反面外扩黑边 + 2D 抗锯齿外部描边（快 5 倍且永不断线！）

    world = bpy.data.worlds.new("ComicStageWorld")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.36, 0.42, 0.56, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.32

    sun_d = bpy.data.lights.new("KeySun", "SUN")
    sun_d.energy = 3.8
    sun_o = bpy.data.objects.new("KeySun", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(46), math.radians(-22), math.radians(-42))

    cam_d = bpy.data.cameras.new("IsoCam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = height * ortho_pad
    cam_o = bpy.data.objects.new("IsoCam", cam_d)
    scene.collection.objects.link(cam_o)
    dist = 10.0
    elev = math.radians(30.0)
    cam_o.location = (0.0, -dist * math.cos(elev), dist * math.sin(elev) + height * 0.48)
    cam_o.rotation_euler = (math.radians(60.0), 0.0, 0.0)
    scene.camera = cam_o
    return scene


def bake_one_zombie(
    role: str,
    glb_path: Path | None,
    yaw_deg: float,
    cell_size: int,
    atlas_out_dir: Path,
    preview_out_dir: Path,
    fast_preview: bool,
) -> Path:
    spec = ROLE_SPECS[role]
    bpy.ops.wm.read_factory_settings(use_empty=True)

    if glb_path is not None:
        obj, styled_img = import_and_normalize_glb(role, glb_path, spec["height"], spec["tris"], yaw_deg)
    else:
        obj = build_proxy_humanoid(role, spec["height"])
        styled_img = None

    lm = measure_body_landmarks(obj)
    arm_obj = create_humanoid_rig(obj, lm)
    bind_mesh_to_rig(obj, arm_obj, lm)
    apply_comic_cel_material(obj, styled_img, role)
    add_inverted_hull_outline(obj, spec["outline_3d"] * lm["H"])

    if spec["boss_hammer"]:
        attach_boss_ibeam_hammer(arm_obj, lm, spec["outline_3d"])

    scene = setup_comic_render_stage(cell_size, lm["H"], spec["ortho_pad"])

    # 转盘根空物体：旋转它即可精确转遍 8 方向而不干扰骨骼内部局部坐标
    turntable = bpy.data.objects.new("TurntableRoot", None)
    bpy.context.scene.collection.objects.link(turntable)
    turntable.rotation_mode = "XYZ"
    arm_obj.parent = turntable

    tmp_png = preview_out_dir / f"_tmp_{role}.png"
    dirs_to_render = [0, 2, 4, 6] if fast_preview else list(range(8))
    frames_to_render = [0, 3, 8, 11] if fast_preview else list(range(FRAMES_PER_DIR))

    if fast_preview:
        # 4 行（东/北/西/南）× 4 列（左迈步/右迈步/重砸冲击/撞飞滞空）快速验收拼图
        pw, ph = cell_size * len(frames_to_render), cell_size * len(dirs_to_render)
        sheet = np.zeros((ph, pw, 4), dtype=np.float32)
        for r_idx, d_idx in enumerate(dirs_to_render):
            turntable.rotation_euler = (0.0, 0.0, math.radians(-DIR_YAWS_DEG[d_idx]))
            for c_idx, f_idx in enumerate(frames_to_render):
                apply_role_frame_pose(arm_obj, role, f_idx, lm["H"])
                scene.render.filepath = str(tmp_png)
                bpy.ops.render.render(write_still=True)
                im = bpy.data.images.load(str(tmp_png), check_existing=False)
                px = np.empty(cell_size * cell_size * 4, dtype=np.float32)
                im.pixels.foreach_get(px)
                bpy.data.images.remove(im)
                tile = add_2d_comic_outer_ink(px.reshape((cell_size, cell_size, 4)), spec["outline_2d"])
                row_bot = (len(dirs_to_render) - 1 - r_idx) * cell_size
                sheet[row_bot : row_bot + cell_size, c_idx * cell_size : (c_idx + 1) * cell_size, :] = tile

        # 垫深灰沥青背景保存质检预览
        bg = np.array([0.16, 0.18, 0.22, 1.0], dtype=np.float32)
        a = sheet[..., 3:4]
        comp = np.empty_like(sheet)
        comp[..., :3] = sheet[..., :3] * a + bg[:3] * (1.0 - a)
        comp[..., 3] = 1.0
        dest = preview_out_dir / f"{role}_preview_4x4.png"
        out_im = bpy.data.images.new(role + "_prev", width=pw, height=ph, alpha=True)
        out_im.pixels.foreach_set(comp.ravel())
        out_im.filepath_raw = str(dest)
        out_im.file_format = "PNG"
        out_im.save()
        if tmp_png.exists():
            tmp_png.unlink()
        print(f"🖼️ [{role}] 4向×4关键帧质检图已保存 -> {dest}")
        return dest

    # 正式烘焙：8 方向 × 12 帧 = 96 帧排入 10×10 网格 @ cell_size -> 2048×2048 POT 图集！
    atlas = np.zeros((ATLAS_SIZE, ATLAS_SIZE, 4), dtype=np.float32)
    preview_4x4 = np.zeros((cell_size * 4, cell_size * 4, 4), dtype=np.float32)
    prev_dirs = {0: 0, 2: 1, 4: 2, 6: 3}
    prev_frames = {0: 0, 3: 1, 8: 2, 11: 3}

    for d_idx in range(8):
        turntable.rotation_euler = (0.0, 0.0, math.radians(-DIR_YAWS_DEG[d_idx]))
        for f_idx in range(FRAMES_PER_DIR):
            apply_role_frame_pose(arm_obj, role, f_idx, lm["H"])
            scene.render.filepath = str(tmp_png)
            bpy.ops.render.render(write_still=True)
            im = bpy.data.images.load(str(tmp_png), check_existing=False)
            px = np.empty(cell_size * cell_size * 4, dtype=np.float32)
            im.pixels.foreach_get(px)
            bpy.data.images.remove(im)
            tile = add_2d_comic_outer_ink(px.reshape((cell_size, cell_size, 4)), spec["outline_2d"])

            linear_idx = d_idx * FRAMES_PER_DIR + f_idx
            col = linear_idx % GRID_COLS
            row_from_top = linear_idx // GRID_COLS
            y0 = ATLAS_SIZE - (row_from_top + 1) * cell_size
            x0 = col * cell_size
            atlas[y0 : y0 + cell_size, x0 : x0 + cell_size, :] = tile

            if d_idx in prev_dirs and f_idx in prev_frames:
                pr = 3 - prev_dirs[d_idx]
                pc = prev_frames[f_idx]
                preview_4x4[pr * cell_size : (pr + 1) * cell_size, pc * cell_size : (pc + 1) * cell_size, :] = tile

    atlas_out_dir.mkdir(parents=True, exist_ok=True)
    atlas_path = atlas_out_dir / f"{role}_8dir_atlas.png"
    out_im = bpy.data.images.new(role + "_atlas", width=ATLAS_SIZE, height=ATLAS_SIZE, alpha=True)
    out_im.pixels.foreach_set(atlas.ravel())
    out_im.filepath_raw = str(atlas_path)
    out_im.file_format = "PNG"
    out_im.save()

    # 同步导出带深灰底的 4向×4关键帧肉眼质检图
    bg = np.array([0.16, 0.18, 0.22, 1.0], dtype=np.float32)
    a = preview_4x4[..., 3:4]
    comp = np.empty_like(preview_4x4)
    comp[..., :3] = preview_4x4[..., :3] * a + bg[:3] * (1.0 - a)
    comp[..., 3] = 1.0
    prev_path = preview_out_dir / f"{role}_preview_4x4.png"
    p_im = bpy.data.images.new(role + "_prev", width=cell_size * 4, height=cell_size * 4, alpha=True)
    p_im.pixels.foreach_set(comp.ravel())
    p_im.filepath_raw = str(prev_path)
    p_im.file_format = "PNG"
    p_im.save()

    if tmp_png.exists():
        tmp_png.unlink()

    print(f"📦 [{role}] 2048×2048 8向12帧图集已导出 -> {atlas_path}")
    return atlas_path


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[2]
    z_out_dir = repo_root / "tools" / "ai3d" / "out" / "zombies"
    z_out_dir.mkdir(parents=True, exist_ok=True)
    unity_atlas_dir = repo_root / "Assets" / "Mori" / "ForestSlice" / "Resources" / "ForestArt" / "ZombieAtlases"

    yaw_map: Dict[str, float] = {k: 180.0 for k in ROLE_SPECS}
    for item in args.yaw_overrides:
        if ":" in item:
            k, v = item.split(":", 1)
            yaw_map[k] = float(v)

    if args.dry_run_proxy:
        bake_one_zombie(
            role="zombie_boss",
            glb_path=None,
            yaw_deg=180.0,
            cell_size=args.cell_size,
            atlas_out_dir=z_out_dir,
            preview_out_dir=z_out_dir,
            fast_preview=True,
        )
        print("✅ --dry-run-proxy 干跑通过！Blender 5.2 自动绑骨 + 3D巨锤 + 赛璐璐墨线渲染全链路正常。")
        return 0

    targets = list(ROLE_SPECS.keys()) if args.all else args.only
    if not targets:
        print("请指定 --all / --only <name...> 或 --dry-run-proxy")
        return 1

    baked = []
    for role in targets:
        if role not in ROLE_SPECS:
            print(f"⚠️ 未知兵种: {role}")
            continue
        glb_path = z_out_dir / f"{role}_raw.glb"
        if not glb_path.is_file():
            print(f"⚠️ 缺少 GLB，跳过: {glb_path}")
            continue
        out_p = bake_one_zombie(role, glb_path, yaw_map[role], args.cell_size, unity_atlas_dir, z_out_dir, args.fast_preview)
        baked.append((role, str(out_p)))

    if baked and not args.fast_preview:
        meta = {
            "atlasSize": ATLAS_SIZE,
            "cellSize": args.cell_size,
            "gridCols": GRID_COLS,
            "gridRows": GRID_ROWS,
            "directions": 8,
            "framesPerDir": FRAMES_PER_DIR,
            "walkFrames": WALK_FRAMES,
            "attackFrames": ATTACK_FRAMES,
            "tumbleFrames": TUMBLE_FRAMES,
            "roles": [r for r, _ in baked],
            "pivotY": {
                r: round(0.5 - (0.48 * math.cos(math.radians(30.0))) / ROLE_SPECS[r]["ortho_pad"], 4)
                for r, _ in baked
            },
        }
        meta_path = unity_atlas_dir / "zombie_atlas_manifest.json"
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"📝 已写入图集清单 -> {meta_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
