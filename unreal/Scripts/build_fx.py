"""
Mahasona - fire and sound (UE 5.9).
  * imports SourceAssets/ (fire flipbook + wav clips)
  * M_FireFlipbook  : animated, additive fire (64 frame flipbook)
  * M_FlameFlicker  : light function so fire lights breathe and flicker
  * BP_FlameTorch   : two fire sprites + flickering warm light + crackle sound
  * BP_OilLamp      : small version for inside the house (clay pahana)
  * Level: yard torches use BP_FlameTorch, house lamp uses BP_OilLamp,
           night ambience (crickets, wind, owl) plays everywhere.
Run:  py "D:/Unreal Projects/Mahasona/Scripts/build_fx.py"
Safe to run again.
"""
import os, sys, traceback, importlib
import unreal
sys.path.append(os.path.dirname(__file__))
import bpkit
importlib.reload(bpkit)
from bpkit import BT, log, compile_bp

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
SDL = unreal.SubobjectDataBlueprintFunctionLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = os.path.join(ROOT, "SourceAssets")
FX = "/Game/Mahasona/FX"
AUD = "/Game/Mahasona/Audio"
BPD = "/Game/Mahasona/Blueprints"
MATD = "/Game/Mahasona/Materials"
LEVEL = "/Game/Mahasona/Maps/L_NightYard"
REPORT = os.path.join(os.path.dirname(__file__), "build_fx_report.txt")
lines = []


def note(m):
    lines.append(m)
    unreal.log("build_fx: " + m)


# ---------------------------------------------------------------- import
def import_file(fname, dest, name):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", os.path.join(SRC, fname))
    t.set_editor_property("destination_path", dest)
    t.set_editor_property("destination_name", name)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", True)
    tools.import_asset_tasks([t])
    a = eal.load_asset(f"{dest}/{name}")
    if a is None:
        raise RuntimeError("import failed: " + fname)
    return a


def import_all():
    tex = import_file("T_FireFlipbook.png", FX, "T_FireFlipbook")
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_EFFECTS)
    tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    eal.save_loaded_asset(tex)
    snd = {}
    for f, loop in (("amb_night", True), ("fire_loop", True), ("axe_swing", False),
                    ("axe_hit", False), ("heartbeat", True)):
        w = import_file(f + ".wav", AUD, "S_" + f)
        w.set_editor_property("looping", loop)
        eal.save_loaded_asset(w)
        snd[f] = w
    att_path = f"{AUD}/ATT_Fire"
    if eal.does_asset_exist(att_path):
        att = eal.load_asset(att_path)
    else:
        att = tools.create_asset("ATT_Fire", AUD, unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    s = att.get_editor_property("attenuation")
    s.set_editor_property("attenuate", True)
    s.set_editor_property("spatialize", True)
    s.set_editor_property("attenuation_shape_extents", unreal.Vector(150, 0, 0))
    s.set_editor_property("falloff_distance", 1600.0)
    att.set_editor_property("attenuation", s)
    eal.save_loaded_asset(att)
    note("imported texture, 5 sounds, ATT_Fire")
    return tex, snd, att


# ---------------------------------------------------------------- materials
def fresh_material(name, path_dir):
    path = f"{path_dir}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return tools.create_asset(name, path_dir, unreal.Material, unreal.MaterialFactoryNew())


def scalar(mat, name, val, x, y):
    p = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, x, y)
    p.set_editor_property("parameter_name", name)
    p.set_editor_property("default_value", val)
    return p


def custom(mat, code, names, out_type, x, y):
    c = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, x, y)
    c.set_editor_property("code", code)
    c.set_editor_property("output_type", out_type)
    ins = []
    for n in names:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", n)
        ins.append(ci)
    c.set_editor_property("inputs", ins)
    return c


FLIP_CODE = """
float frames = 64.0;
float f = floor(frac(T * Speed / frames + Phase) * frames);
float col = fmod(f, 8.0);
float row = floor(f / 8.0);
return float2((UV.x + col) / 8.0, (UV.y + row) / 8.0);
"""

FLICKER_CODE = """
float t = T + Phase * 7.0;
float v = 0.80 + 0.10 * sin(t * 11.3) + 0.07 * sin(t * 23.1 + 1.7) + 0.05 * sin(t * 5.3 + 0.4) + 0.03 * sin(t * 41.0);
return v;
"""


def make_fire_material(tex):
    mat = fresh_material("M_FireFlipbook", FX)
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1100, -100)
    tm = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -1100, 50)
    sp = scalar(mat, "Speed", 24.0, -1100, 180)
    ph = scalar(mat, "Phase", 0.0, -1100, 300)
    cu = custom(mat, FLIP_CODE, ["UV", "T", "Speed", "Phase"],
                unreal.CustomMaterialOutputType.CMOT_FLOAT2, -800, 0)
    mel.connect_material_expressions(uv, "", cu, "UV")
    mel.connect_material_expressions(tm, "", cu, "T")
    mel.connect_material_expressions(sp, "", cu, "Speed")
    mel.connect_material_expressions(ph, "", cu, "Phase")
    ts = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSampleParameter2D, -500, 0)
    ts.set_editor_property("parameter_name", "FireTex")
    ts.set_editor_property("texture", tex)
    mel.connect_material_expressions(cu, "", ts, "UVs")
    br = scalar(mat, "Brightness", 7.0, -500, 250)
    mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -250, 0)
    mel.connect_material_expressions(ts, "RGB", mul, "A")
    mel.connect_material_expressions(br, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def make_flicker_material():
    mat = fresh_material("M_FlameFlicker", FX)
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    tm = mel.create_material_expression(mat, unreal.MaterialExpressionTime, -700, 0)
    ph = scalar(mat, "Phase", 0.0, -700, 150)
    cu = custom(mat, FLICKER_CODE, ["T", "Phase"], unreal.CustomMaterialOutputType.CMOT_FLOAT1, -400, 0)
    mel.connect_material_expressions(tm, "", cu, "T")
    mel.connect_material_expressions(ph, "", cu, "Phase")
    mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_loaded_asset(mat)
    return mat


def mi(parent, name, scalars):
    path = f"{FX}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = tools.create_asset(name, FX, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property("parent", parent)
    for k, v in scalars.items():
        mel.set_material_instance_scalar_parameter_value(m, k, v)
    mel.update_material_instance(m)
    eal.save_loaded_asset(m)
    return m


def mi_color(name, rgb):
    path = f"{MATD}/{name}"
    if eal.does_asset_exist(path):
        m = eal.load_asset(path)
    else:
        m = tools.create_asset(name, MATD, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        m.set_editor_property("parent", eal.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    mel.set_material_instance_vector_parameter_value(m, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    mel.update_material_instance(m)
    eal.save_loaded_asset(m)
    return m


# ---------------------------------------------------------------- blueprint helpers
def handles(bp):
    return list(sds.k2_gather_subobject_data_for_blueprint(bp))


def comp_obj(bp, h):
    d = SDL.get_data(h)
    try:
        return SDL.get_object_for_blueprint(d, bp)
    except Exception:
        return SDL.get_object(d)


def add_comp(bp, parent_h, cls, name):
    params = unreal.AddNewSubobjectParams(parent_handle=parent_h, new_class=cls, blueprint_context=bp)
    h, fail = sds.add_new_subobject(params)
    sds.rename_subobject(h, unreal.Text(name))
    return h, comp_obj(bp, h)


def set_rel(c, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    c.set_editor_property("relative_location", unreal.Vector(*loc))
    c.set_editor_property("relative_rotation", unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    c.set_editor_property("relative_scale3d", unreal.Vector(*scale))


def sprite(comp, material, w, h):
    el = unreal.MaterialSpriteElement()
    el.set_editor_property("material", material)
    # this sprite type takes the sizes the other way round
    el.set_editor_property("base_size_x", h)
    el.set_editor_property("base_size_y", w)
    el.set_editor_property("size_is_in_screen_space", False)
    comp.set_editor_property("elements", [el])
    comp.set_editor_property("cast_shadow", False)


def build_flame_bp(name, size, light_int, light_radius, vol, fire_mis, flick_mi, fire_snd, att):
    path = f"{BPD}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    bp = BT.create(BPD, name, unreal.Actor)
    hs = handles(bp)
    root = hs[1] if len(hs) > 1 else hs[0]
    w, h = size
    # main flame: the sprite's centre sits half its height above the wick
    _, f1 = add_comp(bp, root, unreal.MaterialBillboardComponent, "FlameMain")
    sprite(f1, fire_mis[0], w, h)
    set_rel(f1, (0, 0, h * 0.42))
    # second, thinner tongue a little off centre, out of step with the first
    _, f2 = add_comp(bp, root, unreal.MaterialBillboardComponent, "FlameTongue")
    sprite(f2, fire_mis[1], w * 0.7, h * 0.85)
    set_rel(f2, (0, w * 0.08, h * 0.40))
    _, lt = add_comp(bp, root, unreal.PointLightComponent, "FireLight")
    set_rel(lt, (0, 0, h * 0.45))
    lt.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    lt.set_editor_property("intensity", light_int)
    lt.set_editor_property("light_color", unreal.Color(r=255, g=128, b=40, a=255))
    lt.set_editor_property("attenuation_radius", light_radius)
    lt.set_editor_property("source_radius", w * 0.25)
    lt.set_editor_property("cast_shadows", True)
    lt.set_editor_property("light_function_material", flick_mi)
    _, au = add_comp(bp, root, unreal.AudioComponent, "FireSound")
    set_rel(au, (0, 0, h * 0.3))
    au.set_editor_property("sound", fire_snd)
    au.set_editor_property("attenuation_settings", att)
    au.set_editor_property("volume_multiplier", vol)
    au.set_editor_property("auto_activate", True)
    compile_bp(bp)
    eal.save_loaded_asset(bp)
    return bp


# ---------------------------------------------------------------- level
def find(label):
    for a in actor_sub.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None


def kill(label):
    a = find(label)
    if a:
        actor_sub.destroy_actor(a)


def floor_z(x, y, z_from, default):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    try:
        hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, z_from), unreal.Vector(x, y, z_from - 1000),
                                                     unreal.TraceTypeQuery.ECC_VISIBILITY, True, [],
                                                     unreal.DrawDebugTrace.NONE, True)
        tup = hit.to_tuple()
        if tup[0]:
            return tup[4].z
    except Exception as e:
        note(f"trace failed: {e}")
    return default


def setup_level(torch_bp, lamp_bp, amb, head_mat, clay_mat, wood_mat):
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world.get_path_name().startswith(LEVEL):
        level_sub.load_level(LEVEL)
    cyl = eal.load_asset("/Engine/BasicShapes/Cylinder")
    # yard torches: drop the glowing ball and plain light, add a cloth head and real fire
    n = 0
    for i in range(10):
        pole = find(f"Torch_{i}_Pole")
        if pole is None:
            continue
        loc = pole.get_actor_location()
        for suffix in ("_Flame", "_Light", "_Head", "_Fire"):
            kill(f"Torch_{i}{suffix}")
        top = loc.z + 90.0
        head = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(loc.x, loc.y, top - 4))
        smc = head.get_component_by_class(unreal.StaticMeshComponent)
        smc.set_editor_property("static_mesh", cyl)
        head.set_actor_scale3d(unreal.Vector(0.12, 0.12, 0.16))
        smc.set_material(0, head_mat)
        head.set_actor_label(f"Torch_{i}_Head")
        head.set_folder_path("Yard/Torches")
        fire = actor_sub.spawn_actor_from_class(torch_bp.generated_class(), unreal.Vector(loc.x, loc.y, top + 2))
        fire.set_actor_label(f"Torch_{i}_Fire")
        fire.set_folder_path("Yard/Torches")
        n += 1
    note(f"yard torches replaced: {n}")

    # house: replace the plain point light with a clay oil lamp on a small wooden stand
    if LAMP_SPOT is not None:
        p, fz = LAMP_SPOT
        for l in ("House_InsideLamp", "House_OilLamp", "House_LampStand", "House_LampBowl"):
            kill(l)
        note(f"house floor at z={fz:.0f}")
        stand = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(p.x, p.y, fz + 45))
        sm = stand.get_component_by_class(unreal.StaticMeshComponent)
        sm.set_editor_property("static_mesh", cyl)
        stand.set_actor_scale3d(unreal.Vector(0.06, 0.06, 0.9))
        sm.set_material(0, wood_mat)
        stand.set_actor_label("House_LampStand")
        stand.set_folder_path("Village/House")
        bowl = actor_sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(p.x, p.y, fz + 92))
        bm = bowl.get_component_by_class(unreal.StaticMeshComponent)
        bm.set_editor_property("static_mesh", cyl)
        bowl.set_actor_scale3d(unreal.Vector(0.16, 0.16, 0.05))
        bm.set_material(0, clay_mat)
        bowl.set_actor_label("House_LampBowl")
        bowl.set_folder_path("Village/House")
        oil = actor_sub.spawn_actor_from_class(lamp_bp.generated_class(), unreal.Vector(p.x, p.y, fz + 95))
        oil.set_actor_label("House_OilLamp")
        oil.set_folder_path("Village/House")
        note("house lamp replaced with oil lamp")
    else:
        note("House_InsideLamp not found (already replaced?)")

    # night ambience, everywhere (no attenuation = plays 2D)
    kill("NightAmbience")
    a = actor_sub.spawn_actor_from_class(unreal.AmbientSound, unreal.Vector(0, 0, 200))
    a.set_actor_label("NightAmbience")
    a.set_folder_path("Audio")
    ac = a.get_component_by_class(unreal.AudioComponent)
    ac.set_editor_property("sound", amb)
    ac.set_editor_property("volume_multiplier", 0.55)
    ac.set_editor_property("auto_activate", True)
    note("night ambience placed")
    level_sub.save_current_level()


# ---------------------------------------------------------------- run
LAMP_SPOT = None


def prepare():
    """remember where the house lamp is, and remove placed fires so their Blueprints can be rebuilt"""
    global LAMP_SPOT
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if not world.get_path_name().startswith(LEVEL):
        level_sub.load_level(LEVEL)
    lamp = find("House_InsideLamp")
    stand = find("House_LampStand")
    if lamp is not None:
        p = lamp.get_actor_location()
        LAMP_SPOT = (p, floor_z(p.x, p.y, p.z, p.z - 120))
    elif stand is not None:
        p = stand.get_actor_location()
        LAMP_SPOT = (p, p.z - 45)
    for a in actor_sub.get_all_level_actors():
        lab = a.get_actor_label()
        if lab.endswith("_Fire") or lab == "House_OilLamp":
            actor_sub.destroy_actor(a)


try:
    prepare()
    tex, snd, att = import_all()
    fire_mat = make_fire_material(tex)
    flick = make_flicker_material()
    fire_a = mi(fire_mat, "MI_Fire_A", {"Speed": 24.0, "Phase": 0.0, "Brightness": 4.0})
    fire_b = mi(fire_mat, "MI_Fire_B", {"Speed": 30.0, "Phase": 0.37, "Brightness": 3.0})
    fire_hand = mi(fire_mat, "MI_Fire_Hand", {"Speed": 26.0, "Phase": 0.61, "Brightness": 1.6})
    flick_a = mi(flick, "MI_Flicker_A", {"Phase": 0.0})
    flick_b = mi(flick, "MI_Flicker_B", {"Phase": 0.53})
    note("materials ready")
    torch_bp = build_flame_bp("BP_FlameTorch", (34.0, 72.0), 70.0, 1500.0, 0.9,
                              (fire_a, fire_b), flick_a, snd["fire_loop"], att)
    lamp_bp = build_flame_bp("BP_OilLamp", (7.0, 15.0), 14.0, 650.0, 0.25,
                             (fire_a, fire_b), flick_b, snd["fire_loop"], att)
    note("BP_FlameTorch and BP_OilLamp built")
    head_mat = mi_color("MI_TorchCloth", (0.03, 0.018, 0.01))
    clay_mat = mi_color("MI_ClayLamp", (0.28, 0.11, 0.05))
    wood_mat = eal.load_asset(f"{MATD}/MI_AxeHandle") or mi_color("MI_LampWood", (0.09, 0.05, 0.025))
    setup_level(torch_bp, lamp_bp, snd["amb_night"], head_mat, clay_mat, wood_mat)
except Exception:
    note("FAILED:\n" + traceback.format_exc())

lines.append("\n--- bpkit log ---\n" + "\n".join(bpkit.LOG))
open(REPORT, "w", encoding="utf-8").write("\n".join(lines))
