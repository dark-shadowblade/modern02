"""
Original 3D Hindi Village Story: "Raju aur Pyaasa Pilla" (राजू और प्यासा पिल्ला)
Duration: 20s @ 24 fps = 480 frames, 1280x720 HD (16:9), Blender 5.3 EEVEE.

Reuses the rigged 3D Indian farmer from Adult_Male_Animation/indian_farmer_3d_rigged_v1.blend
with full skeletal pose animation, paired with an articulated 3D village puppy, animated
pouring water stream, golden-hour village environment, swaying trees, drifting clouds,
gliding birds, and 4 dynamic cinematic camera cuts.

Usage:
  blender -b -t 6 --python build_hindi_village_story.py -- --stills <out_dir>
  blender -b -t 6 --python build_hindi_village_story.py -- <output.mp4> [--preview]
"""

import bpy
import math
import os
import random
import sys
from mathutils import Vector, Quaternion, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE_DIR = os.path.dirname(SCRIPT_DIR)
FARMER_BLEND = os.path.join(WORKSPACE_DIR, "Adult_Male_Animation", "indian_farmer_3d_rigged_v1.blend")

FPS = 24
DURATION_SEC = 20
TOTAL_FRAMES = FPS * DURATION_SEC  # 480 frames


def args_after_doubledash():
    argv = sys.argv
    return argv[argv.index("--") + 1:] if "--" in argv else []


def iter_action_fcurves(action):
    if hasattr(action, "fcurves"):
        yield from action.fcurves
    elif hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                for cb in getattr(strip, "channelbags", []):
                    yield from cb.fcurves


def set_interp(obj, interp="BEZIER"):
    if obj.animation_data and obj.animation_data.action:
        for fc in iter_action_fcurves(obj.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = interp


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(hex_color):
    h = hex_color.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals)


_MAT_CACHE = {}


def make_mat(name, color, roughness=0.75, metallic=0.0, emission=None, emission_strength=0.0, alpha=1.0):
    if name in _MAT_CACHE and _MAT_CACHE[name].name in bpy.data.materials:
        return _MAT_CACHE[name]
    if isinstance(color, str):
        rgb = srgb_to_linear(color)
    else:
        rgb = tuple(color[:3])
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, alpha)
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        m.node_tree.nodes.clear()
        out = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
        bsdf = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        m.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
    if emission is not None and emission_strength > 0.0:
        em_rgb = srgb_to_linear(emission) if isinstance(emission, str) else tuple(emission[:3])
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*em_rgb, 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    _MAT_CACHE[name] = m
    return m


def make_textured_ground_mat():
    m = bpy.data.materials.new("VillageGroundMat")
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.65
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*srgb_to_linear("#4E6B2D"), 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (*srgb_to_linear("#8B8A3C"), 1.0)
    bsdf.inputs["Roughness"].default_value = 0.92
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def assign(obj, material):
    obj.data.materials.clear()
    obj.data.materials.append(material)
    return obj


def shade_smooth(obj):
    if obj.type == "MESH":
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


def cube(name, loc, dims, material, rot=(0, 0, 0), bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(o, material)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        shade_smooth(o)
    if parent:
        o.parent = parent
    return o


def cylinder(name, loc, radius, depth, material, vertices=20, rot=(0, 0, 0), smooth=True, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    assign(o, material)
    if smooth:
        shade_smooth(o)
    if parent:
        o.parent = parent
    return o


def cone(name, loc, r1, r2, depth, material, vertices=20, rot=(0, 0, 0), smooth=True, parent=None):
    bpy.ops.mesh.primitive_cone_add(vertices=vertices, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    assign(o, material)
    if smooth:
        shade_smooth(o)
    if parent:
        o.parent = parent
    return o


def sphere(name, loc, scale, material, segments=20, rings=14, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(o, material)
    shade_smooth(o)
    if parent:
        o.parent = parent
    return o


def torus(name, loc, major_r, minor_r, material, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r,
        major_segments=24, minor_segments=12,
        location=loc, rotation=rot
    )
    o = bpy.context.object
    o.name = name
    assign(o, material)
    shade_smooth(o)
    if parent:
        o.parent = parent
    return o


def look_at_quat(location, target):
    direction = Vector(target) - Vector(location)
    return direction.to_track_quat("-Z", "Y").to_euler()


def setup_world_and_lighting(scene):
    world = bpy.data.worlds.new("GoldenHourWorld")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    # Warm golden horizon blending smoothly into soft azure afternoon zenith
    e0 = ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = (*srgb_to_linear("#FFBE76"), 1.0)
    e1 = ramp.color_ramp.elements[1]
    e1.position = 0.45
    e1.color = (*srgb_to_linear("#5FA8D3"), 1.0)
    e2 = ramp.color_ramp.elements.new(0.12)
    e2.color = (*srgb_to_linear("#F9D89C"), 1.0)
    bg.inputs["Strength"].default_value = 0.95
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Golden-hour directional sun key light
    bpy.ops.object.light_add(type="SUN", location=(12, -10, 14))
    sun = bpy.context.object
    sun.name = "GoldenSun"
    sun.data.energy = 3.8
    sun.data.color = srgb_to_linear("#FFE0A8")
    sun.data.angle = math.radians(2.8)
    sun.rotation_euler = look_at_quat((12, -10, 14), (0, 0, 1.0))

    # Cool sky fill light from opposite side for soft readable shadows
    bpy.ops.object.light_add(type="AREA", location=(-10, -8, 8))
    fill = bpy.context.object
    fill.name = "SkyFill"
    fill.data.energy = 420.0
    fill.data.size = 10.0
    fill.data.color = srgb_to_linear("#9FD4FF")
    fill.rotation_euler = look_at_quat((-10, -8, 8), (0, 0, 1.2))

    # Warm rim light separating characters from the village background
    bpy.ops.object.light_add(type="AREA", location=(-6, 10, 6))
    rim = bpy.context.object
    rim.name = "WarmRim"
    rim.data.energy = 380.0
    rim.data.size = 6.0
    rim.data.color = srgb_to_linear("#FFD28A")
    rim.rotation_euler = look_at_quat((-6, 10, 6), (0, -1, 1.2))


def build_mud_house(location, rot_z=0.0, scale=1.0, name_prefix="House"):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=location, rotation=(0, 0, rot_z))
    root = bpy.context.object
    root.name = name_prefix
    root.scale = (scale, scale, scale)

    mud = make_mat("MudWall", "#D29B64", roughness=0.92)
    plinth = make_mat("Plinth", "#9E6D43", roughness=0.95)
    cream = make_mat("ChalkTrim", "#EFE4CE", roughness=0.88)
    wood = make_mat("DarkWood", "#5A3820", roughness=0.8)
    roof_mat = make_mat("TerracottaRoof", "#B84D2E", roughness=0.82)
    roof_dark = make_mat("RoofRidge", "#8C331D", roughness=0.85)
    lantern_glow = make_mat("LanternGlow", "#FFE07D", roughness=0.2, emission="#FFA82E", emission_strength=9.0)
    pot_mat = make_mat("TerracottaPot", "#C7633C", roughness=0.78)
    window_dark = make_mat("WindowInterior", "#241812", roughness=0.95)

    # Raised chabutra plinth
    cube(f"{name_prefix}_Plinth", (0, -0.35, 0.18), (5.4, 4.6, 0.36), plinth, bevel=0.04, parent=root)
    # Main mud wall body
    cube(f"{name_prefix}_Walls", (0, 0, 1.65), (4.6, 3.6, 2.65), mud, bevel=0.06, parent=root)
    # Whitewashed decorative band around top and lower base
    cube(f"{name_prefix}_TrimLow", (0, 0, 0.56), (4.66, 3.66, 0.24), cream, parent=root)
    cube(f"{name_prefix}_TrimTop", (0, 0, 2.86), (4.66, 3.66, 0.14), cream, parent=root)

    # Pitched terracotta gable roof (two angled slabs + triangular ends)
    cube(f"{name_prefix}_RoofFront", (0, -1.18, 3.55), (5.35, 2.85, 0.18), roof_mat, rot=(math.radians(32), 0, 0), bevel=0.03, parent=root)
    cube(f"{name_prefix}_RoofBack", (0, 1.18, 3.55), (5.35, 2.85, 0.18), roof_mat, rot=(math.radians(-32), 0, 0), bevel=0.03, parent=root)
    # Ridge beam
    cylinder(f"{name_prefix}_Ridge", (0, 0, 4.28), 0.13, 5.45, roof_dark, vertices=12, rot=(0, math.pi / 2, 0), parent=root)

    # Gable filler tucked cleanly inside the pitched roof overhang
    for side_x in (-2.18, 2.18):
        cube(f"{name_prefix}_Gable", (side_x, 0, 3.12), (0.14, 1.90, 0.62), mud, parent=root)

    # Wooden ridge support poles / porch posts
    for px in (-2.1, -0.75, 0.75, 2.1):
        cylinder(f"{name_prefix}_PorchPost", (px, -2.32, 1.42), 0.075, 2.45, wood, vertices=10, parent=root)
    # Porch overhang beam
    cube(f"{name_prefix}_PorchBeam", (0, -2.32, 2.62), (4.85, 0.16, 0.16), wood, parent=root)
    # Porch awning extension
    cube(f"{name_prefix}_PorchRoof", (0, -2.18, 2.86), (5.2, 1.15, 0.11), roof_mat, rot=(math.radians(20), 0, 0), parent=root)

    # Wooden door + frame
    cube(f"{name_prefix}_DoorFrame", (0, -1.82, 1.25), (1.16, 0.14, 1.92), wood, bevel=0.02, parent=root)
    cube(f"{name_prefix}_Door", (0, -1.86, 1.22), (0.94, 0.08, 1.76), make_mat("DoorPlanks", "#6E4223", 0.78), parent=root)
    # Brass door ring
    torus(f"{name_prefix}_DoorKnob", (0.28, -1.92, 1.18), 0.045, 0.012, make_mat("Brass", "#D6A13A", 0.3, 0.85), rot=(math.pi / 2, 0, 0), parent=root)

    # Shuttered windows on either side
    for wx in (-1.35, 1.35):
        cube(f"{name_prefix}_WinFrame", (wx, -1.82, 1.75), (0.78, 0.12, 0.78), wood, parent=root)
        cube(f"{name_prefix}_WinGlass", (wx, -1.85, 1.75), (0.62, 0.06, 0.62), window_dark, parent=root)
        cube(f"{name_prefix}_WinBar", (wx, -1.88, 1.75), (0.05, 0.05, 0.62), wood, parent=root)
        cube(f"{name_prefix}_ShutterL", (wx - 0.42, -1.88, 1.75), (0.22, 0.05, 0.72), make_mat("BlueShutter", "#3C6E8F", 0.72), rot=(0, 0, math.radians(-20)), parent=root)
        cube(f"{name_prefix}_ShutterR", (wx + 0.42, -1.88, 1.75), (0.22, 0.05, 0.72), make_mat("BlueShutter", "#3C6E8F", 0.72), rot=(0, 0, math.radians(20)), parent=root)

    # Hanging glowing porch lantern
    cylinder(f"{name_prefix}_LanternChain", (0.75, -2.32, 2.38), 0.015, 0.34, wood, vertices=8, parent=root)
    sphere(f"{name_prefix}_LanternBulb", (0.75, -2.32, 2.15), (0.11, 0.11, 0.15), lantern_glow, parent=root)
    cone(f"{name_prefix}_LanternCap", (0.75, -2.32, 2.28), 0.16, 0.03, 0.09, wood, vertices=8, parent=root)

    # Warm point light near porch lantern
    bpy.ops.object.light_add(type="POINT", location=(0, 0, 0))
    ll = bpy.context.object
    ll.name = f"{name_prefix}_LanternLight"
    ll.data.energy = 85.0
    ll.data.color = srgb_to_linear("#FFB347")
    ll.data.shadow_soft_size = 0.25
    ll.parent = root
    ll.location = (0.75, -2.55, 2.12)

    # Stacked terracotta matkas on the porch
    sphere(f"{name_prefix}_Matka1", (-1.55, -2.05, 0.62), (0.26, 0.26, 0.25), pot_mat, parent=root)
    cylinder(f"{name_prefix}_Matka1Neck", (-1.55, -2.05, 0.87), 0.09, 0.10, pot_mat, parent=root)
    torus(f"{name_prefix}_Matka1Rim", (-1.55, -2.05, 0.91), 0.10, 0.02, roof_dark, parent=root)
    sphere(f"{name_prefix}_Matka2", (-1.55, -2.05, 1.07), (0.19, 0.19, 0.18), pot_mat, parent=root)
    cylinder(f"{name_prefix}_Matka2Neck", (-1.55, -2.05, 1.24), 0.065, 0.08, pot_mat, parent=root)
    sphere(f"{name_prefix}_Matka3", (-1.12, -2.12, 0.56), (0.21, 0.21, 0.20), pot_mat, parent=root)
    cylinder(f"{name_prefix}_Matka3Neck", (-1.12, -2.12, 0.74), 0.075, 0.08, pot_mat, parent=root)

    # Apply root transform to matrix properly (already parented)
    return root


def build_village_well(location):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=location)
    root = bpy.context.object
    root.name = "VillageWell"

    brick = make_mat("WellBrick", "#A95B42", roughness=0.90)
    stone = make_mat("WellStone", "#8B8075", roughness=0.92)
    wood = make_mat("WellWood", "#5C3A21", roughness=0.82)
    rope = make_mat("RopeMat", "#C4A36E", roughness=0.95)
    iron = make_mat("IronMat", "#383A40", roughness=0.5, metallic=0.8)
    water = make_mat("WellWater", "#0F6488", roughness=0.30)

    # Stone apron floor around the well
    cylinder("WellApron", (0, 0, 0.05), 1.85, 0.10, stone, vertices=28, parent=root)
    # Brick circular parapet with visible sparkling deep-blue water inside!
    torus("WellRimTop", (0, 0, 0.84), 0.92, 0.16, stone, parent=root)
    cylinder("WellWallOuter", (0, 0, 0.40), 1.02, 0.68, brick, vertices=24, parent=root)
    cylinder("WellWaterSurface", (0, 0, 0.77), 0.86, 0.04, water, vertices=24, parent=root)

    # Decorative brick pillar posts & overhead beam
    for px in (-0.98, 0.98):
        cylinder("WellPost", (px, 0, 1.55), 0.09, 2.35, wood, vertices=12, parent=root)
    cube("WellCrossBeam", (0, 0, 2.68), (2.35, 0.18, 0.18), wood, bevel=0.02, parent=root)
    # Small thatched timber cap over beam
    cube("WellCapF", (0, -0.28, 2.90), (2.55, 0.80, 0.08), make_mat("Thatch", "#B88A44", 0.95), rot=(math.radians(24), 0, 0), parent=root)
    cube("WellCapB", (0, 0.28, 2.90), (2.55, 0.80, 0.08), make_mat("Thatch", "#B88A44", 0.95), rot=(math.radians(-24), 0, 0), parent=root)

    # Pulley wheel, hanging rope, and iron bucket
    torus("WellPulley", (0, 0, 2.40), 0.19, 0.04, wood, rot=(0, math.pi / 2, 0), parent=root)
    cylinder("WellRope", (0.16, 0, 1.82), 0.02, 1.25, rope, vertices=8, parent=root)
    cone("WellBucket", (0.16, 0, 1.15), 0.13, 0.18, 0.28, iron, vertices=16, parent=root)
    torus("WellBucketHandle", (0.16, 0, 1.28), 0.15, 0.015, iron, rot=(math.pi / 2, 0, 0), parent=root)
    return root


def build_tree(name, location, scale=1.0, seed=1):
    rng = random.Random(seed)
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=location)
    root = bpy.context.object
    root.name = name
    root.scale = (scale, scale, scale)

    bark = make_mat("TreeBark", "#5E3B24", roughness=0.92)
    leaf1 = make_mat("NeemLeaf1", "#3D6E29", roughness=0.82)
    leaf2 = make_mat("NeemLeaf2", "#558B2F", roughness=0.80)
    leaf3 = make_mat("NeemLeaf3", "#6B9F35", roughness=0.82)

    # Slightly leaning sculpted trunk
    cylinder(f"{name}_Trunk", (0, 0, 1.25), 0.26, 2.55, bark, vertices=12, rot=(0.04, -0.05, 0), parent=root)
    # 3 spreading main branches
    branch_defs = [
        ((0.45, 0.2, 2.65), (0.35, -0.45, 0), 1.35),
        ((-0.45, -0.15, 2.55), (-0.25, 0.50, 0), 1.25),
        ((0.05, -0.45, 2.70), (0.48, 0.08, 0), 1.15),
    ]
    for idx, (loc, rot, dep) in enumerate(branch_defs):
        cylinder(f"{name}_Branch{idx}", loc, 0.12, dep, bark, vertices=10, rot=rot, parent=root)

    # Clustered foliage canopy group (animated gently to sway in the breeze)
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(location[0], location[1], location[2] + 2.8 * scale))
    canopy = bpy.context.object
    canopy.name = f"{name}_Canopy"
    canopy.scale = (scale, scale, scale)

    puffs = [
        (0.0, 0.0, 0.65, 1.45, 1.35, 1.05, leaf1),
        (1.05, 0.35, 0.35, 1.05, 0.95, 0.80, leaf2),
        (-1.05, -0.25, 0.25, 1.10, 1.00, 0.82, leaf1),
        (0.25, -0.95, 0.30, 0.95, 0.90, 0.78, leaf3),
        (-0.35, 0.90, 0.45, 1.00, 0.95, 0.80, leaf2),
        (0.45, 0.20, 1.25, 0.95, 0.92, 0.75, leaf3),
        (-0.55, 0.15, 1.05, 0.85, 0.82, 0.68, leaf2),
    ]
    for idx, (px, py, pz, sx, sy, sz, mat) in enumerate(puffs):
        jitter = (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(-0.08, 0.08))
        sphere(f"{name}_Leaf{idx}",
               (px + jitter[0], py + jitter[1], pz + jitter[2]),
               (sx, sy, sz),
               mat, segments=14, rings=10, parent=canopy)

    # Animate gentle breeze sway
    phase = seed * 1.3
    for f in range(1, TOTAL_FRAMES + 1, 24):
        t = (f - 1) / FPS
        canopy.rotation_euler = (
            math.radians(1.6) * math.sin(t * 1.1 + phase),
            math.radians(2.0) * math.cos(t * 0.85 + phase),
            0.0,
        )
        canopy.keyframe_insert(data_path="rotation_euler", frame=f)
    set_interp(canopy, "BEZIER")
    return root


def build_village_environment():
    ground_mat = make_textured_ground_mat()
    path_mat = make_mat("DirtPath", "#C2955B", roughness=0.95)
    fence_mat = make_mat("FenceWood", "#7A5230", roughness=0.88)
    wheat_mat = make_mat("GoldenCrop", "#D4AC3B", roughness=0.86)
    mustard_mat = make_mat("MustardFlower", "#F0C833", roughness=0.78)
    stone_mat = make_mat("RiverStone", "#8A8277", roughness=0.90)
    grass_mat = make_mat("GrassTuft", "#4F7D2A", roughness=0.85)

    # Expansive terrain ground plane
    cube("Ground", (0, 0, -0.25), (120, 120, 0.5), ground_mat)

    # Soft winding dirt path slabs running through the village square
    path_segments = [
        (-8.0, -5.2, 5.5, 2.2, 0.20),
        (-3.6, -4.1, 5.2, 2.3, 0.28),
        (0.5, -2.5, 5.6, 2.6, 0.30),
        (4.2, -1.6, 4.6, 2.4, -0.10),
    ]
    for i, (px, py, sx, sy, rz) in enumerate(path_segments):
        cube(f"DirtPath_{i}", (px, py, 0.01 + i * 0.002), (sx, sy, 0.05), path_mat, rot=(0, 0, rz), bevel=0.02)

    # Central circular village courtyard dust patch around the well & puppy
    cylinder("CourtyardDust", (0.2, -1.5, 0.015), 2.8, 0.04, path_mat, vertices=28)

    # Hero mud house on the right background
    build_mud_house(location=(5.4, 3.8, 0.0), rot_z=math.radians(-22), scale=1.05, name_prefix="MainHouse")
    # Secondary distant village hut on the far left
    build_mud_house(location=(-9.5, 7.5, 0.0), rot_z=math.radians(32), scale=0.88, name_prefix="DistantHouse")

    # Village well slightly behind center-left
    build_village_well(location=(-2.2, 1.8, 0.0))

    # Rich swaying Neem/Banyan trees framing the village
    build_tree("BanyanTreeHero", (-5.8, 2.6, 0.0), scale=1.22, seed=1)
    build_tree("NeemTreeRight", (10.2, 1.6, 0.0), scale=1.08, seed=2)
    build_tree("NeemTreeBack", (0.8, 8.2, 0.0), scale=1.35, seed=3)
    build_tree("NeemTreeLeftBack", (-11.8, -0.5, 0.0), scale=0.95, seed=4)

    # Rustic wooden fence along the right foreground edge
    fence_pts = [(5.2, -4.6), (6.7, -4.1), (8.2, -3.5), (9.7, -2.9)]
    for i, (fx, fy) in enumerate(fence_pts):
        cylinder(f"FencePost_{i}", (fx, fy, 0.48), 0.065, 0.96, fence_mat, vertices=8)
        if i < len(fence_pts) - 1:
            nx, ny = fence_pts[i + 1]
            mx, my = (fx + nx) / 2, (fy + ny) / 2
            ang = math.atan2(ny - fy, nx - fx)
            length = math.hypot(nx - fx, ny - fy)
            for hz in (0.34, 0.72):
                cube(f"FenceRail_{i}_{hz}", (mx, my, hz), (length, 0.06, 0.08), fence_mat, rot=(0, 0, ang))

    # Sunlit mustard & wheat field behind the fence and in the far left field
    rng = random.Random(42)
    for _ in range(34):
        cx = rng.uniform(5.8, 13.5)
        cy = rng.uniform(-7.0, -2.8)
        h = rng.uniform(0.55, 0.95)
        cylinder("CropStalk", (cx, cy, h / 2), 0.08, h, wheat_mat, vertices=6)
        sphere("MustardTop", (cx, cy, h), (0.14, 0.14, 0.10), mustard_mat, segments=8, rings=6)

    for _ in range(28):
        cx = rng.uniform(-11.5, -5.0)
        cy = rng.uniform(-4.5, 0.2)
        h = rng.uniform(0.50, 0.85)
        cylinder("CropStalkL", (cx, cy, h / 2), 0.08, h, wheat_mat, vertices=6)
        sphere("MustardTopL", (cx, cy, h), (0.14, 0.14, 0.10), mustard_mat, segments=8, rings=6)

    # Decorative stones and grass tufts around the courtyard
    for sx, sy, sr in [(-3.6, -0.5, 0.22), (2.4, -0.3, 0.18), (-1.4, -3.5, 0.16), (3.1, -3.3, 0.20)]:
        sphere("Stone", (sx, sy, sr * 0.45), (sr * 1.25, sr, sr * 0.55), stone_mat, segments=10, rings=8)

    for gx, gy in [(-4.2, -1.8), (-3.8, 0.4), (2.7, 0.6), (3.5, -1.1), (-0.8, 0.8), (1.8, -3.6)]:
        for k in range(3):
            cone("Grass", (gx + k * 0.11, gy + (k % 2) * 0.08, 0.16), 0.055, 0.01, 0.34, grass_mat,
                 vertices=5, rot=(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0))

    # Drifting stylized clouds overhead
    cloud_mat = make_mat("CloudMat", "#FFF2DF", roughness=0.95, emission="#FFE6C2", emission_strength=0.18)
    # Decorative extra clouds nearer the horizon so sky reads rich & layered
    cloud_specs = [
        ("Cloud1", (-12, 24, 9.2), 1.5, 0.025),
        ("Cloud2", (4, 26, 10.6), 1.9, 0.018),
        ("Cloud3", (17, 22, 8.8), 1.3, 0.028),
        ("Cloud4", (-3, 28, 7.2), 1.4, 0.020),
    ]
    for cname, (cx, cy, cz), cscale, speed in cloud_specs:
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(cx, cy, cz))
        cr = bpy.context.object
        cr.name = cname
        for ox, oy, oz, sx, sy, sz in [
            (0, 0, 0, 1.9, 1.0, 0.72),
            (-1.2, 0.1, -0.15, 1.25, 0.85, 0.55),
            (1.25, -0.1, -0.12, 1.35, 0.88, 0.58),
            (0.3, 0.0, 0.48, 1.05, 0.75, 0.52),
        ]:
            sphere(f"{cname}_Puff", (ox * cscale, oy * cscale, oz * cscale),
                   (sx * cscale, sy * cscale, sz * cscale), cloud_mat, segments=12, rings=8, parent=cr)
        cr.location.x = cx
        cr.keyframe_insert(data_path="location", frame=1)
        cr.location.x = cx + speed * TOTAL_FRAMES
        cr.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)

    # Two animated flapping birds gliding across the golden sky
    bird_mat = make_mat("BirdMat", "#2C2420", roughness=0.7)
    for b_idx, (start_x, by, bz, delay) in enumerate([(-16, 12, 6.8, 0), (-12, 16, 8.2, 15)]):
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(start_x, by, bz))
        b_root = bpy.context.object
        b_root.name = f"Bird_{b_idx}"
        sphere(f"BirdBody_{b_idx}", (0, 0, 0), (0.22, 0.08, 0.07), bird_mat, parent=b_root)
        wing_pivots = []
        for side in (-1, 1):
            bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, side * 0.04, 0))
            wp = bpy.context.object
            wp.name = f"BirdWing_{b_idx}_{side}"
            wp.parent = b_root
            cube(f"BirdWingMesh_{b_idx}_{side}", (0, side * 0.28, 0), (0.14, 0.52, 0.025), bird_mat, parent=wp)
            wing_pivots.append((wp, side))

        # Glide across the sky
        b_root.location = (start_x, by, bz)
        b_root.keyframe_insert(data_path="location", frame=1)
        b_root.location = (start_x + 32.0, by + 1.8, bz + 1.4)
        b_root.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)
        # Flapping cycle
        for f in range(1, TOTAL_FRAMES + 1, 8):
            flap = math.radians(32) * math.sin((f + delay) * 0.35)
            for wp, side in wing_pivots:
                wp.rotation_euler.x = side * flap
                wp.keyframe_insert(data_path="rotation_euler", frame=f)


def build_clay_bowl_and_water(location):
    clay = make_mat("ClayBowl", "#A64B2A", roughness=0.82)
    water = make_mat("SparklingWater", "#3AB8E6", roughness=0.08, metallic=0.05,
                     emission="#2E9CCA", emission_strength=0.22)
    stone_pad = make_mat("BowlStone", "#9C9286", roughness=0.92)

    # Flat stone base slightly elevating the bowl
    cylinder("BowlBaseStone", (location[0], location[1], 0.04), 0.34, 0.08, stone_pad, vertices=18)

    # Hollow-looking terracotta bowl (outer base kept lower than rim so water is clearly visible!)
    bowl_z = 0.08
    cone("ClayBowlOuter", (location[0], location[1], bowl_z + 0.068), 0.16, 0.23, 0.136, clay, vertices=24)
    torus("ClayBowlRim", (location[0], location[1], bowl_z + 0.165), 0.228, 0.026, clay)
    cylinder("ClayBowlInner", (location[0], location[1], bowl_z + 0.138), 0.202, 0.012, make_mat("BowlDark", "#4A2012", 0.92), vertices=22)

    # Animated rising sparkling blue water disk inside the bowl
    cylinder("BowlWater", (location[0], location[1], bowl_z + 0.140), 0.208, 0.016, water, vertices=24)
    bw = bpy.context.object
    bw.name = "BowlWater"
    bw.location.z = bowl_z + 0.118  # tucked dry beneath inner base at start
    bw.scale = (0.15, 0.15, 1.0)
    bw.keyframe_insert(data_path="location", frame=1)
    bw.keyframe_insert(data_path="scale", frame=1)
    bw.keyframe_insert(data_path="location", frame=268)
    bw.keyframe_insert(data_path="scale", frame=268)

    # Fills up smoothly right beneath the rim as Raju pours (frames 268 -> 342)
    bw.location.z = bowl_z + 0.164
    bw.scale = (1.0, 1.0, 1.0)
    bw.keyframe_insert(data_path="location", frame=342)
    bw.keyframe_insert(data_path="scale", frame=342)
    # Slight dip as puppy drinks (342 -> 480)
    bw.location.z = bowl_z + 0.154
    bw.scale = (0.96, 0.96, 1.0)
    bw.keyframe_insert(data_path="location", frame=480)
    bw.keyframe_insert(data_path="scale", frame=480)
    set_interp(bw, "BEZIER")
    return bw


def build_puppy(start_loc):
    """Articulated golden-brown Indian village puppy (Moti / मोती)."""
    fur_main = make_mat("PuppyFur", "#C98C49", roughness=0.86)
    fur_light = make_mat("PuppyBelly", "#EED2A5", roughness=0.88)
    fur_dark = make_mat("PuppyEars", "#7D4822", roughness=0.88)
    nose_mat = make_mat("PuppyNose", "#171412", roughness=0.25)
    eye_mat = make_mat("PuppyEye", "#120F0E", roughness=0.12)
    glint_mat = make_mat("PuppyGlint", "#FFFFFF", roughness=0.05, emission="#FFFFFF", emission_strength=1.5)
    collar_mat = make_mat("PuppyCollar", "#C92A2A", roughness=0.65)
    bell_mat = make_mat("PuppyBell", "#E6B422", roughness=0.28, metallic=0.9)

    # Root empty sits on the ground at puppy's center; faces -Y locally
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=start_loc)
    root = bpy.context.object
    root.name = "Moti_Puppy"

    # Body pivot so puppy can sit, lower, or bounce
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0.30))
    body_piv = bpy.context.object
    body_piv.name = "Moti_Body"
    body_piv.parent = root

    sphere("Moti_Torso", (0, 0.02, 0.0), (0.145, 0.255, 0.14), fur_main, parent=body_piv)
    sphere("Moti_Chest", (0, -0.17, -0.01), (0.12, 0.11, 0.125), fur_light, parent=body_piv)

    # Collar + brass bell around neck
    torus("Moti_Collar", (0, -0.20, 0.085), 0.105, 0.020, collar_mat, rot=(math.radians(52), 0, 0), parent=body_piv)
    sphere("Moti_Bell", (0, -0.29, 0.015), (0.028, 0.028, 0.028), bell_mat, parent=body_piv)

    # Head pivot (allows lowering head to pant/drink and looking up eagerly!)
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, -0.22, 0.12))
    head_piv = bpy.context.object
    head_piv.name = "Moti_Head"
    head_piv.parent = body_piv

    sphere("Moti_Skull", (0, -0.06, 0.08), (0.135, 0.14, 0.13), fur_main, parent=head_piv)
    sphere("Moti_Snout", (0, -0.19, 0.04), (0.068, 0.095, 0.056), fur_light, parent=head_piv)
    sphere("Moti_Nose", (0, -0.275, 0.06), (0.032, 0.024, 0.024), nose_mat, parent=head_piv)

    # Shiny eyes with tiny catchlights
    for side in (-1, 1):
        sphere(f"Moti_Eye_{side}", (side * 0.062, -0.178, 0.115), (0.024, 0.020, 0.026), eye_mat, parent=head_piv)
        sphere(f"Moti_Glint_{side}", (side * 0.057, -0.196, 0.124), (0.008, 0.005, 0.008), glint_mat, parent=head_piv)

    # Floppy ears on pivots
    ear_pivs = []
    for side in (-1, 1):
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(side * 0.115, -0.05, 0.15))
        ep = bpy.context.object
        ep.name = f"Moti_Ear_{side}"
        ep.parent = head_piv
        sphere(f"Moti_EarMesh_{side}", (side * 0.025, 0.01, -0.09), (0.036, 0.062, 0.105),
               fur_dark, rot=(0.15, side * -0.25, 0), parent=ep)
        ear_pivs.append((ep, side))

    # Four articulated legs on shoulder/hip pivots
    leg_specs = [
        ("FL", -0.088, -0.15),
        ("FR", 0.088, -0.15),
        ("BL", -0.092, 0.16),
        ("BR", 0.092, 0.16),
    ]
    legs = {}
    for lname, lx, ly in leg_specs:
        bpy.ops.object.empty_add(type="PLAIN_AXES", location=(lx, ly, 0.24))
        lp = bpy.context.object
        lp.name = f"Moti_Leg_{lname}"
        lp.parent = root
        cylinder(f"Moti_LegMesh_{lname}", (0, 0, -0.11), 0.042, 0.21, fur_main, vertices=10, parent=lp)
        sphere(f"Moti_Paw_{lname}", (0, -0.022, -0.215), (0.048, 0.062, 0.034), fur_light, parent=lp)
        legs[lname] = lp

    # Tail pivot (expressive wagging, seamlessly attached to rump & tilting back-up!)
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0.20, 0.045))
    tail_piv = bpy.context.object
    tail_piv.name = "Moti_Tail"
    tail_piv.parent = body_piv
    cylinder("Moti_TailMesh", (0, 0.082, 0.065), 0.026, 0.24, fur_dark, vertices=10, rot=(math.radians(-52), 0, 0), parent=tail_piv)
    sphere("Moti_TailTip", (0, 0.170, 0.135), (0.032, 0.032, 0.032), fur_light, parent=tail_piv)

    return root, body_piv, head_piv, ear_pivs, legs, tail_piv


def animate_puppy(root, body_piv, head_piv, ear_pivs, legs, tail_piv, bowl_loc):
    # Beat 1 (1–105): Moti trots weakly toward the empty clay bowl at (0.35, -1.65, 0)
    p_start = (-1.15, -3.15, 0.0)
    p_bowl = (bowl_loc[0] - 0.56, bowl_loc[1] - 0.20, 0.0)
    ang_to_bowl = math.atan2(p_bowl[0] - p_start[0], -(p_bowl[1] - p_start[1]))
    ang_face_bowl = math.atan2(bowl_loc[0] - p_bowl[0], -(bowl_loc[1] - p_bowl[1]))

    root.location = p_start
    root.rotation_euler = (0, 0, ang_to_bowl)
    root.keyframe_insert(data_path="location", frame=1)
    root.keyframe_insert(data_path="rotation_euler", frame=1)

    root.location = p_bowl
    root.rotation_euler = (0, 0, ang_to_bowl)
    root.keyframe_insert(data_path="location", frame=96)
    root.keyframe_insert(data_path="rotation_euler", frame=96)

    root.rotation_euler = (0, 0, ang_face_bowl)
    root.keyframe_insert(data_path="rotation_euler", frame=118)
    root.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)
    root.keyframe_insert(data_path="rotation_euler", frame=TOTAL_FRAMES)

    # Trotting leg swing (1–96), then resting pose (118–480)
    for f in range(1, 98, 6):
        sw = math.radians(24) * math.sin((f - 1) * 0.45)
        legs["FL"].rotation_euler.x = sw
        legs["BR"].rotation_euler.x = sw
        legs["FR"].rotation_euler.x = -sw
        legs["BL"].rotation_euler.x = -sw
        for lp in legs.values():
            lp.keyframe_insert(data_path="rotation_euler", frame=f)
    for lp in legs.values():
        lp.rotation_euler.x = 0.0
        lp.keyframe_insert(data_path="rotation_euler", frame=112)
        lp.keyframe_insert(data_path="rotation_euler", frame=TOTAL_FRAMES)

    # Body height: trots (0.30), lowers tiredly while sitting/waiting (118–260),
    # perks up as water pours (265–345), dips slightly while drinking (355–480)
    for f, bz in [(1, 0.30), (96, 0.30), (125, 0.25), (255, 0.25), (290, 0.30), (345, 0.30), (370, 0.28), (480, 0.29)]:
        body_piv.location.z = bz
        body_piv.keyframe_insert(data_path="location", frame=f)

    # Head pitch & look:
    # Negative X rotation tilts snout DOWN in local space (-Y forward)
    head_keys = [
        (1, (-0.12, 0, 0)),
        (96, (-0.28, 0, 0)),
        (130, (-0.38, 0, 0)),        # thirsty, drooping over empty bowl
        (185, (-0.10, 0, 0.42)),     # turns head up toward approaching Raju
        (240, (0.24, 0, 0.35)),      # looking up hopefully at Raju
        (275, (-0.12, 0, 0.10)),     # watches water stream pour!
        (338, (-0.18, 0, 0.0)),      # eager eyes on the full bowl
        (362, (-0.62, 0, 0.0)),      # dipping snout to drink!
        (382, (-0.50, 0, 0.0)),
        (400, (-0.64, 0, 0.0)),
        (420, (-0.50, 0, 0.0)),
        (438, (-0.62, 0, 0.0)),
        (460, (0.18, 0, 0.26)),      # looks up happily at Raju
        (480, (0.22, 0, 0.28)),
    ]
    for f, rot in head_keys:
        head_piv.rotation_euler = rot
        head_piv.keyframe_insert(data_path="rotation_euler", frame=f)

    # Ear perk bounce
    for f in range(1, TOTAL_FRAMES + 1, 18):
        perk = 0.0 if f < 245 else math.radians(14) * (0.5 + 0.5 * math.sin(f * 0.25))
        for ep, side in ear_pivs:
            ep.rotation_euler.y = side * perk
            ep.keyframe_insert(data_path="rotation_euler", frame=f)

    # Tail wag: slow/droopy when thirsty, fast ecstatic wag once water pours & while drinking!
    for f in range(1, TOTAL_FRAMES + 1, 4):
        if f < 240:
            amp = math.radians(5)
            freq = 0.16
            lift = math.radians(-22)
        elif f < 345:
            amp = math.radians(26)
            freq = 0.48
            lift = math.radians(12)
        else:
            amp = math.radians(38)
            freq = 0.65
            lift = math.radians(20)
        tail_piv.rotation_euler = (lift, 0.0, amp * math.sin(f * freq))
        tail_piv.keyframe_insert(data_path="rotation_euler", frame=f)

    for obj in (root, body_piv, head_piv, tail_piv):
        set_interp(obj, "BEZIER")


def load_farmer_rig():
    """Append the rigged 3D Indian farmer from Adult_Male_Animation/indian_farmer_3d_rigged_v1.blend."""
    with bpy.data.libraries.load(FARMER_BLEND, link=False) as (data_from, data_to):
        data_to.objects = list(data_from.objects)

    col = bpy.data.collections.new("FarmerAsset")
    bpy.context.scene.collection.children.link(col)

    farmer_rig = None
    skip_names = {"Plane", "Studio floor"}
    for obj in data_to.objects:
        if obj is None:
            continue
        if obj.name in skip_names or obj.type in ("CAMERA", "LIGHT"):
            continue
        col.objects.link(obj)
        if obj.type == "ARMATURE":
            farmer_rig = obj

    if farmer_rig is None:
        raise RuntimeError("Could not find Farmer rig armature in " + FARMER_BLEND)

    # Fix double-transform on Sphere / Sphere.001 eyeball meshes (they have BOTH parent_bone='head' and ARMATURE)
    for obj in col.objects:
        if obj.name in ("Sphere", "Sphere.001"):
            for mod in obj.modifiers:
                if mod.type == "ARMATURE":
                    mod.show_viewport = False
                    mod.show_render = False

    # Clear existing action and mute IK constraints so direct FK pose keyframes work cleanly
    farmer_rig.animation_data_clear()
    farmer_rig.animation_data_create()
    for pb in farmer_rig.pose.bones:
        pb.rotation_mode = "XYZ"
        for con in pb.constraints:
            if con.type in ("IK", "COPY_ROTATION"):
                con.influence = 0.0

    # Scale farmer from ~6.12 units down to realistic ~1.78 m tall
    farmer_rig.scale = (0.29, 0.29, 0.29)
    return farmer_rig


def set_bone_rot(rig, bone_name, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0, frame=1):
    pb = rig.pose.bones.get(bone_name)
    if pb is None:
        return
    pb.rotation_euler = (math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg))
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def build_and_animate_pot_and_stream(rig, bowl_loc):
    """Creates a terracotta/brass water pot locked to Raju's right hand & animated pouring stream."""
    pot_mat = make_mat("HeroBrassPot", "#D49338", roughness=0.26, metallic=0.72)
    rim_mat = make_mat("HeroPotRim", "#B87324", roughness=0.30, metallic=0.78)
    water_mat = make_mat("StreamWater", "#62D0F5", roughness=0.06, metallic=0.05,
                         emission="#4BBDE8", emission_strength=0.55)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    pot = bpy.context.object
    pot.name = "WaterPot_Lota"
    sphere("Lota_Body", (0, 0, 0), (0.145, 0.145, 0.135), pot_mat, parent=pot)
    cylinder("Lota_Neck", (0, 0, 0.13), 0.068, 0.075, pot_mat, vertices=18, parent=pot)
    torus("Lota_Rim", (0, 0, 0.165), 0.076, 0.015, rim_mat, parent=pot)

    # Bake pot world position directly from Raju's hand.R bone so it NEVER floats!
    scene = bpy.context.scene
    pour_start_f = 264
    pour_end_f = 342
    ang_bowl = math.atan2(bowl_loc[0] - 0.85, -(bowl_loc[1] - (-1.62)))
    lip_samples = {}

    for f in range(1, TOTAL_FRAMES + 1, 2):
        scene.frame_set(f)
        hand_pos = rig.matrix_world @ rig.pose.bones["hand.R"].head
        fwd = Vector((math.sin(rig.rotation_euler.z), -math.cos(rig.rotation_euler.z), 0.0))
        if pour_start_f <= f <= pour_end_f:
            # Smooth pour tilt pointing pot mouth toward the clay bowl!
            t_in = min(1.0, (f - pour_start_f) / 10.0)
            t_out = min(1.0, (pour_end_f - f) / 10.0)
            tilt_fac = min(t_in, t_out)
            pot.location = hand_pos + fwd * 0.05 + Vector((0, 0, -0.02))
            pot.rotation_euler = (math.radians(82 * tilt_fac), 0.0, ang_bowl)
        else:
            pot.location = hand_pos + fwd * 0.05 + Vector((0, 0, -0.03))
            pot.rotation_euler = (0.0, 0.0, rig.rotation_euler.z)
        pot.keyframe_insert(data_path="location", frame=f)
        pot.keyframe_insert(data_path="rotation_euler", frame=f)
        if pour_start_f <= f <= pour_end_f:
            bpy.context.view_layer.update()
            lip_samples[f] = pot.matrix_world @ Vector((0, 0, 0.165))

    set_interp(pot, "LINEAR")

    # Animated sparkling water droplet stream flowing strictly from actual pot lip into bowl center!
    # Re-sample actual pot lip world position cleanly on every even frame (260..344)
    target_world = Vector((bowl_loc[0], bowl_loc[1], 0.24))
    stream_lips = {}
    for f in range(pour_start_f - 4, pour_end_f + 6, 2):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        stream_lips[f] = pot.matrix_world @ Vector((0, 0, 0.172))

    num_drops = 24
    for i in range(num_drops):
        sphere(f"WaterDrop_{i}", (0, 0, -5), (0.022, 0.022, 0.036), water_mat, segments=10, rings=8)
        d = bpy.context.object
        for f in range(pour_start_f - 4, pour_end_f + 6, 2):
            if pour_start_f + 4 <= f <= pour_end_f - 2:
                lip_world = stream_lips[f]
                phase = (((f - pour_start_f) * 0.14) + (i / num_drops)) % 1.0
                px = lip_world.x + (target_world.x - lip_world.x) * phase
                py = lip_world.y + (target_world.y - lip_world.y) * phase
                pz = lip_world.z + (target_world.z - lip_world.z) * (phase ** 1.65)
                sc = 1.0 - 0.18 * phase
                d.location = (px, py, pz)
                d.scale = (sc, sc, sc * 1.25)
            else:
                d.location = (0, 0, -5)
                d.scale = (0.01, 0.01, 0.01)
            d.keyframe_insert(data_path="location", frame=f)
            d.keyframe_insert(data_path="scale", frame=f)
        d.location = (0, 0, -5)
        d.scale = (0.01, 0.01, 0.01)
        d.keyframe_insert(data_path="location", frame=1)
        d.keyframe_insert(data_path="scale", frame=1)
        d.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)
        d.keyframe_insert(data_path="scale", frame=TOTAL_FRAMES)
        set_interp(d, "CONSTANT")


def animate_farmer(rig, bowl_loc):
    # Raju's root path: walks smoothly right up next to the clay bowl!
    start_pos = (2.85, -0.35, 0.0)
    mid_pos = (1.78, -1.05, 0.0)
    stop_pos = (0.88, -1.62, 0.0)
    ang_walk = math.atan2(stop_pos[0] - start_pos[0], -(stop_pos[1] - start_pos[1]))
    ang_bowl = math.atan2(bowl_loc[0] - stop_pos[0], -(bowl_loc[1] - stop_pos[1]))

    rig.location = start_pos
    rig.rotation_euler = (0, 0, ang_walk)
    rig.keyframe_insert(data_path="location", frame=1)
    rig.keyframe_insert(data_path="rotation_euler", frame=1)

    rig.location = mid_pos
    rig.rotation_euler = (0, 0, ang_walk)
    rig.keyframe_insert(data_path="location", frame=115)
    rig.keyframe_insert(data_path="rotation_euler", frame=115)

    rig.location = stop_pos
    rig.rotation_euler = (0, 0, ang_bowl)
    rig.keyframe_insert(data_path="location", frame=215)
    rig.keyframe_insert(data_path="rotation_euler", frame=215)

    rig.keyframe_insert(data_path="location", frame=TOTAL_FRAMES)
    rig.keyframe_insert(data_path="rotation_euler", frame=TOTAL_FRAMES)
    set_interp(rig, "BEZIER")

    # 1) Natural walk cycle using verified local rotation axes (frames 1 -> 210)
    # thigh -X = forward, shin +X = knee bend back, upper_arm +X = forward, forearm +X = bend forward
    for f in range(1, 212, 6):
        t = (f - 1) / 24.0
        phase = t * 2.0 * math.pi * 1.15
        sw = math.sin(phase)
        bob = 0.018 * abs(math.cos(phase))

        rig.pose.bones["hips"].location.z = bob
        rig.pose.bones["hips"].keyframe_insert(data_path="location", frame=f)

        set_bone_rot(rig, "thigh.L", rx_deg=-22 * sw, frame=f)
        set_bone_rot(rig, "thigh.R", rx_deg=22 * sw, frame=f)
        set_bone_rot(rig, "shin.L", rx_deg=max(0.0, 26 * sw), frame=f)
        set_bone_rot(rig, "shin.R", rx_deg=max(0.0, -26 * sw), frame=f)
        # Left arm swings naturally; right arm carries the brass lota forward steadily
        set_bone_rot(rig, "upper_arm.L", rx_deg=18 * sw, rz_deg=5, frame=f)
        set_bone_rot(rig, "forearm.L", rx_deg=14 + 8 * max(0.0, sw), frame=f)
        set_bone_rot(rig, "upper_arm.R", rx_deg=32 - 4 * sw, rz_deg=-4, frame=f)
        set_bone_rot(rig, "forearm.R", rx_deg=38, frame=f)
        set_bone_rot(rig, "spine", rx_deg=4, ry_deg=4 * sw, frame=f)
        set_bone_rot(rig, "chest", rx_deg=3, ry_deg=-4 * sw, frame=f)
        set_bone_rot(rig, "head", rx_deg=6 if f > 120 else 2, rz_deg=4 * math.sin(t * 1.4), frame=f)

    # 2) Stop, lean warmly forward toward the puppy, reach & pour water RIGHT INTO the bowl,
    #    then stand proudly and wave happily!
    action_keys = [
        # (frame, hips_z, spine_rx, chest_rx, head_rx, head_rz, thigh_rx, shin_rx, uarmR_rx, farmR_rx, uarmL_rx, uarmL_rz, farmL_rx)
        (225, 0.0, 8, 5, 10, 0, 0, 0, 32, 34, 8, 6, 12),
        (254, -0.52, 24, 14, 18, 0, -26, 40, 48, 28, 18, 8, 18),
        (268, -0.58, 28, 16, 20, 0, -28, 44, 54, 18, 20, 10, 20),
        (338, -0.58, 28, 16, 18, -3, -28, 44, 56, 16, 20, 10, 20),
        (368, 0.0, 4, 2, 8, 0, 0, 0, 28, 32, 10, 6, 12),
        (402, 0.0, 2, 1, 6, -4, 0, 0, 26, 30, 92, 18, 46),   # warm friendly forward wave!
        (426, 0.0, 2, 1, 8, 3, 0, 0, 26, 30, 96, 34, 28),
        (450, 0.0, 2, 1, 6, -2, 0, 0, 26, 30, 90, 16, 48),
        (480, 0.0, 0, 0, 6, 0, 0, 0, 26, 30, 12, 6, 14),
    ]
    for (f, hz, s_rx, c_rx, h_rx, h_rz, th_rx, sh_rx, ur_rx, fr_rx, ul_rx, ul_rz, fl_rx) in action_keys:
        rig.pose.bones["hips"].location.z = hz
        rig.pose.bones["hips"].keyframe_insert(data_path="location", frame=f)
        set_bone_rot(rig, "spine", rx_deg=s_rx, frame=f)
        set_bone_rot(rig, "chest", rx_deg=c_rx, frame=f)
        set_bone_rot(rig, "head", rx_deg=h_rx, rz_deg=h_rz, frame=f)
        set_bone_rot(rig, "thigh.L", rx_deg=th_rx, frame=f)
        set_bone_rot(rig, "thigh.R", rx_deg=th_rx, frame=f)
        set_bone_rot(rig, "shin.L", rx_deg=sh_rx, frame=f)
        set_bone_rot(rig, "shin.R", rx_deg=sh_rx, frame=f)
        set_bone_rot(rig, "upper_arm.R", rx_deg=ur_rx, rz_deg=8, frame=f)
        set_bone_rot(rig, "forearm.R", rx_deg=fr_rx, frame=f)
        set_bone_rot(rig, "upper_arm.L", rx_deg=ul_rx, rz_deg=ul_rz, frame=f)
        set_bone_rot(rig, "forearm.L", rx_deg=fl_rx, frame=f)

    set_interp(rig, "BEZIER")


def setup_cinematic_cameras(scene):
    """4 distinct cinematic camera cuts with smooth dolly movement within each shot."""
    shot_defs = [
        # (name, f_start, f_end, loc_start, tgt_start, loc_end, tgt_end, lens)
        ("Cam_Establishing", 1, 120, (-5.4, -10.2, 3.6), (0.6, 0.2, 1.45), (-2.8, -8.2, 2.7), (0.4, -0.5, 1.15), 34),
        ("Cam_RajuWalk", 121, 240, (-1.9, -5.8, 1.65), (1.1, -1.2, 0.98), (-1.1, -4.7, 1.42), (0.55, -1.5, 0.85), 40),
        ("Cam_PourWater", 241, 360, (-1.15, -4.95, 1.56), (0.38, -1.62, 0.88), (-0.75, -4.55, 1.48), (0.36, -1.62, 0.82), 38),
        ("Cam_HappyEnding", 361, 480, (-0.82, -3.35, 0.78), (0.28, -1.64, 0.48), (-5.2, -9.8, 3.45), (0.7, 0.2, 1.42), 36),
    ]
    for cname, fs, fe, ls, ts, le, te, lens in shot_defs:
        bpy.ops.object.camera_add(location=ls)
        cam = bpy.context.object
        cam.name = cname
        cam.data.lens = lens
        cam.data.clip_end = 250.0

        cam.location = ls
        cam.rotation_euler = look_at_quat(ls, ts)
        cam.keyframe_insert(data_path="location", frame=fs)
        cam.keyframe_insert(data_path="rotation_euler", frame=fs)

        cam.location = le
        cam.rotation_euler = look_at_quat(le, te)
        cam.keyframe_insert(data_path="location", frame=fe)
        cam.keyframe_insert(data_path="rotation_euler", frame=fe)
        set_interp(cam, "BEZIER")

        marker = scene.timeline_markers.new(cname, frame=fs)
        marker.camera = cam

    scene.camera = bpy.data.objects["Cam_Establishing"]


def configure_render(scene, width, height, samples=24):
    scene.render.fps = FPS
    scene.frame_start = 1
    scene.frame_end = TOTAL_FRAMES
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100

    available_engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"

    if hasattr(scene, "eevee"):
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "use_raytracing"):
            scene.eevee.use_raytracing = False  # fast clean rasterized shadows on laptop GPU

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.05


def main():
    args = args_after_doubledash()
    clear_scene()
    scene = bpy.context.scene

    setup_world_and_lighting(scene)
    build_village_environment()

    bowl_loc = (0.35, -1.65, 0.0)
    build_clay_bowl_and_water(bowl_loc)

    puppy_parts = build_puppy((-1.15, -3.15, 0.0))
    animate_puppy(*puppy_parts, bowl_loc)

    farmer_rig = load_farmer_rig()
    animate_farmer(farmer_rig, bowl_loc)
    build_and_animate_pot_and_stream(farmer_rig, bowl_loc)

    setup_cinematic_cameras(scene)

    blend_out = os.path.join(SCRIPT_DIR, "hindi_village_story.blend")

    if "--stills" in args:
        idx = args.index("--stills")
        stills_dir = os.path.abspath(args[idx + 1])
        os.makedirs(stills_dir, exist_ok=True)
        configure_render(scene, 960, 540, samples=16)
        if hasattr(scene.render.image_settings, "media_type"):
            scene.render.image_settings.media_type = "IMAGE"
        scene.render.image_settings.file_format = "PNG"
        bpy.ops.wm.save_as_mainfile(filepath=blend_out)
        for fr in (60, 180, 305, 420):
            scene.frame_set(fr)
            # Ensure active camera tracks timeline marker
            for m in sorted(scene.timeline_markers, key=lambda x: x.frame):
                if m.frame <= fr and m.camera:
                    scene.camera = m.camera
            out_png = os.path.join(stills_dir, f"shot_f{fr:03d}.png")
            scene.render.filepath = out_png
            bpy.ops.render.render(write_still=True)
            print("STILL_DONE", out_png)
        return

    if not args:
        raise SystemExit("Usage: blender -b -t 6 --python build_hindi_village_story.py -- <output.mp4> [--preview] OR --stills <dir>")

    output_mp4 = os.path.abspath(args[0])
    preview = "--preview" in args[1:]
    os.makedirs(os.path.dirname(output_mp4) or ".", exist_ok=True)

    width, height, samples = (640, 360, 12) if preview else (1280, 720, 20)
    configure_render(scene, width, height, samples=samples)
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type = "VIDEO"
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = output_mp4

    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"Rendering {TOTAL_FRAMES} frames to {output_mp4} at {width}x{height} {FPS}fps")
    bpy.ops.render.render(animation=True)
    print("STORY_RENDER_FINISHED", output_mp4)


if __name__ == "__main__":
    main()
