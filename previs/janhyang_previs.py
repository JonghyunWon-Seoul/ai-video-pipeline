"""잔향(JANHYANG) J-15 광고 「합주실의 밤」 프리비즈 블록아웃.

Blender 5.x에서 실행한다 (Scripting 탭 또는 mcp-for-blender).
- 합주실 4.5 x 3.5 x 2.6 m, 문은 남쪽 벽 가운데 (문 0.9 x 2.05 m, 창 0.30 x 0.40 m, 바닥에서 1.4 m)
- 복도 1.6 x 10 x 2.4 m, 합주실 문이 복도의 막다른 끝 벽이 된다
- 인물은 높이가 맞는 회색 프록시 (A 기타리스트 앉음, B 드러머, C 베이시스트)
- 샷마다 카메라를 만들고 타임라인 마커로 카메라를 바꿔 30초 애니매틱 한 줄로 이어 붙인다

좌표: 미터, Z 위, X 동쪽(방에서 문을 보고 섰을 때 왼쪽), Y 북쪽(방 안쪽). 복도는 Y가 음수.
"""
import bpy
import math
from mathutils import Vector

FPS = 24
# 샷 구간 (시작 프레임, 끝 프레임) — 30초 = 720프레임, END는 후반에서 붙인다
SHOTS = {
    "S1": (1, 72),     # 3s 베이시스트가 복도로 나감 (와이드 고정)
    "S2": (73, 144),   # 3s 스위치·램프 매크로
    "S3": (145, 240),  # 4s 첫 코드, 미디엄→클로즈업 푸시인
    "S4": (241, 360),  # 5s 180도 아크 (히어로)
    "S5": (361, 480),  # 5s 문 앞에 멈춘 드러머 (핸드헬드)
    "S6": (481, 576),  # 4s 손가락과 노브 클로즈업
    "S7": (577, 648),  # 3s 문창 너머 → 복도 끝 풀아웃 3m
}

GREY = (0.55, 0.55, 0.55, 1)
WALL = (0.50, 0.52, 0.53, 1)
CORR_WALL = (0.56, 0.58, 0.60, 1)
FLOOR = (0.22, 0.22, 0.23, 1)
DOOR = (0.45, 0.53, 0.60, 1)
GLASS = (0.75, 0.85, 0.90, 1)
CREAM = (0.90, 0.86, 0.74, 1)
GRILLE = (0.42, 0.28, 0.18, 1)
METAL = (0.78, 0.78, 0.80, 1)
BLACK = (0.06, 0.06, 0.06, 1)
TUBE = (0.95, 0.97, 1.0, 1)
SKIN = (0.85, 0.72, 0.62, 1)


def reset():
    """현재 파일의 오브젝트·컬렉션·마커만 지운다 (애드온 연결이 끊기지 않게 공장 초기화는 쓰지 않음)."""
    sc = bpy.context.scene
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    sc.timeline_markers.clear()
    bpy.data.orphans_purge(do_recursive=True)


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def box(name, x0, x1, y0, y1, z0, z1, color=GREY, c="Set", parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.active_object
    o.name = name
    o.scale = (x1 - x0, y1 - y0, z1 - z0)
    o.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    bpy.ops.object.transform_apply(scale=True)
    o.color = color
    move(o, c)
    if parent:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def cyl(name, loc, r, depth, rot=(0, 0, 0), color=GREY, c="Set", verts=24):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object
    o.name = name
    o.color = color
    move(o, c)
    return o


def sphere(name, loc, r, color=GREY, c="Set"):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=12)
    o = bpy.context.active_object
    o.name = name
    o.color = color
    move(o, c)
    return o


def move(o, cname):
    target = coll(cname)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    target.objects.link(o)


def empty(name, loc, c="Rigs"):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    o.empty_display_size = 0.2
    coll(c).objects.link(o)
    return o


def parent_keep(child, parent):
    bpy.context.view_layer.update()
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_world.inverted()


# ---------------------------------------------------------------- 공간
def build_room():
    # 바닥·천장
    box("Room_Floor", 0, 4.5, 0, 3.5, -0.05, 0, FLOOR)
    box("Room_Ceiling", -0.15, 4.65, -0.15, 3.65, 2.6, 2.7, GREY, c="Ceilings")
    # 벽 (두께 0.15)
    box("Room_Wall_N", -0.15, 4.65, 3.5, 3.65, 0, 2.6, WALL)
    box("Room_Wall_W", -0.15, 0, 0, 3.5, 0, 2.6, WALL)
    box("Room_Wall_E", 4.5, 4.65, 0, 3.5, 0, 2.6, WALL)
    # 남쪽 벽: 문 구멍 x 1.8–2.7, 높이 2.05
    box("Room_Wall_S_L", -0.15, 1.8, -0.15, 0, 0, 2.6, WALL)
    box("Room_Wall_S_R", 2.7, 4.65, -0.15, 0, 0, 2.6, WALL)
    box("Room_Wall_S_Top", 1.8, 2.7, -0.15, 0, 2.05, 2.6, WALL)
    # 형광등 두 줄 (한 줄만 켜진 설정)
    cyl("Room_Tube_On", (1.5, 1.75, 2.56), 0.03, 2.4, rot=(math.pi / 2, 0, 0), color=TUBE)
    cyl("Room_Tube_Off", (3.0, 1.75, 2.56), 0.03, 2.4, rot=(math.pi / 2, 0, 0), color=(0.6, 0.62, 0.63, 1))


def build_door():
    # 경첩은 서쪽 모서리(x=1.8). 열면 방 안쪽(+Y)으로 90도
    hinge = empty("Door_Hinge", (1.8, -0.075, 0))
    parts = [
        box("Door_L", 1.8, 2.1, -0.105, -0.045, 0, 2.05, DOOR),
        box("Door_R", 2.4, 2.7, -0.105, -0.045, 0, 2.05, DOOR),
        box("Door_Bottom", 2.1, 2.4, -0.105, -0.045, 0, 1.4, DOOR),
        box("Door_Top", 2.1, 2.4, -0.105, -0.045, 1.8, 2.05, DOOR),
        cyl("Door_Knob", (2.6, -0.14, 1.0), 0.03, 0.06, rot=(math.pi / 2, 0, 0), color=METAL),
    ]
    for p in parts:
        parent_keep(p, hinge)
    return hinge


def build_corridor():
    # 복도 x 1.45–3.05 (폭 1.6), y -10.15 ~ -0.15 (길이 10), 높이 2.4
    box("Corr_Floor", 1.45, 3.05, -10.15, -0.15, -0.05, 0, (0.30, 0.30, 0.30, 1))
    box("Corr_Ceiling", 1.3, 3.2, -10.3, -0.15, 2.4, 2.5, GREY, c="Ceilings")
    box("Corr_Wall_W", 1.3, 1.45, -10.15, -0.15, 0, 2.4, CORR_WALL)
    box("Corr_Wall_E", 3.05, 3.2, -10.15, -0.15, 0, 2.4, CORR_WALL)
    box("Corr_Wall_End", 1.3, 3.2, -10.3, -10.15, 0, 2.4, CORR_WALL)
    # 양쪽 철문 (닫힘), 드러머 방은 서쪽 y=-4.2
    for i, (side, y) in enumerate([("E", -2.6), ("W", -4.2), ("E", -6.2), ("W", -7.6), ("E", -9.0)]):
        if side == "W":
            box(f"Corr_Door_{i}", 1.45, 1.49, y - 0.45, y + 0.45, 0, 2.05, DOOR)
        else:
            box(f"Corr_Door_{i}", 3.01, 3.05, y - 0.45, y + 0.45, 0, 2.05, DOOR)
    # 복도 가운데 형광등 하나 (조금 깜빡임)
    cyl("Corr_Tube", (2.25, -5.0, 2.36), 0.03, 1.2, rot=(math.pi / 2, 0, 0), color=TUBE)
    # 천장 배관
    cyl("Corr_Pipe", (2.85, -5.15, 2.3), 0.04, 10.0, rot=(math.pi / 2, 0, 0), color=(0.4, 0.4, 0.4, 1))


# ---------------------------------------------------------------- 소품
def build_j15():
    # J-15: 폭 0.50, 깊이 0.24, 높이 0.42. 앞면이 로컬 -Y
    root = empty("J15", (2.95, 1.75, 0))
    p = [
        box("J15_Cab", -0.25, 0.25, -0.12, 0.12, 0.02, 0.44, CREAM),
        box("J15_Grille", -0.22, 0.22, -0.125, -0.12, 0.05, 0.33, GRILLE),
        box("J15_Panel", -0.22, 0.22, -0.125, -0.12, 0.345, 0.405, METAL),
        box("J15_Handle", -0.08, 0.08, -0.015, 0.015, 0.44, 0.47, BLACK),
    ]
    for k, x in enumerate([-0.12, -0.05, 0.02]):
        p.append(cyl(f"J15_Knob{k}", (x, -0.135, 0.375), 0.018, 0.025, rot=(math.pi / 2, 0, 0), color=BLACK))
    p.append(cyl("J15_Switch", (0.11, -0.135, 0.375), 0.006, 0.03, rot=(math.pi / 2, 0, 0), color=METAL))
    lamp = sphere("J15_Lamp", (0.17, -0.13, 0.375), 0.012, color=(0.25, 0.05, 0.05, 1))
    p.append(lamp)
    for k, x in enumerate([-0.06, 0.0, 0.06]):
        p.append(cyl(f"J15_Tube{k}", (x, 0.08, 0.36), 0.015, 0.06, color=(0.5, 0.45, 0.4, 1)))
    for o in p:
        o.location += root.location
        parent_keep(o, root)
    root.rotation_euler.z = math.radians(-40)  # 앞면이 남서쪽(기타리스트와 문 사이)을 향함
    return root, lamp


def build_room_props():
    # 드럼 세트 (북동쪽 구석)
    cyl("Drum_Kick", (3.75, 2.9, 0.28), 0.28, 0.4, rot=(math.pi / 2, 0, math.radians(-30)), color=(0.15, 0.15, 0.15, 1))
    cyl("Drum_Snare", (3.35, 2.55, 0.6), 0.18, 0.15, color=(0.7, 0.7, 0.7, 1))
    cyl("Drum_FloorTom", (4.15, 2.55, 0.45), 0.2, 0.4, color=(0.15, 0.15, 0.15, 1))
    cyl("Drum_Ride", (4.2, 3.05, 1.05), 0.26, 0.01, color=(0.6, 0.5, 0.25, 1))
    cyl("Drum_Crash", (3.3, 3.1, 1.15), 0.22, 0.01, color=(0.6, 0.5, 0.25, 1))
    cyl("Drum_HiHat", (3.05, 2.85, 0.95), 0.18, 0.02, color=(0.6, 0.5, 0.25, 1))
    box("Drum_Rug", 2.95, 4.5, 2.1, 3.5, 0, 0.01, (0.3, 0.22, 0.2, 1))
    # 서쪽 벽의 낡은 앰프들 (패널 글자 없음)
    box("OldAmp_1", 0.0, 0.32, 0.4, 1.05, 0, 0.55, BLACK)
    box("OldAmp_2", 0.0, 0.32, 2.7, 3.35, 0, 0.75, BLACK)
    box("BassAmp", 0.0, 0.45, 1.6, 2.2, 0, 0.9, (0.1, 0.1, 0.1, 1))
    cyl("MicStand", (0.8, 3.0, 0.75), 0.012, 1.5, color=BLACK)
    cyl("MusicStand", (1.0, 0.6, 0.6), 0.01, 1.2, color=BLACK)


# ---------------------------------------------------------------- 인물 프록시
def person(name, height, loc, facing_deg, color, hair, seated=False, c="People"):
    """높이에 맞춘 단순 프록시. facing_deg: 얼굴이 향하는 방향(0=+X 동쪽, -90=-Y 남쪽)."""
    root = empty(name, loc, c="Rigs")
    s = height / 1.8
    parts = []
    if seated:
        parts.append(cyl(f"{name}_Stool", (0, 0, 0.31), 0.17, 0.62, color=BLACK, c=c))
        parts.append(box(f"{name}_Hips", -0.17, 0.17, -0.12, 0.12, 0.62, 0.78, color, c=c))
        parts.append(box(f"{name}_ThighL", 0.02, 0.15, -0.5, 0.0, 0.62, 0.74, color, c=c))
        parts.append(box(f"{name}_ThighR", -0.15, -0.02, -0.5, 0.0, 0.62, 0.74, color, c=c))
        parts.append(box(f"{name}_ShinL", 0.03, 0.14, -0.55, -0.43, 0.0, 0.66, color, c=c))
        parts.append(box(f"{name}_ShinR", -0.14, -0.03, -0.55, -0.43, 0.0, 0.66, color, c=c))
        z0 = 0.78
    else:
        leg = 0.86 * s
        parts.append(box(f"{name}_LegL", 0.03, 0.15, -0.06, 0.06, 0, leg, color, c=c))
        parts.append(box(f"{name}_LegR", -0.15, -0.03, -0.06, 0.06, 0, leg, color, c=c))
        z0 = leg
    torso = 0.58 * s
    parts.append(box(f"{name}_Torso", -0.19 * s, 0.19 * s, -0.1, 0.1, z0, z0 + torso, color, c=c))
    parts.append(box(f"{name}_ArmL", 0.2 * s, 0.27 * s, -0.05, 0.05, z0 + 0.02, z0 + torso - 0.02, color, c=c))
    parts.append(box(f"{name}_ArmR", -0.27 * s, -0.2 * s, -0.05, 0.05, z0 + 0.02, z0 + torso - 0.02, color, c=c))
    hz = z0 + torso + 0.14 * s
    parts.append(sphere(f"{name}_Head", (0, 0, hz), 0.11 * s, color=SKIN, c=c))
    parts.append(sphere(f"{name}_Hair", (0, 0.025, hz + 0.02), 0.115 * s, color=hair, c=c))
    # 얼굴 방향 표시 (코)
    parts.append(box(f"{name}_Nose", -0.015, 0.015, -0.14 * s, -0.1 * s, hz - 0.02, hz + 0.01, (0.9, 0.3, 0.3, 1), c=c))
    for o in parts:
        o.location += Vector(loc)
        parent_keep(o, root)
    # 프록시는 로컬 -Y를 본다 → facing_deg로 회전
    root.rotation_euler.z = math.radians(facing_deg + 90)
    return root


def beam(name, p0, p1, w, h, color, c="People"):
    """p0에서 p1까지 이어지는 직육면체 (넥 같은 막대)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bpy.ops.mesh.primitive_cube_add(size=1, location=(p0 + p1) / 2)
    o = bpy.context.active_object
    o.name = name
    o.scale = (d.length, w, h)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((1, 0, 0)).rotation_difference(d.normalized())
    o.color = color
    move(o, c)
    return o


def build_guitar(parent):
    """무릎 위 기타 (월드 좌표, A가 (2.25, 2.0)에 남쪽을 보고 앉았을 때 기준).
    바디는 오른쪽 허벅지 위, 넥은 왼쪽(+X)으로 올라가며 J-15 위를 지난다."""
    green = (0.55, 0.78, 0.70, 1)
    body = box("Guitar_Body", 2.06, 2.40, 1.67, 1.73, 0.72, 1.06, green, c="People")
    nut = (3.00, 1.70, 1.17)
    neck = beam("Guitar_Neck", (2.38, 1.70, 0.96), nut, 0.05, 0.03, (0.75, 0.6, 0.4, 1))
    head = beam("Guitar_Head", nut, (3.17, 1.70, 1.22), 0.08, 0.02, green)
    for o in (body, neck, head):
        parent_keep(o, parent)


# ---------------------------------------------------------------- 카메라
def camera(name, loc, target=None, lens=35.0, c="Cameras"):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36
    cam = bpy.data.objects.new(name, data)
    cam.location = loc
    coll(c).objects.link(cam)
    if target is not None:
        t = empty(f"{name}_Target", target, c="Rigs")
        con = cam.constraints.new("TRACK_TO")
        con.target = t
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
    return cam


def key_loc(o, frame, loc):
    o.location = loc
    o.keyframe_insert("location", frame=frame)


def fcurves(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, "layers") and len(act.layers):  # Blender 4.4+ 레이어드 액션
        return [fc for layer in act.layers for strip in layer.strips
                for bag in strip.channelbags for fc in bag.fcurves]
    return list(getattr(act, "fcurves", []))


def set_interp(o, interp):
    for fc in fcurves(o):
        for kp in fc.keyframe_points:
            kp.interpolation = interp


def handheld(o, strength_loc=0.012, strength_rot=0.006, scale=18):
    """가벼운 핸드헬드 흔들림: 위치·회전 F-curve에 노이즈 모디파이어."""
    for fc in fcurves(o):
        if fc.data_path in ("location", "rotation_euler"):
            n = fc.modifiers.new("NOISE")
            n.strength = strength_loc if fc.data_path == "location" else strength_rot
            n.scale = scale
            n.phase = fc.array_index * 7.3


def build():
    reset()
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, SHOTS["S7"][1]
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.render_aa = "FXAA"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "OBJECT"
    sh.show_shadows = True
    sh.show_cavity = True
    sc.world = bpy.data.worlds.new("World") if not sc.world else sc.world
    sc.world.color = (0.02, 0.02, 0.02)

    build_room()
    hinge = build_door()
    build_corridor()
    j15, lamp = build_j15()
    build_room_props()

    A = person("A_Guitarist", 1.85, (2.25, 2.0, 0), -90, (0.08, 0.08, 0.09, 1), (0.05, 0.05, 0.05, 1), seated=True)
    build_guitar(A)
    B = person("B_Drummer", 1.83, (1.75, -4.4, 0), 0, (0.18, 0.14, 0.12, 1), (0.92, 0.86, 0.6, 1))
    C = person("C_Bassist", 1.68, (2.25, -0.45, 0), 90, (0.35, 0.35, 0.37, 1), (0.03, 0.03, 0.03, 1))
    C.rotation_euler.z = 0  # 긱백을 등 뒤(+Y)에 붙이기 위해 잠시 정면(-Y)으로
    bag = box("C_GigBag", -0.13, 0.13, 0.1, 0.2, 0.35, 1.55, BLACK, c="People")
    bag.location += C.location
    parent_keep(bag, C)

    # ---- 문: S1에서만 열림
    hinge.rotation_euler.z = math.radians(90)
    hinge.keyframe_insert("rotation_euler", frame=1)
    hinge.rotation_euler.z = 0
    hinge.keyframe_insert("rotation_euler", frame=SHOTS["S2"][0])
    set_interp(hinge, "CONSTANT")

    # ---- S1: 베이시스트가 문에서 돌아서 "먼저 간다" 후 카메라 쪽으로 걸어나옴
    s, e = SHOTS["S1"]
    C.rotation_euler.z = math.radians(180)  # 방 안(+Y)을 보며 말함
    C.keyframe_insert("rotation_euler", frame=s)
    C.keyframe_insert("rotation_euler", frame=s + 20)
    C.rotation_euler.z = 0  # 복도(-Y) 쪽으로 돌아섬
    C.keyframe_insert("rotation_euler", frame=s + 30)
    key_loc(C, s + 24, (2.25, -0.45, 0))
    key_loc(C, e, (2.1, -3.0, 0))
    C.location = (2.1, -30, 0)  # S1 이후 화면 밖
    C.keyframe_insert("location", frame=e + 1)
    set_interp(C, "LINEAR")

    # ---- S2: 램프 켜짐 (프레임 96)
    lamp.keyframe_insert("color", frame=SHOTS["S2"][0])
    lamp.keyframe_insert("color", frame=95)
    lamp.color = (1.0, 0.15, 0.1, 1)
    lamp.keyframe_insert("color", frame=100)

    # ---- S5: 드러머가 방에서 나와 끝 문 앞에 멈춤
    # 프록시 회전값: 90=동쪽, 180=북쪽(문)을 본다
    s, e = SHOTS["S5"]
    B.location = (1.75, -30, 0)  # S5 전에는 화면 밖
    B.keyframe_insert("location", frame=1)
    B.keyframe_insert("location", frame=s - 1)
    B.location = (1.75, -4.4, 0)
    B.rotation_euler.z = math.radians(90)
    B.keyframe_insert("location", frame=s)
    B.keyframe_insert("rotation_euler", frame=s)
    B.rotation_euler.z = math.radians(170)
    B.keyframe_insert("rotation_euler", frame=s + 30)
    B.location = (2.7, -1.0, 0)  # 문 오른쪽 옆에 멈춰 창 쪽으로 고개
    B.keyframe_insert("location", frame=s + 60)
    B.rotation_euler.z = math.radians(215)
    B.keyframe_insert("rotation_euler", frame=s + 60)
    set_interp(B, "LINEAR")

    # ---- 카메라
    cams = {}
    cams["S1"] = camera("CAM_S1", (2.25, -7.0, 1.5), (2.25, -0.2, 1.2), lens=32)
    cams["S2"] = camera("CAM_S2", (0, 0, 0), None, lens=90)
    # S2: J-15 패널 스위치·램프 매크로 (앰프 로컬 좌표 기준으로 배치)
    m = j15.matrix_world
    cams["S2"].location = m @ Vector((0.32, -0.42, 0.44))
    tgt = empty("CAM_S2_Target", m @ Vector((0.13, -0.13, 0.375)))
    con = cams["S2"].constraints.new("TRACK_TO"); con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"

    cams["S3"] = camera("CAM_S3", (2.25, 0.2, 1.42), (2.25, 2.0, 1.3), lens=50)
    key_loc(cams["S3"], SHOTS["S3"][0], (2.25, 0.2, 1.42))
    key_loc(cams["S3"], SHOTS["S3"][1], (2.25, 0.95, 1.48))
    cams["S3"].constraints[0].target.location = (2.25, 2.0, 1.3)
    t3 = cams["S3"].constraints[0].target
    t3.keyframe_insert("location", frame=SHOTS["S3"][0])
    t3.location = (2.25, 2.0, 1.47)  # 끝에서는 얼굴 중심
    t3.keyframe_insert("location", frame=SHOTS["S3"][1])

    # S4: 기타리스트와 J-15 사이 중심, 반지름 1.35 m, 동쪽 → 남쪽(정면) → 서쪽 180도
    pivot = empty("S4_Pivot", (2.55, 1.85, 0))
    cams["S4"] = camera("CAM_S4", (2.55 + 1.5, 1.85, 1.38), (2.55, 1.85, 1.05), lens=28)
    parent_keep(cams["S4"], pivot)
    pivot.rotation_euler.z = 0
    pivot.keyframe_insert("rotation_euler", frame=SHOTS["S4"][0])
    pivot.rotation_euler.z = math.radians(-180)
    pivot.keyframe_insert("rotation_euler", frame=SHOTS["S4"][1])

    # S5: 문 옆 구석에서 드러머 얼굴과 그 뒤로 이어지는 복도를 본다
    cams["S5"] = camera("CAM_S5", (1.62, -0.35, 1.62), (2.7, -1.0, 1.6), lens=35)
    cams["S5"].keyframe_insert("location", frame=SHOTS["S5"][0])
    cams["S5"].keyframe_insert("rotation_euler", frame=SHOTS["S5"][0])
    handheld(cams["S5"])

    # S6: 위쪽에 프렛 잡은 손, 아래쪽에 J-15 노브 → 둘 사이 랙 포커스
    # S6: 프렛 잡은 손에서 시작해 아래 J-15 노브로 틸트 다운 + 랙 포커스
    cams["S6"] = camera("CAM_S6", (2.75, 1.10, 1.0), (2.82, 1.70, 1.06), lens=50)
    t6 = cams["S6"].constraints[0].target
    t6.keyframe_insert("location", frame=SHOTS["S6"][0] + 24)
    t6.location = (2.84, 1.66, 0.40)
    t6.keyframe_insert("location", frame=SHOTS["S6"][1] - 18)

    cams["S7"] = camera("CAM_S7", (2.25, -0.5, 1.6), None, lens=35)
    cams["S7"].rotation_euler = (math.radians(90), 0, 0)  # +Y(방 안)을 정면으로
    key_loc(cams["S7"], SHOTS["S7"][0], (2.25, -0.5, 1.6))
    key_loc(cams["S7"], SHOTS["S7"][1], (2.25, -3.5, 1.6))

    # 마커로 카메라 전환
    for k, (s, e) in SHOTS.items():
        mk = sc.timeline_markers.new(k, frame=s)
        mk.camera = cams[k]
    sc.camera = cams["S1"]
    return cams


if __name__ == "__main__":
    build()


# ---------------------------------------------------------------- 렌더
STILLS = {"S1": [12, 60], "S2": [80, 120], "S3": [150, 235], "S4": [245, 300, 355],
          "S5": [400, 470], "S6": [490, 565], "S7": [580, 645]}


def render_stills(out_dir):
    sc = bpy.context.scene
    ims = sc.render.image_settings
    if hasattr(ims, "media_type"):
        ims.media_type = "IMAGE"
    ims.file_format = "PNG"
    for k, frames in STILLS.items():
        for f in frames:
            sc.frame_set(f)
            sc.render.filepath = f"{out_dir}/{k}_f{f:03d}.png"
            bpy.ops.render.render(write_still=True)


def render_animatic(out_path):
    sc = bpy.context.scene
    ims = sc.render.image_settings
    if hasattr(ims, "media_type"):  # Blender 5.x: 영상은 media_type을 먼저 VIDEO로
        ims.media_type = "VIDEO"
    ims.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    sc.render.filepath = out_path
    bpy.ops.render.render(animation=True)
