import bpy
import sys
import json
import math
import os
from mathutils import Vector

def args_after_doubledash():
    args = sys.argv
    return args[args.index("--")+1:] if "--" in args else []

def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        pass

def mat(name, color, roughness=0.8, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = roughness
    bs.inputs["Metallic"].default_value = metallic
    return m

def assign(obj, material):
    if material: obj.data.materials.append(material)
    return obj

def cube(name, loc, scale, material, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(o,material)
    if bevel:
        mod=o.modifiers.new("Soft edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

def uv(name, loc, scale, material, segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(o,material); bpy.ops.object.shade_smooth()
    return o

def cylinder(name, loc, radius, depth, material, vertices=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; assign(o,material); return o

def look_at(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

def make_proxy_character(spec, index):
    x,y,z=spec.get("position",[0,0,0])
    scale=spec.get("scale",1.0)
    skin=mat(f"Skin_{index}",(0.48,0.27,0.17))
    cloth=mat(f"Cloth_{index}",tuple(spec.get("color",[0.25,0.35,0.55])))
    dark=mat(f"Hair_{index}",(0.045,0.03,0.02))
    # Group all proxy parts under an empty so the whole figure can move.
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(x,y,z))
    root=bpy.context.object; root.name=spec.get("id",f"proxy_{index}")
    parts=[]
    def part(obj, local):
        obj.location=(x+local[0]*scale,y+local[1]*scale,z+local[2]*scale)
        obj.scale=obj.scale*scale
        obj.parent=root; parts.append(obj); return obj
    part(uv("torso",(0,0,0),(0.32,0.22,0.48),cloth), (0,0,1.25))
    part(uv("head",(0,0,0),(0.23,0.22,0.28),skin), (0,0,1.93))
    part(uv("hair",(0,0,0),(0.235,0.225,0.12),dark), (0,0,2.13))
    # Simple facial marks oriented toward -Y.
    eye=mat(f"Eye_{index}",(0.02,0.015,0.01))
    for ex in (-0.085,0.085):
        part(uv("eye",(0,0,0),(0.025,0.018,0.025),eye),(ex,-0.205,1.98))
    # arms and legs as tapered capsules (proxy only)
    for side in (-1,1):
        arm=uv("arm",(0,0,0),(0.105,0.12,0.34),cloth)
        part(arm,(side*0.39,0,1.35))
        leg=uv("leg",(0,0,0),(0.13,0.14,0.42),dark)
        part(leg,(side*0.16,0,0.48))
    return root

def create_world(scene):
    world=bpy.data.worlds.new("StoryWorld") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world=world; world.use_nodes=True
    world.node_tree.nodes["Background"].inputs[0].default_value=(0.22,0.34,0.52,1)
    world.node_tree.nodes["Background"].inputs[1].default_value=0.7

def environment(env):
    ground=mat("Ground",(0.19,0.31,0.13))
    wall=mat("Mud plaster",(0.62,0.43,0.27))
    roof=mat("Terracotta",(0.27,0.09,0.045))
    trunk=mat("Tree bark",(0.19,0.095,0.045))
    leaves=mat("Leaf green",(0.08,0.25,0.075))
    cube("Ground",(0,0,-0.18),(80,80,0.3),ground)
    kind=env.get("type","village")
    if kind in ("village","rural"):
        cube("Village house",(4,3,1.35),(4,3,2.7),wall,0.08)
        # gable-like roof
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.8, radius2=0.05, depth=1.5, location=(4,3,3.35), rotation=(0,0,math.pi/4))
        assign(bpy.context.object,roof)
        cube("Door",(4,1.47,0.85),(0.8,0.08,1.7),trunk,0.03)
        for tx,ty in [(-5,4),(-2,7),(7,-2)]:
            cylinder("Tree trunk",(tx,ty,1),0.22,2,trunk)
            uv("Tree canopy",(tx,ty,2.5),(1.2,1.1,1.2),leaves)
    elif kind=="forest":
        for tx in range(-8,9,3):
            cylinder("Tree trunk",(tx,3,2),0.25,4,trunk)
            uv("Tree canopy",(tx,3,4.3),(1.5,1.3,1.6),leaves)
    elif kind=="room":
        cube("Back wall",(0,5,3),(16,0.3,6),wall)
        cube("Side wall",(-7,0,3),(0.3,10,6),wall)
    # path
    pathmat=mat("Path",(0.36,0.28,0.18))
    cube("Path",(0,0,0.0),(2.8,35,0.05),pathmat)

def setup_camera(scene, cam_spec):
    bpy.ops.object.camera_add(location=tuple(cam_spec.get("location",[7,-12,6])))
    cam=bpy.context.object; cam.name="StoryCamera"
    look_at(cam,cam_spec.get("target",[0,0,1.2]))
    cam.data.lens=cam_spec.get("lens",42)
    scene.camera=cam

def setup_lights():
    bpy.ops.object.light_add(type="AREA", location=(0,-6,9))
    key=bpy.context.object; key.name="KeyLight"; key.data.energy=1700; key.data.shape="DISK"; key.data.size=8
    look_at(key,(0,0,1))
    bpy.ops.object.light_add(type="AREA", location=(-6,2,5))
    fill=bpy.context.object; fill.name="FillLight"; fill.data.energy=800; fill.data.size=7
    look_at(fill,(0,0,1))

def iter_action_fcurves(action):
    if hasattr(action, "fcurves"):
        yield from action.fcurves
    elif hasattr(action, "layers"):
        for layer in action.layers:
            for strip in layer.strips:
                for cb in getattr(strip, "channelbags", []):
                    yield from cb.fcurves

def animate_root(root, action, start, end, fps):
    # Whole-character blocking animation. Production rigs should use their own action clips.
    root.location.x -= 0.0
    root.keyframe_insert(data_path="location", frame=start)
    if action in ("walk","run"):
        root.location.x += 2.0 if action=="walk" else 3.2
    elif action=="turn":
        root.rotation_euler.z += math.radians(120)
    elif action=="sit":
        root.location.z -= 0.45
    root.keyframe_insert(data_path="location", frame=end)
    root.keyframe_insert(data_path="rotation_euler", frame=start)
    root.keyframe_insert(data_path="rotation_euler", frame=end)
    if root.animation_data and root.animation_data.action:
        for fc in iter_action_fcurves(root.animation_data.action):
            for kp in fc.keyframe_points: kp.interpolation="BEZIER"

def main():
    args=args_after_doubledash()
    if len(args)<2:
        raise SystemExit("Usage: blender -b -t 6 --python render_story.py -- scene.json output.mp4 [--preview]")
    json_path=os.path.abspath(args[0]); output=os.path.abspath(args[1]); preview="--preview" in args[2:]
    with open(json_path,encoding="utf-8") as f: spec=json.load(f)
    clear_scene()
    scene=bpy.context.scene
    fps=int(spec.get("fps",24)); scene.render.fps=fps
    width,height=spec.get("resolution",[1280,720])
    if preview: width,height=min(width,640),min(height,360)
    scene.render.resolution_x=width; scene.render.resolution_y=height; scene.render.resolution_percentage=100
    if hasattr(scene.render.image_settings, "media_type"):
        scene.render.image_settings.media_type="VIDEO"
    scene.render.image_settings.file_format="FFMPEG"
    scene.render.ffmpeg.format="MPEG4"; scene.render.ffmpeg.codec="H264"; scene.render.ffmpeg.constant_rate_factor="MEDIUM"
    scene.render.filepath=output
    available_engines={e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
    scene.render.engine="BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in available_engines else "BLENDER_EEVEE"
    scene.render.image_settings.color_mode="RGB"
    scene.view_settings.view_transform="AgX"
    create_world(scene)
    environment(spec.get("environment",{}))
    setup_camera(scene,spec.get("camera",{})); setup_lights()
    frame=1
    for i,ch in enumerate(spec.get("characters",[])):
        if ch.get("asset_blend"):
            print("External character asset requested but not auto-appended by starter renderer:",ch["asset_blend"])
        root=make_proxy_character(ch,i)
        duration=float(ch.get("duration",spec.get("duration",8)))
        end=frame+max(1,int(duration*fps))-1
        animate_root(root,ch.get("action","idle"),frame,end,fps)
    duration=float(spec.get("duration",8))
    scene.frame_start=1; scene.frame_end=max(2,int(duration*fps))
    scene.frame_set(1)
    scene.render.image_settings.color_mode="RGB"
    os.makedirs(os.path.dirname(output) or ".",exist_ok=True)
    print(f"Rendering {scene.frame_end} frames to {output} at {width}x{height} {fps}fps")
    bpy.ops.render.render(animation=True)
    print("RENDER_FINISHED",output)

if __name__=="__main__":
    main()
