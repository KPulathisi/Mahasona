"""
Mahasona - dress L_NightYard with the imported Fab / Megascans assets.

Run after build_night_yard.py, tune_night_look.py and import_fab_assets.py.
Safe to run again: it removes what it placed before ("Dressed" folder) first.
"""
import math
import random
import unreal

random.seed(11)

actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()

FAB = "/Game/Mahasona/Fab"
LEVEL = "/Game/Mahasona/Maps/L_NightYard"
world = unreal.EditorLevelLibrary.get_editor_world()
if not world.get_path_name().startswith(LEVEL):
    level_sub.load_level(LEVEL)
MI_DIR = "/Game/Mahasona/Materials"


def log(m):
    unreal.log("Mahasona dress: " + m)


def v(x, y, z):
    return unreal.Vector(x, y, z)


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


# ------------------------------------------------------------------ find assets
def meshes_in(folder, skip_lod=True):
    out = []
    for p in eal.list_assets(folder, recursive=True, include_folder=False):
        d = eal.find_asset_data(p)
        if d.asset_class_path.asset_name != "StaticMesh":
            continue
        name = str(d.asset_name)
        if skip_lod and "_LOD" in name and "LOD0" not in name:
            continue
        out.append(eal.load_asset(p))
    return out


def one(folder):
    m = meshes_in(folder)
    return m[0] if m else None


def size_of(mesh):
    b = mesh.get_bounding_box()
    return b.max - b.min, b.min


def use_complex_collision(mesh):
    try:
        bs = mesh.get_editor_property("body_setup")
        if bs:
            bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            eal.save_loaded_asset(mesh)
    except Exception as e:
        log(f"collision not set on {mesh.get_name()}: {e}")


M = {
    "palmA": meshes_in(f"{FAB}/Models/AlexandraPalm"),
    "palmT": meshes_in(f"{FAB}/Models/TropicalPalm"),
    "pot": one(f"{FAB}/Models/ClayPot"),
    "dead": one(f"{FAB}/Models/DeadTree"),
    "log": one(f"{FAB}/Models/FallenLog"),
    "granite": one(f"{FAB}/Models/GraniteRock"),
    "mossy": one(f"{FAB}/Models/MossyRock"),
    "fence": meshes_in(f"{FAB}/Models/WoodenFence"),
    "stump": one(f"{FAB}/Models/TreeStump"),
    "tomb": one(f"{FAB}/Models/OldTomb"),
}
for k, val in M.items():
    log(f"{k}: {('%d meshes' % len(val)) if isinstance(val, list) else (val.get_name() if val else 'MISSING')}")

for k in ("pot", "log", "granite", "mossy", "stump", "tomb"):
    if M[k]:
        use_complex_collision(M[k])
for fm in M["fence"]:
    use_complex_collision(fm)


# ------------------------------------------------------------------ materials
def surface_mi(name, parent_path, tiling):
    path = f"{MI_DIR}/{name}"
    if eal.does_asset_exist(path):
        mi = eal.load_asset(path)
    else:
        mi = tools.create_asset(name, MI_DIR, unreal.MaterialInstanceConstant,
                                unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", eal.load_asset(parent_path))
    mel.set_material_instance_scalar_parameter_value(mi, "Tiling", tiling)
    mel.update_material_instance(mi)
    eal.save_asset(path)
    return mi


MI_GROUND = surface_mi("MI_Ground_DryMud", f"{FAB}/Surfaces/DryMudGround/M_DryMudGround", 45.0)
MI_WALL = surface_mi("MI_Hut_MudWall", f"{FAB}/Surfaces/MudWall/M_MudWall", 3.0)
MI_ROOF = surface_mi("MI_Hut_Thatch", f"{FAB}/Surfaces/Hay/M_Hay", 5.0)
MI_WELL = surface_mi("MI_Well_MudWall", f"{FAB}/Surfaces/MudWall/M_MudWall", 2.0)


# ------------------------------------------------------------------ level helpers
def all_actors():
    return actor_sub.get_all_level_actors()


def by_label_prefix(prefix):
    return [a for a in all_actors() if a.get_actor_label().startswith(prefix)]


def place(mesh, x, y, yaw=0.0, scale=1.0, sink=0.0, label="Prop", folder="Dressed", pitch=0.0, roll=0.0):
    """Spawn a mesh so its bottom sits on the ground (z = 0), minus a little sink."""
    if mesh is None:
        return None
    size, mn = size_of(mesh)
    z = -mn.z * scale - sink
    a = actor_sub.spawn_actor_from_object(mesh, v(x, y, z), rot(yaw, pitch, roll))
    a.set_actor_scale3d(v(scale, scale, scale))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def set_mat(label, mi):
    for a in all_actors():
        if a.get_actor_label() == label:
            a.static_mesh_component.set_material(0, mi)


# remove what an earlier run placed
for a in all_actors():
    if str(a.get_folder_path()).startswith("Dressed"):
        actor_sub.destroy_actor(a)

# ------------------------------------------------------------------ ground, hut, well
set_mat("Ground", MI_GROUND)
set_mat("Hut_Walls", MI_WALL)
set_mat("Hut_Roof", MI_ROOF)
set_mat("Well", MI_WELL)

# ------------------------------------------------------------------ fence: real wooden fence around the yard
fence_parts = sorted(M["fence"], key=lambda m: -size_of(m)[0].x)   # longest piece first = a fence panel
if fence_parts:
    for a in by_label_prefix("FencePost"):
        actor_sub.destroy_actor(a)
    panel = fence_parts[0]
    length = max(size_of(panel)[0].x, 50.0)
    R = 2200.0
    n = int(2 * math.pi * R / length)
    for i in range(n):
        ang = (i + 0.5) / n * 2 * math.pi
        if 0.15 < ang < 0.45:          # keep the gate gap toward the graveyard
            continue
        x, y = R * math.cos(ang), R * math.sin(ang)
        yaw = math.degrees(ang) + 90.0
        place(panel, x, y, yaw + random.uniform(-3, 3), 1.0, sink=random.uniform(0, 8),
              label="Fence", folder="Dressed/Fence", roll=random.uniform(-3, 3))
    log(f"fence: {n} panels, {length:.0f} cm each")

# ------------------------------------------------------------------ trees: dead trees + palms instead of placeholders
spots = []
for a in by_label_prefix("TreeTrunk"):
    l = a.get_actor_location()
    spots.append((l.x, l.y))
for a in by_label_prefix("TreeTrunk") + by_label_prefix("TreeCrown"):
    actor_sub.destroy_actor(a)

palms = M["palmA"] + M["palmT"]
for i, (x, y) in enumerate(spots):
    if M["dead"] and (i % 3 == 0 or not palms):
        place(M["dead"], x, y, random.uniform(0, 360), random.uniform(1.0, 1.6), label="DeadTree", folder="Dressed/Trees")
    elif palms:
        place(random.choice(palms), x, y, random.uniform(0, 360), random.uniform(2.5, 4.0), label="Palm", folder="Dressed/Trees")

# palms and bushes inside the yard, near the hut and along the fence
if palms:
    for (x, y) in [(1500, 1200), (1650, 200), (300, 1300), (-1200, 900), (-1700, -300), (-600, -1500),
                   (900, -1500), (1900, -700), (-200, 1700), (1300, 1700)]:
        place(random.choice(palms), x + random.uniform(-80, 80), y + random.uniform(-80, 80),
              random.uniform(0, 360), random.uniform(1.2, 2.2), label="Bush", folder="Dressed/Plants")

# ------------------------------------------------------------------ graves: old tombs
graves = by_label_prefix("Gravestone")
for a in graves:
    l = a.get_actor_location()
    place(M["tomb"], l.x + 60, l.y, random.uniform(-15, 15), random.uniform(0.9, 1.15), sink=3,
          label="OldTomb", folder="Dressed/Graves")
if M["tomb"]:
    for a in graves + by_label_prefix("GraveMound"):
        actor_sub.destroy_actor(a)

# ------------------------------------------------------------------ rocks, stumps, logs, pots
for i in range(14):
    ang = random.uniform(0, 2 * math.pi)
    d = random.uniform(2350, 3200)
    place(random.choice([m for m in (M["granite"], M["mossy"]) if m]), d * math.cos(ang), d * math.sin(ang),
          random.uniform(0, 360), random.uniform(0.6, 1.4), sink=10, label="Rock", folder="Dressed/Rocks")
for (x, y) in [(-1500, 600), (600, -1800), (1800, 1500), (-900, 1600)]:
    place(M["stump"], x, y, random.uniform(0, 360), random.uniform(0.8, 1.1), sink=5, label="Stump", folder="Dressed/Props")
for (x, y, yaw) in [(-300, -900, 20), (1600, -1100, 110), (2700, 600, 70)]:
    place(M["log"], x, y, yaw, 1.0, sink=4, label="Log", folder="Dressed/Props")
for (x, y) in [(560, 280), (520, 360), (590, 920), (-420, 420)]:
    place(M["pot"], x, y, random.uniform(0, 360), random.uniform(0.9, 1.2), label="ClayPot", folder="Dressed/Props")

# ------------------------------------------------------------------ small fixes
log_mat = None
if M["log"]:
    log_mat = M["log"].get_material(0)
for a in all_actors():
    lab = a.get_actor_label()
    smc = a.get_component_by_class(unreal.StaticMeshComponent)
    if smc is None:
        continue
    if lab.startswith("Torch_") and lab.endswith("_Flame"):
        smc.set_editor_property("cast_shadow", False)      # flame balls were casting big round shadows
    if log_mat and (lab.endswith("_Pole") or lab.startswith("Well_") or lab.startswith("Hut_Post") or lab == "Hut_Door"):
        smc.set_material(0, log_mat)

level_sub.save_current_level()
log("done")
