"""
Mahasona - Night Village Yard setup script (Unreal Engine 5.9)

Run inside the Unreal Editor:  Tools > Execute Python Script...
(needs the "Python Editor Script Plugin", which is on by default)

What it does:
  1. Makes a new level /Game/Mahasona/Maps/L_NightYard
  2. Adds moonlight, night sky, volumetric fog and a dark, moody post process
  3. Lays out a simple village yard: ground, a hut, a well, a fence,
     trees, graves at the edge, and burning torches with flickering light
  4. Adds a Player Start so the First Person character spawns in the yard

All shapes are placeholders (engine basic shapes) so the layout works now.
Later we swap them for free Fab / Megascans models.
"""

import math
import random
import unreal

random.seed(7)

LEVEL_PATH = "/Game/Mahasona/Maps/L_NightYard"

actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
asset_lib = unreal.EditorAssetLibrary

CUBE = "/Engine/BasicShapes/Cube.Cube"
CYL = "/Engine/BasicShapes/Cylinder.Cylinder"
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"
CONE = "/Engine/BasicShapes/Cone.Cone"
PLANE = "/Engine/BasicShapes/Plane.Plane"
BASE_MAT = "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"
MAT_DIR = "/Game/Mahasona/Materials"


# ---------------------------------------------------------------- helpers
def v(x, y, z):
    return unreal.Vector(x, y, z)


def r(pitch=0.0, yaw=0.0, roll=0.0):
    return unreal.Rotator(roll=roll, pitch=pitch, yaw=yaw)


def make_color_material(name, rgb, roughness=0.9, emissive=0.0):
    """Colour instance of the engine's BasicShapeMaterial (has a 'Color' parameter).
    Instances reuse the parent's already-compiled shaders, so no shader compile
    is needed (custom materials failed to compile on this PC's GPU)."""
    name = "MI_" + name[2:] if name.startswith("M_") else name
    path = f"{MAT_DIR}/{name}"
    if asset_lib.does_asset_exist(path):
        mi = asset_lib.load_asset(path)
    else:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        mi = tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant,
                                unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", unreal.load_asset(BASE_MAT))
    k = max(1.0, emissive)   # flames: push colour way above 1 so bloom makes them glow
    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(
        mi, "Color", unreal.LinearColor(rgb[0] * k, rgb[1] * k, rgb[2] * k, 1.0))
    unreal.MaterialEditingLibrary.update_material_instance(mi)
    asset_lib.save_asset(path)
    return mi


def mesh(path, loc, rot=None, scale=(1, 1, 1), mat=None, label=None, folder="Yard"):
    sm = unreal.load_asset(path)
    a = actor_sub.spawn_actor_from_object(sm, loc, rot or r())
    a.set_actor_scale3d(v(*scale))
    if mat:
        a.static_mesh_component.set_material(0, mat)
    if label:
        a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


def setp(obj, names, value):
    """Set the first property name that exists (names differ between UE versions)."""
    if isinstance(names, str):
        names = [names]
    for n in names:
        try:
            obj.set_editor_property(n, value)
            return True
        except Exception:
            continue
    unreal.log_warning(f"Mahasona: could not set {names} on {obj.get_name()}")
    return False


def spawn(cls, loc, rot=None, label=None, folder="Lighting"):
    a = actor_sub.spawn_actor_from_class(cls, loc, rot or r())
    if label:
        a.set_actor_label(label)
    a.set_folder_path(folder)
    return a


# ---------------------------------------------------------------- level
if not asset_lib.does_asset_exist(LEVEL_PATH):
    level_sub.new_level(LEVEL_PATH)
else:
    level_sub.load_level(LEVEL_PATH)

# start clean so the script can be run again safely
for a in actor_sub.get_all_level_actors():
    actor_sub.destroy_actor(a)

# ---------------------------------------------------------------- materials
M_SOIL = make_color_material("M_Soil", (0.07, 0.05, 0.035), 0.95)
M_MUDWALL = make_color_material("M_MudWall", (0.22, 0.14, 0.08), 0.9)
M_THATCH = make_color_material("M_Thatch", (0.18, 0.13, 0.06), 1.0)
M_WOOD = make_color_material("M_Wood", (0.10, 0.06, 0.03), 0.8)
M_STONE = make_color_material("M_Stone", (0.12, 0.12, 0.11), 0.85)
M_LEAF = make_color_material("M_Leaf", (0.02, 0.06, 0.02), 0.9)
M_FLAME = make_color_material("M_Flame", (1.0, 0.35, 0.05), 0.5, emissive=40.0)

# ---------------------------------------------------------------- sky + light
moon = spawn(unreal.DirectionalLight, v(0, 0, 2000), r(pitch=-35, yaw=-130), "Moonlight")
mc = moon.get_component_by_class(unreal.DirectionalLightComponent)
setp(mc, "intensity", 0.6)                      # lux, night level
setp(mc, "light_color", unreal.Color(r=170, g=190, b=255, a=255))
setp(mc, ["atmosphere_sun_light", "atmosphere_sun_light_index"], True)
setp(mc, "cast_shadows", True)
setp(mc, ["enable_light_shaft_bloom", "light_shaft_bloom"], True)

spawn(unreal.SkyAtmosphere, v(0, 0, 0), label="SkyAtmosphere")

sky = spawn(unreal.SkyLight, v(0, 0, 300), label="SkyLight")
sc = sky.get_component_by_class(unreal.SkyLightComponent)
setp(sc, "real_time_capture", True)
setp(sc, "intensity", 0.4)

fog = spawn(unreal.ExponentialHeightFog, v(0, 0, 0), label="GroundMist")
fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
setp(fc, "fog_density", 0.035)
setp(fc, "fog_height_falloff", 0.35)
setp(fc, ["fog_inscattering_luminance", "fog_inscattering_color"], unreal.LinearColor(0.02, 0.03, 0.06, 1))
setp(fc, ["enable_volumetric_fog", "volumetric_fog"], True)
setp(fc, "volumetric_fog_scattering_distribution", 0.6)
setp(fc, "volumetric_fog_extinction_scale", 1.5)

ppv = spawn(unreal.PostProcessVolume, v(0, 0, 0), label="NightMood", folder="Lighting")
ppv.set_editor_property("unbound", True)
s = ppv.settings
pp_values = [
    ("override_auto_exposure_method", True),
    ("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL),
    ("override_auto_exposure_bias", True),
    ("auto_exposure_bias", 9.5),
    ("override_bloom_intensity", True),
    ("bloom_intensity", 0.9),
    ("override_vignette_intensity", True),
    ("vignette_intensity", 0.6),
    ("override_film_grain_intensity", True),
    ("film_grain_intensity", 0.25),
    ("override_color_saturation", True),
    ("color_saturation", unreal.Vector4(0.85, 0.85, 0.9, 1.0)),
    ("override_scene_fringe_intensity", True),
    ("scene_fringe_intensity", 0.4),
]
for name, val in pp_values:
    try:
        s.set_editor_property(name, val)
    except Exception:
        unreal.log_warning("Mahasona: post process setting skipped: " + name)
ppv.set_editor_property("settings", s)

# ---------------------------------------------------------------- ground
mesh(PLANE, v(0, 0, 0), scale=(80, 80, 1), mat=M_SOIL, label="Ground")

# ---------------------------------------------------------------- hut
hut_x, hut_y = 900, 600
mesh(CUBE, v(hut_x, hut_y, 140), scale=(6, 4.5, 2.8), mat=M_MUDWALL, label="Hut_Walls", folder="Yard/Hut")
mesh(CONE, v(hut_x, hut_y, 400), scale=(8.5, 7, 2.6), mat=M_THATCH, label="Hut_Roof", folder="Yard/Hut")
mesh(CUBE, v(hut_x - 301, hut_y, 100), scale=(0.1, 1.1, 2.0), mat=M_WOOD, label="Hut_Door", folder="Yard/Hut")
for dy in (-260, 260):
    mesh(CYL, v(hut_x - 420, hut_y + dy, 150), scale=(0.25, 0.25, 3.0), mat=M_WOOD,
         label="Hut_Post", folder="Yard/Hut")

# ---------------------------------------------------------------- well
mesh(CYL, v(-500, 300, 45), scale=(2.2, 2.2, 0.9), mat=M_STONE, label="Well", folder="Yard/Well")
for dx in (-110, 110):
    mesh(CYL, v(-500 + dx, 300, 170), scale=(0.15, 0.15, 2.2), mat=M_WOOD, label="Well_Post", folder="Yard/Well")
mesh(CYL, v(-500, 300, 280), r(roll=90), scale=(0.12, 0.12, 2.4), mat=M_WOOD, label="Well_Beam", folder="Yard/Well")

# ---------------------------------------------------------------- fence around the yard
R = 2200
for i in range(48):
    ang = (i / 48.0) * 2 * math.pi
    if 0.15 < ang < 0.45:          # gap = gate to the graveyard
        continue
    x, y = R * math.cos(ang), R * math.sin(ang)
    tilt = random.uniform(-6, 6)
    mesh(CYL, v(x, y, 90), r(pitch=tilt, roll=random.uniform(-4, 4)),
         scale=(0.18, 0.18, 1.8 + random.uniform(-0.3, 0.3)), mat=M_WOOD, label="FencePost", folder="Yard/Fence")

# ---------------------------------------------------------------- trees (coconut-style trunks + dark crowns)
for i in range(26):
    ang = random.uniform(0, 2 * math.pi)
    dist = random.uniform(2500, 5200)
    x, y = dist * math.cos(ang), dist * math.sin(ang)
    h = random.uniform(6, 11)
    lean = random.uniform(-10, 10)
    mesh(CYL, v(x, y, h * 50), r(pitch=lean), scale=(0.35, 0.35, h), mat=M_WOOD, label="TreeTrunk", folder="Yard/Trees")
    mesh(SPHERE, v(x, y, h * 100 + 60), scale=(5, 5, 2.5), mat=M_LEAF, label="TreeCrown", folder="Yard/Trees")

# ---------------------------------------------------------------- graves past the gate
gx, gy = 3300, 1100
for i in range(9):
    ox = gx + (i % 3) * 320 + random.uniform(-40, 40)
    oy = gy + (i // 3) * 260 + random.uniform(-40, 40)
    mesh(CUBE, v(ox, oy, 55), r(pitch=random.uniform(-8, 8), yaw=random.uniform(-10, 10)),
         scale=(0.25, 0.7, 1.1), mat=M_STONE, label="Gravestone", folder="Yard/Graves")
    mesh(CUBE, v(ox + 110, oy, 8), scale=(1.8, 0.8, 0.16), mat=M_SOIL, label="GraveMound", folder="Yard/Graves")

# ---------------------------------------------------------------- torches with warm light
torch_spots = [(hut_x - 480, hut_y - 330), (hut_x - 480, hut_y + 330), (-500, 520), (2000, 900), (-1400, -1200)]
for i, (x, y) in enumerate(torch_spots):
    mesh(CYL, v(x, y, 90), scale=(0.08, 0.08, 1.8), mat=M_WOOD, label=f"Torch_{i}_Pole", folder="Yard/Torches")
    mesh(SPHERE, v(x, y, 190), scale=(0.22, 0.22, 0.35), mat=M_FLAME, label=f"Torch_{i}_Flame", folder="Yard/Torches")
    pl = spawn(unreal.PointLight, v(x, y, 210), label=f"Torch_{i}_Light", folder="Yard/Torches")
    pc = pl.get_component_by_class(unreal.PointLightComponent)
    setp(pc, "intensity", 60.0)   # candela
    setp(pc, "light_color", unreal.Color(r=255, g=140, b=60, a=255))
    setp(pc, "attenuation_radius", 1400.0)
    setp(pc, "source_radius", 12.0)
    setp(pc, "cast_shadows", True)
    setp(pc, "volumetric_scattering_intensity", 3.0)

# ---------------------------------------------------------------- player start
spawn(unreal.PlayerStart, v(-900, -400, 120), r(yaw=25), label="PlayerStart", folder="Gameplay")

# ---------------------------------------------------------------- save
level_sub.save_current_level()
unreal.log("Mahasona: Night Village Yard built and saved to " + LEVEL_PATH)
