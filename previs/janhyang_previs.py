"""잔향(JANHYANG) J-15 광고 「합주실의 밤」 프리비즈 블록아웃 v2.

Blender 5.x에서 실행한다 (Scripting 탭 또는 mcp-for-blender).
- 합주실 4.5 x 3.5 x 2.6 m, 문은 남쪽 벽 가운데 (문 0.9 x 2.05 m, 창 0.30 x 0.40 m, 바닥에서 1.4 m)
- 복도 1.6 x 10 x 2.4 m, 합주실 문이 복도의 막다른 끝 벽이 된다
- 공연장 (x 20 근처에 따로): 객석 6 x 5 m, 무대 6 x 2.5 m, 무대 높이 0.95 m(허리), 천장 3.3 m
- 인물은 키가 맞는 프록시 (A 기타리스트, B 드러머, C 베이시스트, 객석 관객)
- 샷마다 카메라를 만들고 타임라인 마커로 카메라를 바꿔 30초 애니매틱 한 줄로 이어 붙인다

좌표: 미터, Z 위, Y 북쪽(합주실 안쪽, 공연장은 무대 쪽). 복도는 Y가 음수.
v2 변경: S1 베이시스트 클로즈업 추가, S4 로우앵글 앰프+기타리스트, 드러머 3초,
문창 풀아웃 대신 공연장 2컷(헤드 액션캠, 객석 드러머 부감).
"""
import bpy
import math
from mathutils import Vector, Matrix

FPS = 24
# 샷 구간 (시작, 끝 프레임). 30초 = 720프레임, END(649–720)는 후반에서 붙인다
SHOTS = {
    "S1": (1, 48),     # 2s 베이시스트 클로즈업 "나 먼저 간다"
    "S2": (49, 120),   # 3s 와이드, 복도로 걸어 나감
    "S3": (121, 192),  # 3s 스위치·램프 매크로
    "S4": (193, 288),  # 4s 로우앵글: 앞에 J-15, 뒤에 숨 고르는 기타리스트
    "S5": (289, 384),  # 4s 180도 아크 (히어로)
    "S6": (385, 456),  # 3s 문 앞에 멈춘 드러머 (핸드헬드)
    "S7": (457, 528),  # 3s 손가락 → 노브 틸트 다운 + 랙 포커스
    "S8": (529, 576),  # 2s 공연장, 기타 헤드에 단 액션캠
    "S9": (577, 648),  # 3s 공연장 부감, 객석에서 보는 드러머
}
VENUE_X = 20.0

GREY = (0.55, 0.55, 0.55, 1)
WALL = (0.50, 0.52, 0.53, 1)
CORR_WALL = (0.56, 0.58, 0.60, 1)
FLOOR = (0.22, 0.22, 0.23, 1)
DOOR = (0.45, 0.53, 0.60, 1)
CREAM = (0.90, 0.86, 0.74, 1)
GRILLE = (0.42, 0.28, 0.18, 1)
METAL = (0.78, 0.78, 0.80, 1)
BLACK = (0.06, 0.06, 0.06, 1)
TUBE = (0.95, 0.97, 1.0, 1)
SKIN = (0.85, 0.72, 0.62, 1)
VENUE_DARK = (0.05, 0.05, 0.06, 1)
LAMP_OFF = (0.25, 0.05, 0.05, 1)
LAMP_ON = (1.0, 0.15, 0.1, 1)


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
def build_j15(prefix, loc, rot_deg, lamp_on=False):
    """J-15: 폭 0.50, 깊이 0.24, 높이 0.42. 앞면이 로컬 -Y. 노브 3개, 토글, 램프, 뒤쪽 진공관."""
    root = empty(prefix, loc)
    p = [
        box(f"{prefix}_Cab", -0.25, 0.25, -0.12, 0.12, 0.02, 0.44, CREAM),
        box(f"{prefix}_Grille", -0.22, 0.22, -0.125, -0.12, 0.05, 0.33, GRILLE),
        box(f"{prefix}_Panel", -0.22, 0.22, -0.125, -0.12, 0.345, 0.405, METAL),
        box(f"{prefix}_Handle", -0.08, 0.08, -0.015, 0.015, 0.44, 0.47, BLACK),
    ]
    for k, x in enumerate([-0.12, -0.05, 0.02]):
        p.append(cyl(f"{prefix}_Knob{k}", (x, -0.135, 0.375), 0.018, 0.025, rot=(math.pi / 2, 0, 0), color=BLACK))
    p.append(cyl(f"{prefix}_Switch", (0.11, -0.135, 0.375), 0.006, 0.03, rot=(math.pi / 2, 0, 0), color=METAL))
    lamp = sphere(f"{prefix}_Lamp", (0.17, -0.13, 0.375), 0.012, color=LAMP_ON if lamp_on else LAMP_OFF)
    p.append(lamp)
    for k, x in enumerate([-0.06, 0.0, 0.06]):
        p.append(cyl(f"{prefix}_Tube{k}", (x, 0.08, 0.36), 0.015, 0.06, color=(0.5, 0.45, 0.4, 1)))
    for o in p:
        o.location += root.location
        parent_keep(o, root)
    root.rotation_euler.z = math.radians(rot_deg)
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
    cyl("MusicStand", (0.35, 2.45, 0.6), 0.01, 1.2, color=BLACK)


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


def build_guitar(root, prefix, standing=False):
    """기타를 인물 루트에 붙인다. 루트가 회전 0(로컬 -Y를 봄)일 때 호출할 것.
    바디는 오른쪽 허벅지·골반 앞, 넥은 왼쪽(로컬 +X) 위로. 헤드 끝 좌표를 돌려준다."""
    green = (0.55, 0.78, 0.70, 1)
    o = Vector(root.location)
    if standing:
        y, z = -0.17, 0.18
    else:
        y, z = -0.30, 0.0
    body = box(f"{prefix}_Body", -0.19, 0.15, y - 0.03, y + 0.03, 0.72 + z, 1.06 + z, green, c="People")
    nut = Vector((0.75, y, 1.17 + z))
    head_end = Vector((0.92, y, 1.22 + z))
    neck = beam(f"{prefix}_Neck", Vector((0.13, y, 0.96 + z)), nut, 0.05, 0.03, (0.75, 0.6, 0.4, 1))
    head = beam(f"{prefix}_Head", nut, head_end, 0.08, 0.02, green)
    for part in (body, neck, head):
        part.location += o
        parent_keep(part, root)
    return head, head_end + o


# ---------------------------------------------------------------- 공연장
def build_venue():
    """언더그라운드 소형 공연장. 객석 y 0–5, 무대 y 5–7.5 (높이 0.95), 폭 6 m, 천장 3.3 m.
    조명은 어둡고 기타리스트 자리에만 흰 스포트 (블록아웃에서는 무대 위 밝은 원)."""
    X = VENUE_X
    box("V_Floor", X, X + 6, 0, 7.5, -0.05, 0, (0.09, 0.09, 0.1, 1))
    box("V_Stage", X, X + 6, 5.0, 7.5, 0, 0.95, (0.12, 0.12, 0.13, 1))
    box("V_StageEdge", X, X + 6, 4.98, 5.0, 0, 0.95, (0.2, 0.2, 0.22, 1))
    box("V_Wall_Back", X - 0.15, X + 6.15, 7.5, 7.65, 0, 3.3, VENUE_DARK)
    box("V_Wall_Rear", X - 0.15, X + 6.15, -0.15, 0, 0, 3.3, VENUE_DARK)
    box("V_Wall_W", X - 0.15, X, 0, 7.5, 0, 3.3, VENUE_DARK)
    box("V_Wall_E", X + 6, X + 6.15, 0, 7.5, 0, 3.3, VENUE_DARK)
    box("V_Ceiling", X - 0.15, X + 6.15, -0.15, 7.65, 3.3, 3.4, VENUE_DARK, c="Ceilings")
    # 흰 스포트가 떨어지는 자리
    cyl("V_SpotPool", (X + 3.0, 6.3, 0.955), 0.75, 0.005, color=(0.92, 0.92, 0.9, 1))
    cyl("V_SpotLamp", (X + 3.0, 5.4, 3.2), 0.12, 0.25, rot=(math.radians(35), 0, 0), color=(0.95, 0.95, 0.95, 1))
    # 무대 소품: 마이크 스탠드, 모니터 스피커
    cyl("V_MicStand", (X + 3.0, 5.75, 0.95 + 0.75), 0.012, 1.5, color=BLACK)
    box("V_Monitor", X + 2.6, X + 3.4, 5.05, 5.4, 0.95, 1.25, BLACK)
    # 객석 관객 (드러머 주변에 듬성듬성)
    audience = [(1.9, 3.6), (3.6, 3.9), (4.4, 3.0), (1.2, 2.6), (2.9, 2.2), (4.9, 1.7), (2.2, 1.2)]
    for i, (ax, ay) in enumerate(audience):
        person(f"V_Aud{i}", 1.65 + (i % 3) * 0.08, (X + ax, ay, 0), 90 + (i * 7 % 15) - 7,
               (0.16, 0.16, 0.17, 1), (0.08, 0.08, 0.08, 1))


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
    sc.frame_start, sc.frame_end = 1, SHOTS["S9"][1]
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.render_aa = "FXAA"
    sh = sc.display.shading
    sh.light = "STUDIO"
    sh.color_type = "OBJECT"
    sh.show_shadows = True
    sh.show_cavity = True
    sc.world = sc.world or bpy.data.worlds.new("World")
    sc.world.color = (0.02, 0.02, 0.02)

    # ---------------- 합주실·복도
    build_room()
    hinge = build_door()
    build_corridor()
    j15, lamp = build_j15("J15", (1.75, 1.55, 0), -50)  # v3: 기타리스트 오른쪽 앞 바닥 (정면에서 보면 화면 왼쪽, S5 첫 프레임과 같은 배치)
    j15.scale.x = 0.92  # 0.50 → 0.46 m 폭: D 시트처럼 가로:세로 ≈ 1.1
    build_room_props()

    A = person("A_Guitarist", 1.85, (2.25, 2.0, 0), -90, (0.08, 0.08, 0.09, 1), (0.05, 0.05, 0.05, 1), seated=True)
    build_guitar(A, "Guitar")
    B = person("B_Drummer", 1.83, (2.0, -2.6, 0), 0, (0.18, 0.14, 0.12, 1), (0.92, 0.86, 0.6, 1))
    C = person("C_Bassist", 1.68, (2.25, -0.1, 0), -90, (0.35, 0.35, 0.37, 1), (0.03, 0.03, 0.03, 1))
    bag = box("C_GigBag", -0.13, 0.13, 0.1, 0.2, 0.35, 1.55, BLACK, c="People")
    bag.location += C.location
    parent_keep(bag, C)

    # ---------------- 공연장
    build_venue()
    A2 = person("A_Stage", 1.85, (VENUE_X + 3.0, 6.3, 0.95), -90, (0.62, 0.62, 0.64, 1), (0.05, 0.05, 0.05, 1))
    g2_head, g2_tip = build_guitar(A2, "Guitar2", standing=True)
    j15b, _ = build_j15("J15_Stage", (VENUE_X + 2.05, 6.75, 0.95), 15, lamp_on=True)  # 기타리스트 오른쪽 뒤
    B2 = person("B_Audience", 1.83, (VENUE_X + 2.65, 3.1, 0), 90, (0.18, 0.14, 0.12, 1), (0.92, 0.86, 0.6, 1))

    # ---- 문: S1·S2에서 열림, 이후 닫힘
    hinge.rotation_euler.z = math.radians(90)
    hinge.keyframe_insert("rotation_euler", frame=1)
    hinge.rotation_euler.z = 0
    hinge.keyframe_insert("rotation_euler", frame=SHOTS["S3"][0])
    set_interp(hinge, "CONSTANT")

    # ---- S1·S2: 베이시스트. 문턱에서 방 안을 보고 "나 먼저 간다" → 돌아서 복도로
    # 프록시 회전값: 0=남쪽(-Y), 180=북쪽(+Y, 방 안)
    C.rotation_euler.z = math.radians(180)
    C.keyframe_insert("rotation_euler", frame=1)
    C.keyframe_insert("rotation_euler", frame=SHOTS["S2"][0] + 4)
    C.rotation_euler.z = 0
    C.keyframe_insert("rotation_euler", frame=SHOTS["S2"][0] + 16)
    key_loc(C, SHOTS["S2"][0] + 10, (2.25, -0.1, 0))
    key_loc(C, SHOTS["S2"][1], (2.1, -2.9, 0))
    C.location = (2.1, -30, 0)
    C.keyframe_insert("location", frame=SHOTS["S2"][1] + 1)
    set_interp(C, "LINEAR")

    # ---- S3: 램프 켜짐
    lamp.keyframe_insert("color", frame=1)
    lamp.keyframe_insert("color", frame=SHOTS["S3"][0] + 26)
    lamp.color = LAMP_ON
    lamp.keyframe_insert("color", frame=SHOTS["S3"][0] + 30)

    # ---- S6: 드러머가 걸어오다 문 오른쪽에 멈춤 (3초)
    s, e = SHOTS["S6"]
    B.location = (2.0, -30, 0)
    B.keyframe_insert("location", frame=1)
    B.keyframe_insert("location", frame=s - 1)
    B.location = (2.05, -2.6, 0)
    B.rotation_euler.z = math.radians(150)
    B.keyframe_insert("location", frame=s)
    B.keyframe_insert("rotation_euler", frame=s)
    B.location = (2.7, -1.0, 0)
    B.keyframe_insert("location", frame=s + 34)
    B.rotation_euler.z = math.radians(215)  # 문 창 쪽으로 고개
    B.keyframe_insert("rotation_euler", frame=s + 40)
    set_interp(B, "LINEAR")

    # ---- S8: 무대 위 기타리스트가 몸을 흔들며 빠르게 친다 (헤드 액션캠이 같이 움직임)
    s, e = SHOTS["S8"]
    for f in range(s - 2, e + 3, 6):
        k = (f - s) // 6
        A2.rotation_euler = (math.radians(4 * ((-1) ** k)), math.radians(3 * ((-1) ** (k // 2))), math.radians(8 * ((-1) ** k)))
        A2.keyframe_insert("rotation_euler", frame=f)
        A2.location = (VENUE_X + 3.0 + 0.04 * ((-1) ** (k // 2)), 6.3, 0.95 - 0.03 * (k % 2))
        A2.keyframe_insert("location", frame=f)

    # ---------------- 카메라
    cams = {}
    # S1: 방 안에서 문 쪽, 문턱에 선 베이시스트 얼굴 클로즈업
    cams["S1"] = camera("CAM_S1", (2.12, 0.95, 1.5), (2.25, -0.1, 1.45), lens=50)
    # S2: 복도 끝 쪽에서 문을 정면으로, 와이드 고정
    cams["S2"] = camera("CAM_S2", (2.25, -7.0, 1.5), (2.25, -0.2, 1.2), lens=32)
    # S3: J-15 패널 스위치·램프 매크로
    m = j15.matrix_world
    cams["S3"] = camera("CAM_S3", tuple(m @ Vector((0.32, -0.42, 0.44))), tuple(m @ Vector((0.13, -0.13, 0.375))), lens=90)
    # S4 v3c: 기타리스트 정면에서 오른쪽으로 50° 사선, 바닥 위 18 cm, 28mm, 앰프가 무릎을 가리며 겹침
    # 랙 포커스: 0~2초 앰프 → 2.0~2.6초에 기타리스트로
    G = Vector((2.25, 2.0, 0)); ang = math.radians(50); dist = 2.35
    base = G + Vector((-math.sin(ang) * dist, -math.cos(ang) * dist, 0))
    right = Vector((math.cos(ang), -math.sin(ang), 0))
    s4a = base + right * 0.24 + Vector((0, 0, 0.18))
    s4b = s4a + (G - base).normalized() * 0.09 + Vector((0, 0, 0.01))
    hd = G - s4a; hd.z = 0; Lh = hd.length
    aim = s4a + (Matrix.Rotation(math.radians(-8), 3, "Z") @ hd.normalized()) * Lh + Vector((0, 0, math.tan(math.radians(13)) * Lh))
    cams["S4"] = camera("CAM_S4", tuple(s4a), tuple(aim), lens=28)
    key_loc(cams["S4"], SHOTS["S4"][0], tuple(s4a))
    key_loc(cams["S4"], SHOTS["S4"][1], tuple(s4b))
    dof = cams["S4"].data.dof
    dof.use_dof, dof.aperture_fstop = True, 1.2
    f0, f1 = SHOTS["S4"]
    amp_pt, gtr_pt = Vector((1.75, 1.55, 0.35)), Vector((2.25, 2.0, 1.2))
    for f, t in ((f0, amp_pt), (f0 + 48, amp_pt), (f0 + 62, gtr_pt), (f1, gtr_pt)):
        dof.focus_distance = (t - (s4a + (s4b - s4a) * ((f - f0) / (f1 - f0)))).length
        dof.keyframe_insert("focus_distance", frame=f)
    sc.display.shading.use_dof = True
    # S5: 기타리스트와 J-15 사이 중심, 반지름 1.5 m, 동쪽 → 정면 → 서쪽 180도
    # S5: 기타리스트 오른쪽 앞 45°에서 시작해 정면을 지나 왼쪽 옆까지 135° (카메라가 자기 오른쪽으로 → 방이 화면 오른쪽→왼쪽으로 흐름)
    pivot = empty("S5_Pivot", (2.3, 1.85, 0))
    cams["S5"] = camera("CAM_S5", (2.3 + 1.5, 1.85, 1.12), (2.3, 1.85, 0.9), lens=22)
    parent_keep(cams["S5"], pivot)
    pivot.scale = (1.3, 1.3, 1)  # 반지름 1.95 m
    pivot.rotation_euler.z = math.radians(225)
    pivot.keyframe_insert("rotation_euler", frame=SHOTS["S5"][0])
    pivot.rotation_euler.z = math.radians(360)
    pivot.keyframe_insert("rotation_euler", frame=SHOTS["S5"][1])
    # v3: J-15를 처음부터 이 자리에 두므로 S5용 치팅 키프레임은 없앰
    # S6: 문 옆 구석에서 드러머 얼굴과 그 뒤 복도, 핸드헬드
    cams["S6"] = camera("CAM_S6", (1.62, -0.35, 1.62), (2.7, -1.0, 1.6), lens=35)
    cams["S6"].keyframe_insert("location", frame=SHOTS["S6"][0])
    handheld(cams["S6"])
    # S7: 프렛 잡은 손에서 아래 J-15 노브로 틸트 다운 + 랙 포커스
    cams["S7"] = camera("CAM_S7", (2.75, 1.10, 1.0), (2.82, 1.70, 1.06), lens=50)
    t7 = cams["S7"].constraints[0].target
    t7.keyframe_insert("location", frame=SHOTS["S7"][0] + 12)
    t7.location = (2.84, 1.66, 0.40)
    t7.keyframe_insert("location", frame=SHOTS["S7"][1] - 12)
    # S8: 기타 헤드 끝에 고정한 액션캠(16mm), 넥을 따라 연주자와 뒤의 J-15를 본다
    cams["S8"] = camera("CAM_S8", tuple(g2_tip + Vector((0.02, -0.03, 0.10))), None, lens=16)
    t8 = empty("CAM_S8_Target", tuple(Vector(A2.location) + Vector((0.0, -0.12, 1.42))))
    con = cams["S8"].constraints.new("TRACK_TO"); con.target = t8
    con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
    parent_keep(cams["S8"], g2_head)
    parent_keep(t8, A2)
    # S9: 기타리스트 등 뒤 높은 곳에서 객석의 드러머를 내려다보는 부감
    cams["S9"] = camera("CAM_S9", (VENUE_X + 3.7, 7.25, 3.15), (VENUE_X + 2.65, 3.1, 1.45), lens=32)
    key_loc(cams["S9"], SHOTS["S9"][0], (VENUE_X + 3.7, 7.25, 3.15))
    key_loc(cams["S9"], SHOTS["S9"][1], (VENUE_X + 3.62, 7.05, 3.05))

    for k, (s, e) in SHOTS.items():
        mk = sc.timeline_markers.new(k, frame=s)
        mk.camera = cams[k]
    sc.camera = cams["S1"]
    return cams


# ---------------------------------------------------------------- 렌더
STILLS = {"S1": [24], "S2": [60, 116], "S3": [130, 180], "S4": [196, 250, 284], "S5": [289, 312, 336, 360, 383],
          "S6": [395, 450], "S7": [462, 522], "S8": [534, 568], "S9": [582, 644]}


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


if __name__ == "__main__":
    build()
