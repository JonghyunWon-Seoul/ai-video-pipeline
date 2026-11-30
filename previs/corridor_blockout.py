"""Grey corridor blockout for a Seedance 2.5 reference video (Blender 4.2+ / 5.x).

What it builds
- A 1.8 m wide, 2.4 m high, 12 m long corridor of plain grey boxes with one door at the end.
  No textures, no pattern, no mood light: the video model copies visible detail, so the
  set stays a coarse layout and the real place is described in the prompt.
- One person as a 1.7 m capsule with red/white horizontal stripes and a white dot at head
  height on the side the person faces (position, size and facing only, no limbs).
  0-2.5 s: walks from frame left to frame right; 2.5-3.3 s: turns to face the door; then stands.
- Camera: 35 mm, eye height 1.6 m, tilted 8 degrees down. Moves forward 3 m at constant speed
  over 5 s, from a wide shot to a medium shot with the person on the right third.
- Output: 1280x720, 24 fps, 120 frames, H.264 MP4 without sound, Workbench (fast, flat grey).

Run: open Blender, Scripting tab -> open this file -> Run Script. Or from a terminal:
    blender --python corridor_blockout.py
Then Render -> Render Animation (Cmd/Ctrl+F12). The MP4 lands in //renders/ next to the .blend.
Through Claude + mcp-for-blender the same steps were run as three execute_blender_code calls.
"""
import math
import bpy, bmesh

sc = bpy.context.scene

# ---------------- clean the default scene, keep (or make) one camera ----------------
for n in ("Cube", "Light"):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)
if sc.camera is None:
    cam_data = bpy.data.cameras.new("Camera"); cam = bpy.data.objects.new("Camera", cam_data)
    sc.collection.objects.link(cam); sc.camera = cam


def mat(name, rgb):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)            # what Workbench shows
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1)
        bsdf.inputs["Roughness"].default_value = 1.0
    return m


# ---------------- set ----------------
col = bpy.data.collections.get("SET") or bpy.data.collections.new("SET")
if col.name not in sc.collection.children: sc.collection.children.link(col)


def box(name, center, size, m):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = center; o.scale = size
    o.data.materials.append(m)
    col.objects.link(o)
    return o


W, H, L, T = 1.8, 2.4, 12.0, 0.2   # width, ceiling height, length, wall thickness (metres)
box("Floor",    (0, L / 2, -T / 2),          (W + 2 * T, L, T), mat("grey_floor", (0.30, 0.30, 0.30)))
box("Ceiling",  (0, L / 2, H + T / 2),       (W + 2 * T, L, T), mat("grey_ceil",  (0.65, 0.65, 0.65)))
box("Wall_L",   (-W / 2 - T / 2, L / 2, H / 2), (T, L, H),      mat("grey_wall",  (0.55, 0.55, 0.55)))
box("Wall_R",   ( W / 2 + T / 2, L / 2, H / 2), (T, L, H),      mat("grey_wall",  (0.55, 0.55, 0.55)))
box("Wall_End", (0, L + T / 2, H / 2),       (W, T, H),         mat("grey_wall",  (0.55, 0.55, 0.55)))
box("Door",     (0.3, L - 0.02, 1.05),       (0.9, 0.06, 2.1),  mat("grey_door",  (0.38, 0.38, 0.38)))

# ---------------- person: striped capsule, origin at the feet, front = local +Y ----------------
R, HT, SEGS, BAND = 0.25, 1.7, 32, 0.15
prof = [(R * math.cos(-math.pi / 2 + math.pi / 2 * i / 8), R + R * math.sin(-math.pi / 2 + math.pi / 2 * i / 8)) for i in range(9)]
prof += [(R, R + (HT - 2 * R) * i / 12) for i in range(1, 12)]
prof += [(R * math.cos(math.pi / 2 * i / 8), HT - R + R * math.sin(math.pi / 2 * i / 8)) for i in range(9)]
me = bpy.data.meshes.new("PERSON_mesh"); bm = bmesh.new()
rows = [[bm.verts.new((r * math.cos(2 * math.pi * s / SEGS), r * math.sin(2 * math.pi * s / SEGS), z)) for s in range(SEGS)]
        for r, z in prof]
for k in range(len(rows) - 1):
    for s in range(SEGS):
        try: bm.faces.new((rows[k][s], rows[k][(s + 1) % SEGS], rows[k + 1][(s + 1) % SEGS], rows[k + 1][s]))
        except ValueError: pass
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(me); bm.free()
for n in ("PERSON", "PERSON_dot"):
    o = bpy.data.objects.get(n)
    if o: bpy.data.objects.remove(o, do_unlink=True)
person = bpy.data.objects.new("PERSON", me); sc.collection.objects.link(person)
person.data.materials.append(mat("pill_red", (0.80, 0.06, 0.05)))
person.data.materials.append(mat("pill_white", (0.92, 0.92, 0.92)))
for f in person.data.polygons:
    f.material_index = int(f.center.z // BAND) % 2; f.use_smooth = True

dme = bpy.data.meshes.new("PERSON_dot_mesh"); bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.06); bm.to_mesh(dme); bm.free()
dot = bpy.data.objects.new("PERSON_dot", dme); sc.collection.objects.link(dot)
dot.data.materials.append(mat("pill_dot", (1.0, 1.0, 1.0)))
dot.parent = person; dot.location = (0, R + 0.01, 1.52)

person.location = (-0.55, 11.0, 0.0)
def key(f, x, rz):
    person.location.x = x; person.rotation_euler = (0, 0, math.radians(rz))
    person.keyframe_insert("location", frame=f); person.keyframe_insert("rotation_euler", frame=f)
key(1, -0.55, -90)   # facing screen right while walking
key(60, 0.30, -90)
key(80, 0.30, 0)     # turned to the door
key(120, 0.30, 0)

# ---------------- camera: 35 mm, 3 m push over 5 s at constant speed ----------------
cam = sc.camera
cam.animation_data_clear()
cam.data.lens = 35; cam.data.sensor_width = 36; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.05
cam.rotation_mode = 'XYZ'; cam.rotation_euler = (math.radians(82), 0, 0)
cam.location = (0, 6.0, 1.6); cam.keyframe_insert("location", frame=1)
cam.location = (0, 9.0, 1.6); cam.keyframe_insert("location", frame=120)


def set_linear(obj):
    act = obj.animation_data.action
    curves = list(getattr(act, "fcurves", []) or [])
    try:  # Blender 4.4+/5.x layered actions
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    curves += list(cb.fcurves)
    except AttributeError:
        pass
    for fc in curves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
set_linear(cam)

# ---------------- render settings ----------------
sc.frame_start, sc.frame_end = 1, 120
sc.render.fps = 24
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_shadows = True; sh.show_cavity = False
if sc.world is None: sc.world = bpy.data.worlds.new("World")
sc.world.color = (0.2, 0.2, 0.2)
sc.render.image_settings.file_format = 'FFMPEG'
ff = sc.render.ffmpeg
ff.format = 'MPEG4'; ff.codec = 'H264'; ff.audio_codec = 'NONE'; ff.constant_rate_factor = 'HIGH'
sc.render.filepath = "//renders/corridor_blockout_"

sc.frame_set(60)
print("camera at frame 60:", tuple(round(v, 2) for v in cam.location), "(expect y = 7.49 for a linear move)")
sc.frame_set(1)
