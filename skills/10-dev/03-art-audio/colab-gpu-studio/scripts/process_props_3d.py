#!/usr/bin/env python3
"""Blender 5.2.1 批量后处理脚本：将 Colab 生成的炮塔 / 街区载具 / 空投舱 GLB 批量减面导出 Unity FBX + 4 视角漫画预览拼图。

用法：
  /Applications/Blender.app/Contents/MacOS/Blender --background \
    --python tools/ai3d/process_props_3d.py -- \
    --items turret_mg:turret_mg_raw.glb:1.25:2800 \
            turret_grenade:turret_grenade_raw.glb:1.25:2800 \
            city_bank_van:city_bank_van_raw.glb:2.75:4000 \
            city_police_wreck:city_police_wreck_raw.glb:2.35:3600 \
            city_taxi_wreck:city_taxi_wreck_raw.glb:2.35:3600 \
            city_overclock_pod:city_overclock_pod_raw.glb:1.35:2600
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
import mathutils
import numpy as np


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", nargs="+", required=True, help="name:glb_filename:target_span:target_tris")
    ap.add_argument("--frame-size", type=int, default=256)
    return ap.parse_args(argv)


def process_one(name: str, glb_path: Path, span_m: float, target_tris: int, frame_size: int, models_dir: Path, preview_dir: Path) -> np.ndarray:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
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

    # 默认转 180° 使 Hunyuan3D -Y 正面对齐 Unity +Z
    obj.rotation_euler[2] = math.radians(180.0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

    coords = [obj.matrix_world @ mathutils.Vector(c) for c in obj.bound_box]
    xs, ys, zs = [c.x for c in coords], [c.y for c in coords], [c.z for c in coords]
    cx, cy, min_z = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, min(zs)
    span_xy = max(max(xs) - min(xs), max(ys) - min(ys), 1e-4)
    sc = span_m / span_xy
    obj.location = (-cx * sc, -cy * sc, -min_z * sc)
    obj.scale = (sc, sc, sc)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    mesh = obj.data
    mesh.calc_loop_triangles()
    cur_tris = len(mesh.loop_triangles)
    if cur_tris > target_tris:
        mod = obj.modifiers.new("Decimate", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = max(0.03, target_tris / float(cur_tris))
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))

    # 提取并轻度美漫提亮增饱和贴图
    styled = None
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
                    rgb = np.clip(luma + (rgb - luma) * 1.16, 0.0, 1.0)
                    rgb = np.clip(np.power(rgb, 0.94) * 1.04, 0.0, 1.0)
                    rgba[..., :3] = rgb
                    styled = bpy.data.images.new(name + "_albedo", width=w, height=h, alpha=True)
                    styled.pixels.foreach_set(rgba.ravel())
                    albedo_path = models_dir / f"{name}_comic_albedo.png"
                    albedo_path.parent.mkdir(parents=True, exist_ok=True)
                    styled.filepath_raw = str(albedo_path)
                    styled.file_format = "PNG"
                    styled.save()
                break
        if styled is not None:
            break

    # 导出轻量无嵌图 Unity FBX
    fbx_path = models_dir / f"{name}_comic.fbx"
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(fbx_path),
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
    print(f"📦 [{name}] FBX={fbx_path.stat().st_size // 1024}KB | tris={len(obj.data.polygons)}")

    # 套用柔和美漫着色 + 外部剪影墨线，渲染 2 视角（前斜 135° + 后斜 315°）供质检拼图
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
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, (0.72, 0.75, 0.84, 1.0)
        ramp.color_ramp.elements[1].position, ramp.color_ramp.elements[1].color = 0.30, (1.04, 1.03, 1.00, 1.0)
        e2 = ramp.color_ramp.elements.new(0.82)
        e2.color = (1.15, 1.12, 1.04, 1.0)
        mix_mul = nt.nodes.new("ShaderNodeMix")
        mix_mul.data_type = "RGBA"
        mix_mul.blend_type = "MULTIPLY"
        mix_mul.inputs["Factor"].default_value = 1.0
        emit = nt.nodes.new("ShaderNodeEmission")
        if styled is not None:
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = styled
            nt.links.new(tn.outputs["Color"], mix_mul.inputs[6])
        else:
            mix_mul.inputs[6].default_value = (0.75, 0.72, 0.68, 1.0)
        nt.links.new(diff.outputs["BSDF"], s2rgb.inputs["Shader"])
        nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], mix_mul.inputs[7])
        nt.links.new(mix_mul.outputs[2], emit.inputs["Color"])
        nt.links.new(emit.outputs["Emission"], out_n.inputs["Surface"])

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = frame_size
    scene.render.resolution_y = frame_size
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"

    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    while len(fs.linesets) > 0:
        fs.linesets.remove(fs.linesets[0])
    ls = fs.linesets.new("OuterInk")
    ls.select_silhouette = False
    ls.select_border = False
    ls.select_contour = False
    ls.select_crease = False
    ls.select_external_contour = True
    ls.select_material_boundary = False
    ls.linestyle = bpy.data.linestyles.new("OuterStyle")
    ls.linestyle.color = (0.045, 0.038, 0.048)
    ls.linestyle.thickness = 2.0
    ls.linestyle.caps = "ROUND"

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.36, 0.42, 0.54, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.28

    sun_d = bpy.data.lights.new("Sun", "SUN")
    sun_d.energy = 3.6
    sun_o = bpy.data.objects.new("Sun", sun_d)
    scene.collection.objects.link(sun_o)
    sun_o.rotation_euler = (math.radians(46), math.radians(-22), math.radians(-42))

    # 自动适配正交相框
    max_dim = max(obj.dimensions.x, obj.dimensions.y, obj.dimensions.z, 0.5)
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.type = "ORTHO"
    cam_d.ortho_scale = max_dim * 1.32
    cam_o = bpy.data.objects.new("Cam", cam_d)
    scene.collection.objects.link(cam_o)
    dist = 10.0
    elev = math.radians(30.0)
    cam_o.location = (0.0, -dist * math.cos(elev), dist * math.sin(elev) + obj.dimensions.z * 0.46)
    cam_o.rotation_euler = (math.radians(60.0), 0.0, 0.0)
    scene.camera = cam_o

    tmp = preview_dir / f"_tmp_{name}.png"
    pair = np.zeros((frame_size, frame_size * 2, 4), dtype=np.float32)
    for k, yaw in enumerate((135.0, 315.0)):
        obj.rotation_euler = (0.0, 0.0, math.radians(-yaw))
        scene.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(tmp), check_existing=False)
        px = np.empty(frame_size * frame_size * 4, dtype=np.float32)
        im.pixels.foreach_get(px)
        bpy.data.images.remove(im)
        pair[:, k * frame_size : (k + 1) * frame_size, :] = px.reshape((frame_size, frame_size, 4))
    if tmp.exists():
        tmp.unlink()
    return pair


def main() -> int:
    args = parse_args()
    repo_root = Path(__file__).resolve().parents[2]
    out_dir = repo_root / "tools" / "ai3d" / "out"
    models_dir = repo_root / "Assets" / "Mori" / "ForestSlice" / "Resources" / "Models"
    tiles = []
    for spec in args.items:
        name, glb_file, span_s, tris_s = spec.split(":")
        glb_path = out_dir / glb_file
        if not glb_path.is_file():
            print(f"⚠️ 跳过缺失文件: {glb_path}")
            continue
        tiles.append(process_one(name, glb_path, float(span_s), int(tris_s), args.frame_size, models_dir, out_dir))

    if tiles:
        # 排成 2 列（每件占 2 帧宽：前斜+后斜），共 ceil(n/2) 行
        rows = math.ceil(len(tiles) / 2)
        fw = args.frame_size * 2
        fh = args.frame_size
        grid = np.zeros((rows * fh, 2 * fw, 4), dtype=np.float32)
        for i, t in enumerate(tiles):
            c = i % 2
            r_top = i // 2
            r_bot = (rows - 1) - r_top
            grid[r_bot * fh : (r_bot + 1) * fh, c * fw : (c + 1) * fw, :] = t
        bg = np.array([0.22, 0.25, 0.30, 1.0], dtype=np.float32)
        a = grid[..., 3:4]
        comp = np.empty_like(grid)
        comp[..., :3] = grid[..., :3] * a + bg[:3] * (1.0 - a)
        comp[..., 3] = 1.0
        dest = out_dir / "batch2_props_preview.png"
        out_im = bpy.data.images.new("Batch2Preview", width=comp.shape[1], height=comp.shape[0], alpha=True)
        out_im.pixels.foreach_set(comp.ravel())
        out_im.filepath_raw = str(dest)
        out_im.file_format = "PNG"
        out_im.save()
        print(f"🖼️ 已生成第二批 6 件资产双视角质检总览图 -> {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
