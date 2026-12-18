"""
Mahasona - village look from the reference pictures.

 - Mud house with veranda (replaces the old round hut): raised mud plinth, mud-plaster walls,
   glowing doorway, low veranda wall, wooden posts, deep thatched gable roof.
 - Stick fence (replaces the plank fence), with a gate gap toward the graveyard.
 - Tall tree silhouettes, misty hills far away, a small dark stream with rocks.

Run after dress_yard.py. Safe to run again (removes what it placed: folder "Village").
"""
import math
import random
import unreal

random.seed(21)
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

LEVEL = "/Game/Mahasona/Maps/L_NightYard"
FAB = "/Game/Mahasona/Fab"
MAT = "/Game/Mahasona/Materials"
CUBE = eal.load_asset("/Engine/BasicShapes/Cube")
CYL = eal.load_asset("/Engine/BasicShapes/Cylinder")
SPH = eal.load_asset("/Engine/BasicShapes/Sphere")
PLANE = eal.load_asset("/Engine/BasicShapes/Plane")

world = unreal.EditorLevelLibrary.get_editor_world()
if not world.get_path_name().startswith(LEVEL):
    level_sub.load_level(LEVEL)


def log(m):
    unreal.log("Mahasona village: " + m)


def v(x, y, z):
    return unreal.Vector(x, y, z)


def mi_color(name, rgb, rough=None):
    path = f"{MAT}/{name}"
    if eal.does_asset_exist(path):
        mi = eal.load_asset(path)
    else:
        mi = tools.create_asset(name, MAT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", eal.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    if rough is not None:
        mel.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    mel.update_material_instance(mi)
    eal.save_asset(path)
    return mi


def first_mesh(folder):
    for p in eal.list_assets(folder, recursive=True, include_folder=False):
        d = eal.find_asset_data(p)
        if str(d.asset_class_path.asset_name) == "StaticMesh" and "_LOD" not in str(d.asset_name):
            return eal.load_asset(p)
    return None


def meshes(folder):
    out = []
    for p in eal.list_assets(folder, recursive=True, include_folder=False):
        d = eal.find_asset_data(p)
        if str(d.asset_class_path.asset_name) == "StaticMesh" and "_LOD" not in str(d.asset_name):
            out.append(eal.load_asset(p))
    return out


def box(mesh, loc, scale, mat=None, rot=(0, 0, 0), label="Part", folder="Village", collide=True, shadow=True):
    a = actor_sub.spawn_actor_from_object(mesh, v(*loc), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    a.set_actor_scale3d(v(*scale))
    smc = a.static_mesh_component
    if mat:
        smc.set_material(0, mat)
    if not collide:
        smc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    smc.set_editor_property("cast_shadow", shadow)
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def ground_place(mesh, x, y, yaw, scale, sink=0.0, label="Prop", folder="Village"):
    b = mesh.get_bounding_box()
    a = actor_sub.spawn_actor_from_object(mesh, v(x, y, -b.min.z * scale - sink), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_scale3d(v(scale, scale, scale))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


# ------------------------------------------------------------------ clean up
for a in actor_sub.get_all_level_actors():
    lab = a.get_actor_label()
    fp = str(a.get_folder_path())
    if fp.startswith("Village") or fp.startswith("Dressed/Fence") or fp.startswith("Yard/Hut") \
            or lab.startswith("Hut_"):
        actor_sub.destroy_actor(a)

# ------------------------------------------------------------------ materials
MUD = eal.load_asset(f"{MAT}/MI_Hut_MudWall")
THATCH = eal.load_asset(f"{MAT}/MI_Hut_Thatch")
log_mesh = first_mesh(f"{FAB}/Models/FallenLog")
WOOD = log_mesh.get_material(0) if log_mesh else mi_color("MI_Wood2", (0.08, 0.05, 0.03))
DOORDARK = mi_color("MI_DoorDark", (0.01, 0.007, 0.005))
WATER = mi_color("MI_StreamWater", (0.004, 0.007, 0.01), rough=0.04)
HILL = mi_color("MI_FarHills", (0.006, 0.012, 0.007), rough=1.0)
STICK = mi_color("MI_FenceStick", (0.07, 0.05, 0.03), rough=0.9)

# ------------------------------------------------------------------ mud house with veranda (picture 4)
cx, cy = 900.0, 600.0          # house centre; front faces -X (toward the player start)
F = "Village/House"
box(CUBE, (cx - 90, cy, 15), (8.8, 6.8, 0.3), MUD, label="House_Plinth", folder=F)       # raised mud floor
# walls (z from 30 to 270)
box(CUBE, (cx + 250, cy, 150), (0.25, 5.5, 2.4), MUD, label="House_WallBack", folder=F)
box(CUBE, (cx, cy - 262, 150), (5.25, 0.25, 2.4), MUD, label="House_WallSide", folder=F)
box(CUBE, (cx, cy + 262, 150), (5.25, 0.25, 2.4), MUD, label="House_WallSide", folder=F)
box(CUBE, (cx - 250, cy - 170, 150), (0.25, 1.85, 2.4), MUD, label="House_WallFront", folder=F)
box(CUBE, (cx - 250, cy + 170, 150), (0.25, 1.85, 2.4), MUD, label="House_WallFront", folder=F)
box(CUBE, (cx - 250, cy, 250), (0.25, 1.5, 0.4), MUD, label="House_Lintel", folder=F)
box(CUBE, (cx - 120, cy, 150), (0.05, 5.0, 2.4), DOORDARK, label="House_InnerDark", folder=F, collide=False)
# warm light inside, spilling out of the doorway
lamp = actor_sub.spawn_actor_from_class(unreal.PointLight, v(cx - 170, cy, 140))
lamp.set_actor_label("House_InsideLamp")
lamp.set_folder_path(F)
lc = lamp.get_component_by_class(unreal.PointLightComponent)
lc.set_editor_property("intensity", 45.0)
lc.set_editor_property("light_color", unreal.Color(r=255, g=150, b=60, a=255))
lc.set_editor_property("attenuation_radius", 900.0)
lc.set_editor_property("cast_shadows", True)
# veranda: low front wall with an opening, and wooden posts
box(CUBE, (cx - 420, cy - 190, 65), (0.22, 1.5, 0.7), MUD, label="House_VerandaWall", folder=F)
box(CUBE, (cx - 420, cy + 190, 65), (0.22, 1.5, 0.7), MUD, label="House_VerandaWall", folder=F)
for py in (-262, -112, 112, 262):
    box(CYL, (cx - 420, cy + py, 165), (0.13, 0.13, 2.7), WOOD, label="House_Post", folder=F)
box(CUBE, (cx - 420, cy, 285), (0.15, 5.6, 0.12), WOOD, label="House_Beam", folder=F)
# deep thatched hip roof (like picture 4): two long slopes + two end slopes
run, rise = 340.0, 170.0
ang = math.degrees(math.atan2(rise, run))
slope = math.hypot(run, rise)
x0, x1 = cx - 520, cx + 320            # roof extent along X (overhangs the veranda)
mid = (x0 + x1) / 2
for side in (-1, 1):
    box(CUBE, (mid, cy + side * run / 2, 285 + rise / 2),
        ((x1 - x0) / 100.0, slope / 100.0, 0.2), THATCH, rot=(0, 0, side * ang), label="House_Roof", folder=F)
hrun = 210.0
hang = math.degrees(math.atan2(rise, hrun))
hslope = math.hypot(hrun, rise)
for end, sgn in ((x0, 1), (x1, -1)):
    box(CUBE, (end + sgn * hrun / 2, cy, 285 + rise / 2),
        (hslope / 100.0, (run * 2) / 100.0 * 0.92, 0.2), THATCH, rot=(sgn * hang, 0, 0), label="House_RoofEnd", folder=F)
box(CYL, (mid, cy, 285 + rise + 5), (0.18, 0.18, (x1 - x0 - 2 * hrun) / 100.0), THATCH, rot=(90, 0, 0),
    label="House_Ridge", folder=F, collide=False)
# steps
box(CUBE, (cx - 475, cy, 8), (0.5, 1.4, 0.16), MUD, label="House_Step", folder=F)

# move the clay pots onto the veranda edge
pots = [a for a in actor_sub.get_all_level_actors() if a.get_actor_label() == "ClayPot"]
for a, (x, y) in zip(pots, [(cx - 390, cy - 300), (cx - 395, cy + 300), (cx - 470, cy - 230), (cx + 330, cy - 320)]):
    loc = a.get_actor_location()
    a.set_actor_location(v(x, y, loc.z + (30 if x > cx - 440 else 0)), False, False)

# ------------------------------------------------------------------ stick fence (picture 5)
FF = "Village/Fence"
R = 2200.0
gap = (0.15, 0.45)              # gate toward the graveyard
step = 55.0
n = int(2 * math.pi * R / step)
for i in range(n):
    a_ = i / n * 2 * math.pi
    if gap[0] < a_ < gap[1]:
        continue
    x, y = R * math.cos(a_), R * math.sin(a_)
    h = random.uniform(1.15, 1.6)
    box(CYL, (x, y, h * 50 - 5), (0.045, 0.045, h), STICK,
        rot=(random.uniform(-6, 6), 0, random.uniform(-6, 6)), label="FenceStick", folder=FF, shadow=True)
rail_len = 240.0
m = int(2 * math.pi * R / rail_len)
for i in range(m):
    a_ = (i + 0.5) / m * 2 * math.pi
    if gap[0] - 0.03 < a_ < gap[1] + 0.03:
        continue
    x, y = R * math.cos(a_), R * math.sin(a_)
    yaw = math.degrees(a_) + 90
    for z in (55, 105):
        box(CYL, (x, y, z + random.uniform(-4, 4)), (0.035, 0.035, rail_len / 100.0), STICK,
            rot=(90, yaw, 0), label="FenceRail", folder=FF, collide=False)
# gate posts
for a_ in gap:
    x, y = R * math.cos(a_), R * math.sin(a_)
    box(CYL, (x, y, 90), (0.12, 0.12, 1.8), WOOD, label="GatePost", folder=FF)

# ------------------------------------------------------------------ tall trees + far hills
TF = "Village/Trees"
dead = first_mesh(f"{FAB}/Models/DeadTree")
palms = meshes(f"{FAB}/Models/AlexandraPalm") + meshes(f"{FAB}/Models/TropicalPalm")
for i in range(28):
    a_ = random.uniform(0, 2 * math.pi)
    d = random.uniform(3600, 7500)
    x, y = d * math.cos(a_), d * math.sin(a_)
    if dead and random.random() < 0.6:
        ground_place(dead, x, y, random.uniform(0, 360), random.uniform(2.0, 3.2), label="TallTree", folder=TF)
    elif palms:
        ground_place(random.choice(palms), x, y, random.uniform(0, 360), random.uniform(4.5, 7.0), label="TallPalm", folder=TF)

HF = "Village/Hills"
for i in range(12):
    a_ = i / 12 * 2 * math.pi + random.uniform(-0.15, 0.15)
    d = random.uniform(11000, 16000)
    sx = random.uniform(70, 130)
    box(SPH, (d * math.cos(a_), d * math.sin(a_), -random.uniform(300, 900)),
        (sx, sx * random.uniform(0.7, 1.2), random.uniform(16, 32)), HILL, label="FarHill", folder=HF, collide=False, shadow=False)

# ------------------------------------------------------------------ small stream west of the yard (picture 5)
SF = "Village/Stream"
rock = first_mesh(f"{FAB}/Models/GraniteRock")
mossy = first_mesh(f"{FAB}/Models/MossyRock")
pts = []
for i in range(34):
    y = -7000 + i * 420
    x = -3300 + 520 * math.sin(i * 0.45) + 180 * math.sin(i * 1.3)
    pts.append((x, y))
for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    seg = math.hypot(x2 - x1, y2 - y1) + 40
    yaw = math.degrees(math.atan2(y2 - y1, x2 - x1))
    box(PLANE, (mx, my, 2), (seg / 100.0, random.uniform(2.2, 3.0), 1), WATER, rot=(0, yaw, 0),
        label="Stream", folder=SF, collide=False, shadow=False)
    if random.random() < 0.6 and (rock or mossy):
        side = random.choice((-1, 1))
        nx, ny = -(y2 - y1) / seg, (x2 - x1) / seg
        ground_place(random.choice([m_ for m_ in (rock, mossy) if m_]), mx + side * nx * 160, my + side * ny * 160,
                     random.uniform(0, 360), random.uniform(0.4, 0.9), sink=8, label="BankRock", folder=SF)

# ------------------------------------------------------------------ more mist, moon
for a in actor_sub.get_all_level_actors():
    if a.get_actor_label() == "GroundMist":
        fc = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        fc.set_editor_property("fog_density", 0.03)
        fc.set_editor_property("fog_height_falloff", 0.25)
        for n_, val in (("volumetric_fog_distance", 9000.0), ("volumetric_fog_extinction_scale", 2.5)):
            try:
                fc.set_editor_property(n_, val)
            except Exception:
                pass

unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "RebuildNavigation")
level_sub.save_current_level()
log("done")
