#!/usr/bin/env python3
"""Blender 5.2.1 自动化战车 3D 风格化与双路线产出脚本（同时产出 B1 实时 FBX + B2 32向漫画转盘！）。

用法 1 — 处理 Colab Hunyuan3D 生成的 .glb：
  /Applications/Blender.app/Contents/MacOS/Blender --background \
    --python tools/ai3d/process_truck_3d_poc.py -- \
    --input tools/ai3d/out/truck_t1_raw.glb \
    --tier 1 \
    --yaw-offset 0 \
    --target-tris 4800

用法 2 — 自检模式（用内置测试皮卡网格走完 B1 FBX + B2 32向转盘 + 4向预览图全流程，不覆盖游戏正式目录）：
  /Applications/Blender.app/Contents/MacOS/Blender --background \
    --python tools/ai3d/process_truck_3d_poc.py -- \
    --self-test

输出资产：
  - B1 (Unity 实时 3D 离屏舞台):
      Assets/Mori/ForestSlice/Resources/Models/truck_t{tier}_comic.fbx
      Assets/Mori/ForestSlice/Resources/Models/truck_t{tier}_comic_albedo.png
  - B2 (Unity 32向 2:1 等距漫画转盘图集，2048x1024 = 8x4 x 256px):
      Assets/Mori/ForestSlice/Resources/ForestArt/truck_t{tier}_turntable32.png
  - 预览质检图（4 方向特写拼图，一眼核对车头朝向与描边质感）：
      tools/ai3d/out/truck_t{tier}_preview_4views.png
"""
from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path

import bpy
import mathutils
import numpy as np


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []
    ap = argparse.ArgumentParser(description="Blender 5.2.1 战车 AI-3D 后处理 (B1 FBX + B2 32向转盘)")
    ap.add_argument("--input", default="", help="输入 .glb / .fbx / .obj 路径")
    ap.add_argument("--tier", type=int, default=1, help="战车阶位 (1/2/3)")
    ap.add_argument("--yaw-offset", type=float, default=180.0, help="绕 Z 轴朝向微调角（度），Hunyuan3D 默认车头朝向相机(-Y)，旋转 180° 使车头精确朝向 Blender +Y（即 Unity +Z）")
    ap.add_argument("--target-tris", type=int, default=4800, help="B1 导出目标三角面数（移动端推荐 4000~6000）")
    ap.add_argument("--frame-size", type=int, default=256, help="B2 32向转盘单帧像素尺寸（默认 256 -> 2048x1024 图集）")
    ap.add_argument("--outline-thickness", type=float, default=2.2, help="4视角质检图外轮廓美漫粗黑墨线像素宽")
    ap.add_argument("--with-turntable", action="store_true", help="（可选）额外渲染 B2 32向漫画转盘图集（默认仅产 B1 实时 FBX + 4视角质检图）")
    ap.add_argument("--self-test", action="store_true", help="使用内置测试网格跑通全流程并输出到 tools/ai3d/out/selftest/")
    return ap.parse_args(argv)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def create_selftest_truck() -> bpy.types.Object:
    """构造一辆带车头防撞梁、驾驶室、货斗与四轮的测试皮卡，用于验证 Blender 5.2.1 全管线与朝向映射。"""
    parts = []

    def add_box(name, loc, scale, col):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
        obj = bpy.context.active_object
        obj.name = name
        obj.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        mat = bpy.data.materials.new(name + "_Mat")
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (*col, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.75
        obj.data.materials.append(mat)
        parts.append(obj)

    # 车头朝向 +Y（前灯亮黄，车尾货斗在 -Y）
    add_box("Chassis", (0.0, 0.0, 0.42), (1.12, 2.35, 0.36), (0.68, 0.56, 0.22))
    add_box("Hood", (0.0, 0.68, 0.68), (1.06, 0.82, 0.32), (0.76, 0.64, 0.24))
    add_box("Cabin", (0.0, -0.02, 0.98), (1.04, 0.80, 0.62), (0.72, 0.60, 0.22))
    add_box("Windshield", (0.0, 0.39, 1.02), (0.86, 0.08, 0.34), (0.52, 0.72, 0.78))
    add_box("BedLeft", (-0.48, -0.78, 0.74), (0.12, 0.80, 0.34), (0.62, 0.50, 0.20))
    add_box("BedRight", (0.48, -0.78, 0.74), (0.12, 0.80, 0.34), (0.62, 0.50, 0.20))
    add_box("FrontRam", (0.0, 1.24, 0.48), (1.28, 0.20, 0.44), (0.34, 0.32, 0.30))
    add_box("HeadlightL", (-0.36, 1.11, 0.68), (0.20, 0.08, 0.16), (1.0, 0.86, 0.36))
    add_box("HeadlightR", (0.36, 1.11, 0.68), (0.20, 0.08, 0.16), (1.0, 0.86, 0.36))
    add_box("CrateRoof", (0.0, -0.02, 1.44), (0.64, 0.56, 0.30), (0.72, 0.48, 0.26))
    for wx in (-0.60, 0.60):
        for wy in (-0.72, 0.72):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.30, depth=0.22, location=(wx, wy, 0.30), rotation=(0.0, math.pi * 0.5, 0.0))
            w = bpy.context.active_object
            mat = bpy.data.materials.new("Tire_Mat")
            mat.use_nodes = True
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf:
                bsdf.inputs["Base Color"].default_value = (0.16, 0.16, 0.18, 1.0)
            w.data.materials.append(mat)
            parts.append(w)

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    truck = bpy.context.active_object
    truck.name = "SelfTestTruck"
    return truck


def import_mesh(input_path: Path) -> bpy.types.Object:
    ext = input_path.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(input_path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(input_path))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(input_path))
    else:
        raise ValueError(f"不支持的模型格式: {ext}")

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise RuntimeError(f"未在 {input_path} 中找到任何 Mesh 对象")

    bpy.ops.object.select_all(action="DESELECT")
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.active_object
    # 关键修复：glTF 导入器默认使用 QUATERNION 旋转模式，必须强制切回 XYZ 才能让 rotation_euler 生效！
    obj.rotation_mode = "XYZ"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def normalize_truck(obj: bpy.types.Object, yaw_offset_deg: float, target_tris: int) -> None:
    """将模型规范化到统一世界尺度（最大水平长 = 2.45m、底面贴齐 Z=0、车头朝 +Y）并智能减面。"""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.rotation_mode = "XYZ"

    if abs(yaw_offset_deg) > 1e-4:
        obj.rotation_euler[2] += math.radians(yaw_offset_deg)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    # 自动判定车体主轴：若模型宽度 > 长度且未手动指定偏角，保留 yaw_offset 控制权，仅缩放最大水平边至 2.45m
    coords = [obj.matrix_world @ mathutils.Vector(corner) for corner in obj.bound_box]
    xs = [c.x for c in coords]
    ys = [c.y for c in coords]
    zs = [c.z for c in coords]
    cx, cy, min_z = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, min(zs)
    span_xy = max(max(xs) - min(xs), max(ys) - min(ys), 1e-4)
    scale = 2.45 / span_xy

    obj.location = (-cx * scale, -cy * scale, -min_z * scale)
    obj.scale = (scale, scale, scale)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # 统计三角面并在超标时塌陷减面（保留 UV！）
    mesh = obj.data
    mesh.calc_loop_triangles()
    cur_tris = len(mesh.loop_triangles)
    print(f"📐 规范化后尺寸: {tuple(round(v, 3) for v in obj.dimensions)} | 原始三角面: {cur_tris}")
    if target_tris > 0 and cur_tris > target_tris:
        ratio = max(0.02, min(1.0, target_tris / float(cur_tris)))
        mod = obj.modifiers.new(name="MobileDecimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        mesh.calc_loop_triangles()
        print(f"✂️ 减面完成: {cur_tris} -> {len(mesh.loop_triangles)} tris (ratio={ratio:.3f})")

    # 统一平滑着色，便于 Unity Inverted-Hull 描边连续无裂缝
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))


def extract_and_stylize_albedo(obj: bpy.types.Object, out_albedo_png: Path) -> bpy.types.Image | None:
    """提取 GLB 中的基础色贴图，做轻度提亮增饱和（对齐营地/街道美漫色盘），并存为 Unity 侧边 PNG。"""
    src_img = None
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image is not None:
                src_img = node.image
                break
        if src_img is not None:
            break

    if src_img is None:
        return None

    w, h = src_img.size[0], src_img.size[1]
    if w == 0 or h == 0:
        return None

    px = np.empty(w * h * 4, dtype=np.float32)
    src_img.pixels.foreach_get(px)
    rgba = px.reshape((h, w, 4))

    # 美漫风格化调色：微提暗部（轻去脏阴影）+ 增强暖色饱和度 +16%
    rgb = np.clip(rgba[..., :3], 0.0, 1.0)
    luma = rgb[..., 0:1] * 0.299 + rgb[..., 1:2] * 0.587 + rgb[..., 2:3] * 0.114
    rgb = np.clip(luma + (rgb - luma) * 1.18, 0.0, 1.0)
    rgb = np.clip(np.power(rgb, 0.94) * 1.04, 0.0, 1.0)
    rgba[..., :3] = rgb

    styled = bpy.data.images.new("TruckComicAlbedo", width=w, height=h, alpha=True)
    styled.pixels.foreach_set(rgba.ravel())
    out_albedo_png.parent.mkdir(parents=True, exist_ok=True)
    styled.filepath_raw = str(out_albedo_png)
    styled.file_format = "PNG"
    styled.save()
    print(f"🎨 已导出美漫风格化贴图 -> {out_albedo_png} ({w}x{h})")
    return styled


def export_b1_fbx(obj: bpy.types.Object, out_fbx: Path, out_glb: Path) -> None:
    """导出 B1 实时 3D 模型（Unity 原生 FBX + 预览 GLB）。"""
    out_fbx.parent.mkdir(parents=True, exist_ok=True)
    out_glb.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    bpy.ops.export_scene.fbx(
        filepath=str(out_fbx),
        use_selection=True,
        axis_forward="Z",
        axis_up="Y",
        apply_unit_scale=True,
        bake_space_transform=True,
        mesh_smooth_type="FACE",
        add_leaf_bones=False,
        path_mode="AUTO",
        embed_textures=False,
    )
    print(f"📦 [B1] 已导出 Unity 原生 FBX -> {out_fbx}")

    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        use_selection=True,
        export_format="GLB",
    )
    print(f"📦 [B1] 已导出预览 GLB -> {out_glb}")


def apply_comic_cel_and_outline_for_b2(obj: bpy.types.Object, styled_img: bpy.types.Image | None, outline_thickness: float) -> None:
    """为 B2 离线转盘渲染套用 3 阶美漫赛璐璐着色 + Solidify 反法线纯黑描边壳。"""
    # 1. 把所有现有材质改造为 3 阶美漫赛璐璐 Shader（ShaderToRGB -> Constant/Ease ColorRamp -> Emission，100% 复刻 MoriComicToon！）
    for mat in list(obj.data.materials):
        if mat is None:
            continue
        mat.use_nodes = True
        nt = mat.node_tree

        # 提取原色或贴图
        base_col = (0.78, 0.66, 0.28, 1.0)
        tex_img = styled_img
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image is not None and tex_img is None:
                tex_img = n.image
            elif n.type == "BSDF_PRINCIPLED":
                base_col = tuple(n.inputs["Base Color"].default_value)

        nt.nodes.clear()
        out_node = nt.nodes.new("ShaderNodeOutputMaterial")
        out_node.location = (700, 0)

        diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
        diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        diff.location = (-320, 120)

        s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
        s2rgb.location = (-120, 120)

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (80, 120)
        if tex_img is not None:
            # 带 AI 漫画贴图的模型本身已含手绘明暗与墨线细节，使用柔和 3 阶美漫光比避免压黑细节！
            ramp.color_ramp.interpolation = "EASE"
            e0 = ramp.color_ramp.elements[0]
            e0.position = 0.0
            e0.color = (0.72, 0.75, 0.84, 1.0)  # 柔和冷蓝灰背光面
            e1 = ramp.color_ramp.elements[1]
            e1.position = 0.30
            e1.color = (1.04, 1.03, 1.00, 1.0)  # 透亮原画固有色
            e2 = ramp.color_ramp.elements.new(0.82)
            e2.color = (1.16, 1.13, 1.05, 1.0)  # 顶部暖阳微高光
        else:
            ramp.color_ramp.interpolation = "CONSTANT"
            e0 = ramp.color_ramp.elements[0]
            e0.position = 0.0
            e0.color = (0.46, 0.50, 0.64, 1.0)
            e1 = ramp.color_ramp.elements[1]
            e1.position = 0.34
            e1.color = (1.0, 1.0, 1.0, 1.0)
            e2 = ramp.color_ramp.elements.new(0.80)
            e2.color = (1.16, 1.12, 1.02, 1.0)

        mix_mul = nt.nodes.new("ShaderNodeMix")
        mix_mul.data_type = "RGBA"
        mix_mul.blend_type = "MULTIPLY"
        mix_mul.inputs["Factor"].default_value = 1.0
        mix_mul.location = (340, 40)

        emit = nt.nodes.new("ShaderNodeEmission")
        emit.location = (520, 40)

        if tex_img is not None:
            tex_node = nt.nodes.new("ShaderNodeTexImage")
            tex_node.image = tex_img
            tex_node.location = (60, -140)
            nt.links.new(tex_node.outputs["Color"], mix_mul.inputs[6])
        else:
            mix_mul.inputs[6].default_value = base_col

        nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
        nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix_mul.inputs[7])
        nt.links.new(mix_mul.outputs[2], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out_node.inputs["Surface"])

    # 2. 不再依赖 Solidify 反法线挤出（易在 AI 网格折角断线），改为 Blender 原生 Freestyle 矢量美漫粗黑墨线！
    _ = outline_thickness


def render_b2_turntable32(obj: bpy.types.Object, frame_size: int, out_sheet: Path, out_preview4: Path, has_texture: bool, outline_px: float, render_full_sheet: bool = False) -> None:
    """严格按 2:1 等距 30° 俯视正交相机，渲染 32 方向 (11.25°步进) 并无缝拼合 8x4 图集 + 4 视角质检图。"""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = frame_size
    scene.render.resolution_y = frame_size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"

    # 美漫墨线策略：
    # - AI 高模带手绘贴图：仅绘干脆的【外部大剪影墨线 (external_contour)】，保留内部丰富的手绘油桶/木箱/挡风玻璃细节不被黑线糊死！
    # - 无贴图几何模型：开启外轮廓 + 内部折线双线宽。
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = max(1.6, outline_px)
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(130.0)
    while len(fs.linesets) > 0:
        fs.linesets.remove(fs.linesets[0])

    ls_outer = fs.linesets.new("ComicOuterInk")
    ls_outer.select_silhouette = False if has_texture else True
    ls_outer.select_border = False
    ls_outer.select_contour = False
    ls_outer.select_crease = False
    ls_outer.select_external_contour = True
    ls_outer.select_material_boundary = False
    ls_outer.linestyle = bpy.data.linestyles.new("ComicOuterStyle")
    ls_outer.linestyle.color = (0.045, 0.038, 0.048)
    ls_outer.linestyle.thickness = max(1.8, outline_px * (frame_size / 256.0))
    ls_outer.linestyle.caps = "ROUND"

    if not has_texture:
        ls_inner = fs.linesets.new("ComicInnerInk")
        ls_inner.select_silhouette = False
        ls_inner.select_border = False
        ls_inner.select_contour = True
        ls_inner.select_crease = True
        ls_inner.select_external_contour = False
        ls_inner.select_material_boundary = False
        ls_inner.linestyle = bpy.data.linestyles.new("ComicInnerStyle")
        ls_inner.linestyle.color = (0.075, 0.065, 0.082)
        ls_inner.linestyle.thickness = max(1.15, frame_size / 195.0)
        ls_inner.linestyle.caps = "ROUND"

    # 环境光 + 左上暖色主太阳光，确保画面通透又有赛璐璐立体感！
    world = bpy.data.worlds.new("ComicStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.36, 0.42, 0.54, 1.0)
        bg.inputs["Strength"].default_value = 0.28 if has_texture else 0.12

    sun_data = bpy.data.lights.new("ComicKeySun", type="SUN")
    sun_data.energy = 3.6
    sun_data.color = (1.0, 0.97, 0.90)
    sun_obj = bpy.data.objects.new("ComicKeySun", sun_data)
    scene.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(46.0), math.radians(-22.0), math.radians(-42.0))

    # 2:1 等距正交相机：位于 -Y 上方 30° 俯视原点 (sin30° = 0.50 -> 精确 2:1 等距！)
    cam_data = bpy.data.cameras.new("IsoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.95
    cam_obj = bpy.data.objects.new("IsoCam", cam_data)
    scene.collection.objects.link(cam_obj)
    dist = 10.0
    elev = math.radians(30.0)
    cam_obj.location = (0.0, -dist * math.cos(elev), dist * math.sin(elev) + 0.56)
    cam_obj.rotation_euler = (math.radians(60.0), 0.0, 0.0)
    scene.camera = cam_obj

    obj.rotation_mode = "XYZ"

    # 32 方向旋转枢纽（frame 0 对应 Unity yaw=0° 车头朝 +Z/+Y 远离相机，顺时针每帧 11.25°！）
    cols, rows = 8, 4
    total_frames = cols * rows
    sheet_w, sheet_h = cols * frame_size, rows * frame_size
    sheet_buf = np.zeros((sheet_h, sheet_w, 4), dtype=np.float32)

    preview_indices = [4, 12, 20, 28]  # 四个经典 45° 斜视角（东北/东南/西南/西北）
    preview_buf = np.zeros((frame_size * 2, frame_size * 2, 4), dtype=np.float32)

    tmp_frame = out_sheet.parent / "_tmp_turntable_frame.png"
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    out_preview4.parent.mkdir(parents=True, exist_ok=True)

    indices_to_render = list(range(total_frames)) if render_full_sheet else preview_indices
    print(f"🎞️ 开始渲染 {'32 向转盘 + 4 视角质检图' if render_full_sheet else '4 视角漫画质检图'} ({frame_size}x{frame_size} x {len(indices_to_render)})...")
    for idx in indices_to_render:
        # Unity 顺时针旋转 +yawDeg 对应 Blender 绕 +Z 旋转 -yawDeg
        yaw_deg = idx * (360.0 / total_frames)
        obj.rotation_euler = (0.0, 0.0, math.radians(-yaw_deg))
        scene.render.filepath = str(tmp_frame)
        bpy.ops.render.render(write_still=True)

        img = bpy.data.images.load(str(tmp_frame), check_existing=False)
        px = np.empty(frame_size * frame_size * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        tile = px.reshape((frame_size, frame_size, 4))

        if render_full_sheet:
            col = idx % cols
            row_from_top = idx // cols
            row_from_bottom = (rows - 1) - row_from_top
            y0, y1 = row_from_bottom * frame_size, (row_from_bottom + 1) * frame_size
            x0, x1 = col * frame_size, (col + 1) * frame_size
            sheet_buf[y0:y1, x0:x1, :] = tile

        if idx in preview_indices:
            pi = preview_indices.index(idx)
            pc, pr = pi % 2, 1 - (pi // 2)
            preview_buf[pr * frame_size : (pr + 1) * frame_size, pc * frame_size : (pc + 1) * frame_size, :] = tile

    if tmp_frame.exists():
        tmp_frame.unlink()

    def save_rgba_buf(buf: np.ndarray, dest: Path, name: str) -> None:
        h, w, _ = buf.shape
        out_img = bpy.data.images.new(name, width=w, height=h, alpha=True)
        out_img.pixels.foreach_set(buf.ravel())
        out_img.filepath_raw = str(dest)
        out_img.file_format = "PNG"
        out_img.save()
        bpy.data.images.remove(out_img)

    if render_full_sheet:
        save_rgba_buf(sheet_buf, out_sheet, "TruckTurntable32")
        print(f"✅ [B2] 已输出 32 向漫画转盘图集 -> {out_sheet} ({sheet_w}x{sheet_h})")

    # 预览拼图加一层冷灰底色便于直接肉眼查看描边与清晰度
    bg_col = np.array([0.22, 0.25, 0.30, 1.0], dtype=np.float32)
    alpha = preview_buf[..., 3:4]
    comp = np.empty_like(preview_buf)
    comp[..., :3] = preview_buf[..., :3] * alpha + bg_col[:3] * (1.0 - alpha)
    comp[..., 3] = 1.0
    save_rgba_buf(comp, out_preview4, "TruckPreview4Views")
    print(f"🖼️ 已输出 4 视角质检拼图 -> {out_preview4}")


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[2]
    tier = max(1, min(3, args.tier))

    clear_scene()
    if args.self_test:
        print("🧪 进入 --self-test 管道自检模式（不写入 Assets/ 游戏目录）...")
        truck = create_selftest_truck()
        out_dir = repo_root / "tools" / "ai3d" / "out" / "selftest"
        out_fbx = out_dir / f"truck_t{tier}_comic.fbx"
        out_glb = out_dir / f"truck_t{tier}_comic.glb"
        out_albedo = out_dir / f"truck_t{tier}_comic_albedo.png"
        out_sheet = out_dir / f"truck_t{tier}_turntable32.png"
        out_preview4 = out_dir / f"truck_t{tier}_preview_4views.png"
    else:
        if not args.input:
            raise SystemExit("❌ 请传入 --input <模型路径> 或使用 --self-test")
        in_path = Path(args.input).expanduser().resolve()
        if not in_path.is_file():
            raise SystemExit(f"❌ 输入文件不存在: {in_path}")
        truck = import_mesh(in_path)
        out_fbx = repo_root / "Assets" / "Mori" / "ForestSlice" / "Resources" / "Models" / f"truck_t{tier}_comic.fbx"
        out_albedo = repo_root / "Assets" / "Mori" / "ForestSlice" / "Resources" / "Models" / f"truck_t{tier}_comic_albedo.png"
        out_glb = repo_root / "tools" / "ai3d" / "out" / f"truck_t{tier}_comic.glb"
        out_sheet = repo_root / "Assets" / "Mori" / "ForestSlice" / "Resources" / "ForestArt" / f"truck_t{tier}_turntable32.png"
        out_preview4 = repo_root / "tools" / "ai3d" / "out" / f"truck_t{tier}_preview_4views.png"

    normalize_truck(truck, 0.0 if args.self_test else args.yaw_offset, args.target_tris)
    styled_img = extract_and_stylize_albedo(truck, out_albedo)
    export_b1_fbx(truck, out_fbx, out_glb)
    apply_comic_cel_and_outline_for_b2(truck, styled_img, args.outline_thickness)
    render_b2_turntable32(truck, args.frame_size, out_sheet, out_preview4, has_texture=(styled_img is not None), outline_px=args.outline_thickness, render_full_sheet=args.with_turntable)
    print("🎉 Blender 5.2.1 B1 实时 FBX 与 4 视角质检处理完成！")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
