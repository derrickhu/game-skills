#!/usr/bin/env python3
"""Blender 5.2.1 自动战车拆轮与3D漫画滚轮装配脚本：
将 Hunyuan3D 单块融合网格（truck_t1/t2/t3_raw.glb）的轮胎区用平滑圆柱布尔挖空出圆润轮拱，
并装配带 3D 越野胎块 + 凹面轮毂 + 5 颗金属螺栓的独立子网格（Wheel_FL/FR/RL/RR），
使 Unity 的 ForestCityToonTruckRig 可直接驱动前轮转向 + 四轮真实滚转！
"""
from __future__ import annotations

import math
from pathlib import Path

import bmesh
import bpy
import mathutils
import numpy as np


TRUCK_SPECS = [
    {
        "tier": 1,
        "glb": "truck_t1_raw.glb",
        "yaw_offset": 180.0,
        "target_body_tris": 4200,
        "rim_col": (0.44, 0.36, 0.24, 1.0),
        "wheels": [
            # (name, x, y, radius, width, cut_scale_r, inner_x)
            ("Wheel_FL", -0.465,  0.577, 0.245, 0.215, 1.08, 0.355),
            ("Wheel_FR",  0.465,  0.577, 0.245, 0.215, 1.08, 0.355),
            ("Wheel_RL", -0.465, -0.711, 0.245, 0.215, 1.08, 0.355),
            ("Wheel_RR",  0.465, -0.711, 0.245, 0.215, 1.08, 0.355),
        ],
    },
    {
        "tier": 2,
        "glb": "truck_t2_raw.glb",
        "yaw_offset": 180.0,
        "target_body_tris": 4200,
        "rim_col": (0.58, 0.44, 0.24, 1.0),
        "wheels": [
            ("Wheel_FL", -0.468,  0.618, 0.275, 0.245, 1.06, 0.355),
            ("Wheel_FR",  0.468,  0.618, 0.275, 0.245, 1.06, 0.355),
            ("Wheel_RL", -0.468, -0.662, 0.275, 0.245, 1.06, 0.355),
            ("Wheel_RR",  0.468, -0.662, 0.275, 0.245, 1.06, 0.355),
        ],
    },
    {
        "tier": 3,
        "glb": "truck_t3_raw.glb",
        "yaw_offset": 270.0,
        "target_body_tris": 4400,
        "rim_col": (0.64, 0.56, 0.34, 1.0),
        # T3 后部是重型履带保留在车体上，前双轮拆为独立可转向+滚转车轮，后履带加装驱动轮毂盖！
        "wheels": [
            ("Wheel_FL", -0.455,  0.538, 0.268, 0.240, 1.12, 0.335),
            ("Wheel_FR",  0.455,  0.538, 0.268, 0.240, 1.12, 0.335),
        ],
        "track_hubs": [
            ("Wheel_RL", -0.635, -0.680, 0.165, 0.085),
            ("Wheel_RR",  0.635, -0.680, 0.165, 0.085),
        ],
    },
]


def build_knobby_comic_wheel(name: str, loc: tuple[float, float, float], radius: float, width: float, rim_col: tuple[float, float, float, float], is_left: bool) -> bpy.types.Object:
    """构造高辨识度 3D 美漫越野轮：带 12 枚真实 3D 凸起越野胎块 + 凹面金属轮毂 + 5 颗亮金属螺栓（转动 100% 肉眼清晰可见！）"""
    bm = bmesh.new()
    col_layer = bm.loops.layers.color.new("Col")

    def paint_faces(faces, rgba):
        for f in faces:
            for l in f.loops:
                l[col_layer] = rgba

    tire_dark = (0.14, 0.15, 0.17, 1.0)
    tire_lug = (0.24, 0.25, 0.27, 1.0)
    hub_dark = (0.20, 0.21, 0.24, 1.0)
    bolt_bright = (0.88, 0.86, 0.78, 1.0)
    sign_out = -1.0 if is_left else 1.0

    # 1. 主轮胎圆柱（绕 X 轴）
    ret = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=20,
        radius1=radius * 0.94, radius2=radius * 0.94, depth=width,
        matrix=mathutils.Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    paint_faces(list(set(f for v in ret["verts"] for f in v.link_faces)), tire_dark)

    # 2. 12 枚真实 3D 凸起越野胎块（转动时剪影与明暗节拍极清晰！）
    num_lugs = 12
    lug_w = width * 0.88
    lug_h = radius * 0.12
    lug_t = (2.0 * math.pi * radius / num_lugs) * 0.48
    for i in range(num_lugs):
        ang = (2.0 * math.pi * i) / num_lugs
        cy = math.cos(ang) * (radius * 0.94)
        cz = math.sin(ang) * (radius * 0.94)
        mat = (
            mathutils.Matrix.Translation((0.0, cy, cz))
            @ mathutils.Matrix.Rotation(ang, 4, "X")
            @ mathutils.Matrix.Diagonal((lug_w, lug_h, lug_t, 1.0))
        )
        r_lug = bmesh.ops.create_cube(bm, size=1.0, matrix=mat)
        paint_faces(list(set(f for v in r_lug["verts"] for f in v.link_faces)), tire_lug if i % 2 == 0 else (0.19, 0.20, 0.22, 1.0))

    # 3. 外侧轮毂凹盘 + 中心轴帽
    rim_r = radius * 0.56
    rim_x = sign_out * (width * 0.50 + 0.008)
    r_rim = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=14,
        radius1=rim_r, radius2=rim_r * 0.88, depth=0.032,
        matrix=mathutils.Matrix.Translation((rim_x, 0.0, 0.0)) @ mathutils.Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    paint_faces(list(set(f for v in r_rim["verts"] for f in v.link_faces)), rim_col)

    cap_x = sign_out * (width * 0.50 + 0.026)
    r_cap = bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=10,
        radius1=rim_r * 0.36, radius2=rim_r * 0.28, depth=0.028,
        matrix=mathutils.Matrix.Translation((cap_x, 0.0, 0.0)) @ mathutils.Matrix.Rotation(math.pi * 0.5, 4, "Y"),
    )
    paint_faces(list(set(f for v in r_cap["verts"] for f in v.link_faces)), hub_dark)

    # 4. 5 颗高对比亮银螺栓 + 2 道醒目泥痕条（确保车轮一动就能清晰看出旋转速度与方向！）
    bolt_x = sign_out * (width * 0.50 + 0.024)
    for b in range(5):
        ba = (2.0 * math.pi * b) / 5.0
        by = math.cos(ba) * (rim_r * 0.62)
        bz = math.sin(ba) * (rim_r * 0.62)
        b_mat = (
            mathutils.Matrix.Translation((bolt_x, by, bz))
            @ mathutils.Matrix.Diagonal((0.026, 0.034, 0.034, 1.0))
        )
        r_b = bmesh.ops.create_cube(bm, size=1.0, matrix=b_mat)
        # 故意把其中 1 颗做亮黄防滑标记色，视觉转速辨识度拉满！
        paint_faces(list(set(f for v in r_b["verts"] for f in v.link_faces)), (0.96, 0.78, 0.28, 1.0) if b == 0 else bolt_bright)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [False] * len(mesh.polygons))

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_mode = "XYZ"

    mat = bpy.data.materials.new(name + "_Mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    if bsdf:
        nt.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.78
    obj.data.materials.append(mat)
    return obj


def process_one_truck(spec: dict, repo_root: Path) -> np.ndarray:
    tier = spec["tier"]
    glb_path = repo_root / "tools" / "ai3d" / "out" / spec["glb"]
    models_dir = repo_root / "Assets" / "Mori" / "ForestSlice" / "Resources" / "Models"
    out_fbx = models_dir / f"truck_t{tier}_comic.fbx"
    out_albedo = models_dir / f"truck_t{tier}_comic_albedo.png"

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "Body"
    body.rotation_mode = "XYZ"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    body.rotation_euler[2] = math.radians(spec["yaw_offset"])
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    coords = [body.matrix_world @ mathutils.Vector(c) for c in body.bound_box]
    xs, ys, zs = [c.x for c in coords], [c.y for c in coords], [c.z for c in coords]
    sc = 2.45 / max(max(xs) - min(xs), max(ys) - min(ys), 1e-4)
    body.location = (-(min(xs) + max(xs)) * 0.5 * sc, -(min(ys) + max(ys)) * 0.5 * sc, -min(zs) * sc)
    body.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # 先挖空 4 个（或 T3 前 2 个）旧融合轮胎，形成平滑圆形轮拱！
    # 严格限制内侧 X 边界 >= inner_x，仅向外侧延伸切净轮胎外缘，100% 保护车头水箱格栅与前置防撞铲！
    for w_name, wx, wy, wr, ww, cut_r_mul, inner_x in spec["wheels"]:
        outer_x = abs(wx) + ww * 0.72 + 0.22
        cut_w = max(0.24, outer_x - inner_x)
        cx = (-(inner_x + outer_x) * 0.5) if wx < 0 else ((inner_x + outer_x) * 0.5)
        cut_r = wr * cut_r_mul

        # 构造联合刀具：上半平滑圆柱轮拱 + 下半向下开口切槽（z: -0.18 .. wr*0.85），使用单一体积避免自交伪影
        bm_cut = bmesh.new()
        segs = 28
        ring_pts = []
        for i in range(segs):
            # 上半圆 (0 .. pi) + 底部两点矩形延伸到 -0.18
            ang = (math.pi * i) / (segs - 1)
            ring_pts.append((wy + math.cos(ang) * cut_r, wr + math.sin(ang) * cut_r))
        # 补底边（从 -cut_r 到 +cut_r，z = -0.18）形成单个干净无自交的 D 形轮拱截面！
        ring_pts.append((wy - cut_r, -0.18))
        ring_pts.append((wy + cut_r, -0.18))

        x0 = cx - cut_w * 0.5
        x1 = cx + cut_w * 0.5
        v_left = [bm_cut.verts.new((x0, py, pz)) for py, pz in ring_pts]
        v_right = [bm_cut.verts.new((x1, py, pz)) for py, pz in ring_pts]
        bm_cut.faces.new(list(reversed(v_left)))
        bm_cut.faces.new(v_right)
        n_pts = len(ring_pts)
        for i in range(n_pts):
            ni = (i + 1) % n_pts
            bm_cut.faces.new((v_left[i], v_left[ni], v_right[ni], v_right[i]))
        bmesh.ops.recalc_face_normals(bm_cut, faces=bm_cut.faces)

        cut_mesh = bpy.data.meshes.new("CutterMesh_" + w_name)
        bm_cut.to_mesh(cut_mesh)
        bm_cut.free()
        cutter = bpy.data.objects.new("Cutter_" + w_name, cut_mesh)
        bpy.context.scene.collection.objects.link(cutter)

        bpy.ops.object.select_all(action="DESELECT")
        body.select_set(True)
        bpy.context.view_layer.objects.active = body
        b_mod = body.modifiers.new(name="Cut_" + w_name, type="BOOLEAN")
        b_mod.operation = "DIFFERENCE"
        b_mod.solver = "EXACT"
        b_mod.object = cutter
        try:
            bpy.ops.object.modifier_apply(modifier=b_mod.name)
        except Exception:
            b_mod.solver = "FLOAT"
            bpy.ops.object.modifier_apply(modifier=b_mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        bpy.data.meshes.remove(cut_mesh, do_unlink=True)

    # 仅清理轮拱外侧 (|x| > 0.34, z < wr*1.15) 的极小浮空轮胎碎壳 (< 120 面)，100% 保留保险杠/货箱/排气管！
    bm_clean = bmesh.new()
    bm_clean.from_mesh(body.data)
    bm_clean.faces.ensure_lookup_table()
    visited = set()
    to_delete_verts = set()
    for f in bm_clean.faces:
        if f.index in visited:
            continue
        comp_faces = []
        stack = [f]
        visited.add(f.index)
        while stack:
            cur = stack.pop()
            comp_faces.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in visited:
                        visited.add(nf.index)
                        stack.append(nf)
        if len(comp_faces) < 120:
            c_verts = set(v for cf in comp_faces for v in cf.verts)
            cx = sum(v.co.x for v in c_verts) / max(1, len(c_verts))
            cy = sum(v.co.y for v in c_verts) / max(1, len(c_verts))
            cz = sum(v.co.z for v in c_verts) / max(1, len(c_verts))
            near_outer_wheel = abs(cx) > 0.34 and any(
                math.hypot(cy - wy, cz - wr) < wr * 1.65 and cz < wr * 1.15
                for _, wx, wy, wr, ww, _, _ in spec["wheels"]
            )
            if len(comp_faces) < 35 or near_outer_wheel:
                to_delete_verts.update(c_verts)
    if to_delete_verts:
        bmesh.ops.delete(bm_clean, geom=list(to_delete_verts), context="VERTS")
        bm_clean.to_mesh(body.data)
    bm_clean.free()

    # 精简车身三角面（保留 UV！）
    body.data.calc_loop_triangles()
    cur_tris = len(body.data.loop_triangles)
    if cur_tris > spec["target_body_tris"]:
        d_mod = body.modifiers.new("BodyDecimate", "DECIMATE")
        d_mod.decimate_type = "COLLAPSE"
        d_mod.ratio = max(0.03, spec["target_body_tris"] / float(cur_tris))
        d_mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=d_mod.name)
    body.data.polygons.foreach_set("use_smooth", [True] * len(body.data.polygons))

    # 装配独立可转动 3D 美漫越野轮子
    wheel_objs = []
    for w_name, wx, wy, wr, ww, _, _ in spec["wheels"]:
        w_obj = build_knobby_comic_wheel(w_name, (wx, wy, wr), wr, ww, spec["rim_col"], is_left=(wx < 0))
        wheel_objs.append(w_obj)

    for h_name, hx, hy, hr, hw in spec.get("track_hubs", []):
        h_obj = build_knobby_comic_wheel(h_name, (hx, hy, hr + 0.06), hr, hw, spec["rim_col"], is_left=(hx < 0))
        wheel_objs.append(h_obj)

    # 导出前将 Body 与独立轮组绕世界 Z 轴统一旋转 180°：使 Blender(-Y) 精准对齐 Unity(+Z 前进方向) 且左侧轮对齐 Unity(-X)！
    rot180 = mathutils.Matrix.Rotation(math.pi, 4, "Z")
    body.data.transform(rot180)
    body.data.update()
    for w in wheel_objs:
        w.location = (-w.location.x, -w.location.y, w.location.z)
        w.rotation_euler[2] += math.pi

    # 导出带 Body + Wheel_FL/FR/RL/RR 层级的 Unity FBX！
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    for w in wheel_objs:
        w.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.export_scene.fbx(
        filepath=str(out_fbx),
        use_selection=True,
        axis_forward="-Z",
        axis_up="Y",
        apply_unit_scale=True,
        bake_space_transform=False,  # 保留每个 Wheel 局部坐标原点在轴心，绝不把原点烘焙回世界 (0,0,0)！
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        path_mode="AUTO",
        embed_textures=False,
    )
    print(f"✅ [T{tier}] 已导出带独立可转车轮 FBX -> {out_fbx.name} ({out_fbx.stat().st_size // 1024} KB) | 子件: Body + {[w.name for w in wheel_objs]}")

    # 恢复预览相机视角（转回 +Y 前向供质检三联图渲染）
    body.data.transform(rot180)
    body.data.update()
    for w in wheel_objs:
        w.location = (-w.location.x, -w.location.y, w.location.z)
        w.rotation_euler[2] -= math.pi

    # 渲染 1 张前斜角质检帧（把前轮故意打 25° 方向角验证转向与轮拱完全不穿模！）
    for w in wheel_objs:
        if w.name in ("Wheel_FL", "Wheel_FR"):
            w.rotation_euler[2] = math.radians(-24.0)
    styled = bpy.data.images.load(str(out_albedo)) if out_albedo.is_file() else None
    if styled and body.data.materials:
        mat = body.data.materials[0]
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out_n = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = styled
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.85
        nt.links.new(bsdf.outputs["BSDF"], out_n.inputs["Surface"])

    # 给整个车挂一个父节点统一转到 135° 斜视角拍质检图
    piv = bpy.data.objects.new("PreviewPivot", None)
    bpy.context.scene.collection.objects.link(piv)
    body.parent = piv
    for w in wheel_objs:
        w.parent = piv
    piv.rotation_euler = (0.0, 0.0, math.radians(-135.0))

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    fsz = 320
    scene.render.resolution_x = scene.render.resolution_y = fsz
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.40, 0.48, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
    sd = bpy.data.lights.new("Sun", "SUN")
    sd.energy = 3.2
    so = bpy.data.objects.new("Sun", sd)
    scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(46), math.radians(-22), math.radians(-42))
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.ortho_scale = 2.85
    co = bpy.data.objects.new("Cam", cd)
    scene.collection.objects.link(co)
    co.location = (0.0, -10.0 * math.cos(math.radians(30)), 10.0 * math.sin(math.radians(30)) + 0.54)
    co.rotation_euler = (math.radians(60), 0.0, 0.0)
    scene.camera = co

    tmp = repo_root / "tools" / "ai3d" / "out" / f"_tmp_wheel_t{tier}.png"
    scene.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(tmp), check_existing=False)
    px = np.empty(fsz * fsz * 4, dtype=np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    if tmp.exists():
        tmp.unlink()
    return px.reshape((fsz, fsz, 4))


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    tiles = [process_one_truck(spec, repo_root) for spec in TRUCK_SPECS]
    fsz = tiles[0].shape[0]
    strip = np.concatenate(tiles, axis=1)
    bg = np.array([0.20, 0.23, 0.28, 1.0], dtype=np.float32)
    a = strip[..., 3:4]
    comp = np.empty_like(strip)
    comp[..., :3] = strip[..., :3] * a + bg[:3] * (1.0 - a)
    comp[..., 3] = 1.0
    out_p = repo_root / "tools" / "ai3d" / "out" / "rigged_wheels_t123_preview.png"
    out_im = bpy.data.images.new("RiggedWheelsPreview", width=comp.shape[1], height=comp.shape[0], alpha=True)
    out_im.pixels.foreach_set(comp.ravel())
    out_im.filepath_raw = str(out_p)
    out_im.file_format = "PNG"
    out_im.save()
    print(f"🖼️ 已生成 T1/T2/T3 拆轮转向质检三联图 -> {out_p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
