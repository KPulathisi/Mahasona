"""
Mahasona - gameplay builder (UE 5.9, Blueprints made from Python).

  1. BP_Mahasona   : tall dark demon (mannequin), red glow, waits in the graveyard,
                     chases the player when near, claws for damage, flinches when hit,
                     falls as a ragdoll when killed.
  2. Player        : axe (right hand) + flickering torch (left hand) on BP_FirstPersonCharacter,
                     left click = axe swing (sphere trace, 34 damage),
                     Health 100, level restarts if Mahasona kills you.
  3. Level         : nav mesh over the yard, Mahasona placed at the graveyard.

Run:  py "D:/Unreal Projects/Mahasona/Scripts/build_gameplay.py"
Safe to run again: it rebuilds BP_Mahasona and replaces the added player parts.
"""
import os
import sys
import traceback
import json
import importlib
import unreal

sys.path.append(os.path.dirname(__file__))
import bpkit
importlib.reload(bpkit)
from bpkit import BT, G, N, link, chain, compile_bp, log

eal = unreal.EditorAssetLibrary
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
SDL = unreal.SubobjectDataBlueprintFunctionLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

BP_DIR = "/Game/Mahasona/Blueprints"
MAT_DIR = "/Game/Mahasona/Materials"
LEVEL = "/Game/Mahasona/Maps/L_NightYard"
PLAYER_BP = "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter"
LOOK_SCALE = {"Mane": (0.72, 0.72, 0.72), "Sarong": (1.15, 1.15, 0.56), "Bracelet": (1.7, 1.7, 2.0)}   # fine-tune part sizes
REPORT = os.path.join(os.path.dirname(__file__), "build_gameplay_report.txt")


# ------------------------------------------------------------------ small helpers
def mi_color(name, rgb):
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        mi = eal.load_asset(path)
    else:
        mi = tools.create_asset(name, MAT_DIR, unreal.MaterialInstanceConstant,
                                unreal.MaterialInstanceConstantFactoryNew())
        mi.set_editor_property("parent", eal.load_asset("/Engine/BasicShapes/BasicShapeMaterial"))
    mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    mel.update_material_instance(mi)
    eal.save_asset(path)
    return mi


def flame_material():
    """Soft orange glow (the old M_Flame was so strong it went white)."""
    path = f"{MAT_DIR}/M_FlameSoft"
    if eal.does_asset_exist(path):
        return eal.load_asset(path)
    mat = tools.create_asset("M_FlameSoft", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    c = mel.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -400, 0)
    c.set_editor_property("constant", unreal.LinearColor(4.0, 1.3, 0.25, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(mat)
    eal.save_asset(path)
    return mat


def make_attack_action():
    """IA_Attack (Enhanced Input) mapped to Left Mouse Button in IMC_Default."""
    path = "/Game/Input/Actions/IA_Attack"
    if eal.does_asset_exist(path):
        ia = eal.load_asset(path)
    else:
        fac = None
        for n in ("InputAction_Factory", "InputActionFactory"):
            if hasattr(unreal, n):
                fac = getattr(unreal, n)()
                break
        ia = tools.create_asset("IA_Attack", "/Game/Input/Actions", unreal.InputAction, fac)
        eal.save_asset(path)
    imc = eal.load_asset("/Game/Input/IMC_Default")
    have = False
    for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings"):
        if m.get_editor_property("action") == ia:
            have = True
    if not have:
        k = unreal.Key()
        k.set_editor_property("key_name", "LeftMouseButton")
        imc.map_key(ia, k)
        eal.save_asset("/Game/Input/IMC_Default")
    log(f"IA_Attack ready, mapped={not have}")
    return ia


def handles(bp):
    return list(sds.k2_gather_subobject_data_for_blueprint(bp))


def find_handle(bp, var_name):
    for h in handles(bp):
        d = SDL.get_data(h)
        if str(SDL.get_variable_name(d)) == var_name:
            return h
    return None


def root_handle(bp):
    hs = handles(bp)
    return hs[1] if len(hs) > 1 else hs[0]     # [0] is the actor itself


def comp_obj(bp, h):
    d = SDL.get_data(h)
    try:
        return SDL.get_object_for_blueprint(d, bp)
    except Exception:
        return SDL.get_object(d)


def add_comp(bp, parent_h, cls, name):
    old = find_handle(bp, name)
    if old is not None:
        try:
            sds.delete_subobjects(handles(bp)[0], [old], bp)
        except Exception as e:
            log(f"could not remove old {name}: {e}")
    params = unreal.AddNewSubobjectParams(parent_handle=parent_h, new_class=cls, blueprint_context=bp)
    h, fail = sds.add_new_subobject(params)
    sds.rename_subobject(h, unreal.Text(name))
    return h, comp_obj(bp, h)


def set_rel(c, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    c.set_editor_property("relative_location", unreal.Vector(*loc))
    c.set_editor_property("relative_rotation", unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    c.set_editor_property("relative_scale3d", unreal.Vector(*scale))


def add_var(bp, name, type_name, default):
    try:
        opts = unreal.BlueprintAddVariableOptions()
        opts.set_editor_property("default_value", str(default))
        BT.add_variable(bp, name, type_name, opts)
    except Exception as e:
        log(f"var {name}: {e}")


def rotator(g, pitch=0.0, yaw=0.0, roll=0.0, x=None, y=None):
    r = g.node("KismetMathLibrary.MakeRotator", x, y)
    r.set("Pitch", pitch).set("Yaw", yaw).set("Roll", roll)
    return r


def comp_get(g, name, x=None, y=None):
    return g.get_var(name, x, y)


def sound_at(g, path, x, y, loc_node=None, vol=1.0):
    """PlaySoundAtLocation at this actor (or at loc_node's location)"""
    s = g.node("GameplayStatics.PlaySoundAtLocation", x, y)
    s.set("Sound", path)
    s.set("VolumeMultiplier", vol)
    if loc_node is None:
        loc_node = g.node("Actor.K2_GetActorLocation", x - 150, y + 200)
    link(loc_node, "ReturnValue", s, "Location")
    return s


def anim(path):
    return eal.load_asset(path).get_path_name()


# ================================================================== 1. BP_Mahasona
def build_mahasona():
    path = f"{BP_DIR}/BP_Mahasona"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    bp = BT.create(BP_DIR, "BP_Mahasona", unreal.Character)

    # red glow light near the head
    glow_h, glow = add_comp(bp, root_handle(bp), unreal.PointLightComponent, "EvilGlow")
    set_rel(glow, (25, 0, 95))
    glow.set_editor_property("intensity", 40.0)
    glow.set_editor_property("light_color", unreal.Color(r=255, g=30, b=10, a=255))
    glow.set_editor_property("attenuation_radius", 700.0)
    glow.set_editor_property("cast_shadows", False)

    # look from the reference art: sarong, mane, kaduwa, bracelet (see build_props.py)
    look = json.load(open(os.path.join(os.path.dirname(__file__), "mahasona_attach.json")))
    for pname, part in look["parts"].items():
        _, pc = add_comp(bp, root_handle(bp), unreal.StaticMeshComponent, "Part_" + pname)
        pc.set_editor_property("static_mesh", eal.load_asset(part["mesh"]))
        pc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        k = LOOK_SCALE.get(pname, (1.0, 1.0, 1.0))
        set_rel(pc, part["loc"], part["rot"], [v * f for v, f in zip(part["scale"], k)])

    add_var(bp, "Health", "Float", 100.0)
    add_var(bp, "Dead", "Boolean", "false")
    add_var(bp, "LastAttack", "Float", -10.0)
    add_var(bp, "Roared", "Boolean", "false")
    compile_bp(bp)

    g = G(bp)

    # ---- Chase loop (custom event that re-calls itself after a delay)
    g.y = 0
    chase = g.event("Custom|Chase", 0, 0)
    compile_bp(bp)
    call_ref = None
    for m in BT.find_node_references(g.g, "Chase", None):
        r = str(m.reference)
        if "Chase" in r and not r.startswith("entry"):
            call_ref = r
            break
    log(f"Chase call ref = {call_ref}")

    dead_get = g.get_var("Dead", 200, 200)
    br_dead = g.palette("Branch", x=400, y=0)
    link(dead_get, "Dead", br_dead, "Condition")
    chain(chase, br_dead)

    pawn = g.node("GameplayStatics.GetPlayerPawn", 400, 300)
    dist = g.node("Actor.GetDistanceTo", 700, 300)
    link(pawn, "ReturnValue", dist, "OtherActor")
    near_cmp = g.node("KismetMathLibrary.Less_DoubleDouble", 950, 300)
    link(dist, "ReturnValue", near_cmp, "A")
    near_cmp.set("B", 2600.0)
    br_near = g.palette("Branch", x=1200, y=0)
    link(near_cmp, "ReturnValue", br_near, "Condition")
    BT.connect_pins(br_dead.o("else"), br_near.i("execute"))

    # far: wait and look again
    d_far = g.node("KismetSystemLibrary.Delay", 1500, 400)
    d_far.set("Duration", 0.5)
    BT.connect_pins(br_near.o("else"), d_far.i("execute"))
    c1 = g.node(call_ref, 1800, 400)
    chain(d_far, c1)

    # near: move toward the player
    ctrl = g.node("Pawn.GetController", 1300, 250)
    move = g.node("AIBlueprintHelperLibrary.SimpleMoveToActor", 1500, 0)
    link(ctrl, "ReturnValue", move, "Controller")
    link(pawn, "ReturnValue", move, "Goal")
    # already close: stand still and fight instead of pushing into the player
    close_cmp = g.node("KismetMathLibrary.Less_DoubleDouble", 1300, 500)
    link(dist, "ReturnValue", close_cmp, "A")
    close_cmp.set("B", 330.0)
    br_close = g.palette("Branch", x=1350, y=-200)
    link(close_cmp, "ReturnValue", br_close, "Condition")
    roared = g.get_var("Roared", 1250, -500)
    br_roar = g.palette("Branch", x=1300, y=-400)
    link(roared, "Roared", br_roar, "Condition")
    BT.connect_pins(br_near.o("then"), br_roar.i("execute"))
    set_roar = g.set_var("Roared", 1450, -600)
    set_roar.set("Roared", "true")
    BT.connect_pins(br_roar.o("else"), set_roar.i("execute"))
    roar = sound_at(g, "/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Sounds/SoundCues/Khaimera_Effort_Ability_Ultimate.Khaimera_Effort_Ability_Ultimate", 1650, -600, vol=1.6)
    chain(set_roar, roar)
    BT.connect_pins(roar.o("then"), br_close.i("execute"))
    BT.connect_pins(br_roar.o("then"), br_close.i("execute"))
    BT.connect_pins(br_close.o("else"), move.i("execute"))
    stop = g.node("Controller.StopMovement", 1550, -250)
    link(ctrl, "ReturnValue", stop, "self")
    BT.connect_pins(br_close.o("then"), stop.i("execute"))

    hit_cmp = g.node("KismetMathLibrary.Less_DoubleDouble", 1700, 250)
    link(dist, "ReturnValue", hit_cmp, "A")
    hit_cmp.set("B", 350.0)
    # cooldown: only claw if 1.3 s passed since the last claw
    now = g.node("KismetSystemLibrary.GetGameTimeInSeconds", 1500, 500)
    last = g.get_var("LastAttack", 1500, 650)
    since = g.node("KismetMathLibrary.Subtract_DoubleDouble", 1700, 550)
    link(now, "ReturnValue", since, "A")
    link(last, "LastAttack", since, "B")
    ready = g.node("KismetMathLibrary.Greater_DoubleDouble", 1850, 550)
    link(since, "ReturnValue", ready, "A")
    ready.set("B", 1.3)
    both = g.node("KismetMathLibrary.BooleanAND", 1950, 350)
    link(hit_cmp, "ReturnValue", both, "A")
    link(ready, "ReturnValue", both, "B")
    br_hit = g.palette("Branch", x=2050, y=0)
    link(both, "ReturnValue", br_hit, "Condition")
    chain(move, br_hit)
    chain(stop, br_hit)

    # in reach: claw attack
    dmg = g.node("GameplayStatics.ApplyDamage", 2150, -150)
    link(pawn, "ReturnValue", dmg, "DamagedActor")
    dmg.set("BaseDamage", 15.0)
    stamp = g.set_var("LastAttack", 2150, -300)
    now2 = g.node("KismetSystemLibrary.GetGameTimeInSeconds", 2000, -450)
    link(now2, "ReturnValue", stamp, "LastAttack")
    BT.connect_pins(br_hit.o("then"), stamp.i("execute"))
    chain(stamp, dmg)
    mesh_get = comp_get(g, "Mesh", 2150, -350)
    ai = g.node("SkeletalMeshComponent.GetAnimInstance", 2350, -350)
    link(mesh_get, "Mesh", ai, "self")
    play = g.node("AnimInstance.PlaySlotAnimationAsDynamicMontage", 2500, -150)
    link(ai, "ReturnValue", play, "self")
    play.set("Asset", anim("/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Animations/Melee_A"))
    play.set("SlotNodeName", "DefaultSlot")
    chain(dmg, play)
    d_atk = g.node("KismetSystemLibrary.Delay", 2850, -150)
    d_atk.set("Duration", 1.3)
    atk_snd = sound_at(g, "/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Sounds/SoundCues/Khaimera_Effort_Attack.Khaimera_Effort_Attack", 2700, -350, vol=1.4)
    chain(play, atk_snd, d_atk)
    c2 = g.node(call_ref, 3100, -150)
    chain(d_atk, c2)

    # not in reach: keep chasing
    d_run = g.node("KismetSystemLibrary.Delay", 2150, 150)
    d_run.set("Duration", 0.25)
    BT.connect_pins(br_hit.o("else"), d_run.i("execute"))
    c3 = g.node(call_ref, 2450, 150)
    chain(d_run, c3)

    # BeginPlay -> Chase
    bplay = g.event("ReceiveBeginPlay", -400, -300)
    c0 = g.node(call_ref, -100, -300)
    steps = [bplay]
    for i, (pname, part) in enumerate(look["parts"].items()):
        pget = comp_get(g, "Part_" + pname, -1400 - i * 300, -900)
        mget = comp_get(g, "Mesh", -1400 - i * 300, -750)
        att = g.node("SceneComponent.K2_AttachToComponent", -1200 - i * 300, -600)
        link(pget, "Part_" + pname, att, "self")
        link(mget, "Mesh", att, "Parent")
        att.set("SocketName", part["socket"])
        att.set("LocationRule", "KeepRelative").set("RotationRule", "KeepRelative").set("ScaleRule", "KeepRelative")
        steps.append(att)
    steps.append(c0)
    chain(*steps)

    # ---- Taking damage
    y0 = 900
    hurt = g.event("ReceiveAnyDamage", 0, y0)
    dead2 = g.get_var("Dead", 150, y0 + 200)
    br_d2 = g.palette("Branch", x=300, y=y0)
    link(dead2, "Dead", br_d2, "Condition")
    chain(hurt, br_d2)

    hp = g.get_var("Health", 450, y0 + 250)
    sub = g.node("KismetMathLibrary.Subtract_DoubleDouble", 650, y0 + 200)
    link(hp, "Health", sub, "A")
    link(hurt, "Damage", sub, "B")
    set_hp = g.set_var("Health", 850, y0)
    link(sub, "ReturnValue", set_hp, "Health")
    BT.connect_pins(br_d2.o("else"), set_hp.i("execute"))

    le = g.node("KismetMathLibrary.LessEqual_DoubleDouble", 1050, y0 + 200)
    link(set_hp, "Output_Get", le, "A")
    le.set("B", 0.0)
    br_kill = g.palette("Branch", x=1250, y=y0)
    link(le, "ReturnValue", br_kill, "Condition")
    chain(set_hp, br_kill)

    # killed
    set_dead = g.set_var("Dead", 1500, y0 - 150)
    set_dead.set("Dead", "true")
    BT.connect_pins(br_kill.o("then"), set_dead.i("execute"))
    mesh2 = comp_get(g, "Mesh", 1500, y0 - 400)
    prof = g.node("PrimitiveComponent.SetCollisionProfileName", 1750, y0 - 150)
    link(mesh2, "Mesh", prof, "self")
    prof.set("InCollisionProfileName", "Ragdoll")
    chain(set_dead, prof)
    sim = g.node("PrimitiveComponent.SetSimulatePhysics", 2050, y0 - 150)
    link(mesh2, "Mesh", sim, "self")
    sim.set("bSimulate", "true")
    chain(prof, sim)
    cap = comp_get(g, "CapsuleComponent", 2050, y0 - 400)
    nocol = g.node("PrimitiveComponent.SetCollisionEnabled", 2350, y0 - 150)
    link(cap, "CapsuleComponent", nocol, "self")
    nocol.set("NewType", "NoCollision")
    chain(sim, nocol)
    msg = g.node("KismetSystemLibrary.PrintString", 2650, y0 - 150)
    msg.set("InString", "You defeated Mahasona!")
    msg.set("TextColor", "(R=1.0,G=0.8,B=0.2,A=1.0)")
    msg.set("Duration", 6.0)
    die_snd = sound_at(g, "/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Sounds/SoundCues/Khaimera_Effort_Death.Khaimera_Effort_Death", 2500, y0 - 400, vol=1.6)
    chain(nocol, die_snd, msg)
    life = g.node("Actor.SetLifeSpan", 2950, y0 - 150)
    life.set("InLifespan", 10.0)
    chain(msg, life)

    # hurt but alive: flinch
    mesh3 = comp_get(g, "Mesh", 1500, y0 + 350)
    ai3 = g.node("SkeletalMeshComponent.GetAnimInstance", 1700, y0 + 350)
    link(mesh3, "Mesh", ai3, "self")
    flinch = g.node("AnimInstance.PlaySlotAnimationAsDynamicMontage", 1950, y0 + 150)
    link(ai3, "ReturnValue", flinch, "self")
    flinch.set("Asset", anim("/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Animations/HitReact_Front"))
    flinch.set("SlotNodeName", "DefaultSlot")
    BT.connect_pins(br_kill.o("else"), flinch.i("execute"))
    pain = sound_at(g, "/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Sounds/SoundCues/Khaimera_Effort_Pain.Khaimera_Effort_Pain", 2300, y0 + 150, vol=1.4)
    chain(flinch, pain)

    try:
        BT.arrange_graph_layered(g.g, None, None)
    except Exception:
        pass
    msgs = compile_bp(bp)

    # ---- class defaults: mesh, anim, look, speed
    cdo = unreal.get_default_object(bp.generated_class())
    mesh = cdo.get_editor_property("mesh")
    # Khaimera beast (free Paragon asset) as Mahasona
    skm = eal.load_asset("/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Meshes/Khaimera")
    mesh.set_editor_property("skeletal_mesh_asset", skm)
    mesh.set_editor_property("anim_class", eal.load_asset("/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Khaimera_AnimBlueprint").generated_class())
    # scale so he stands about 3.1 m tall (taller than the player)
    b = skm.get_bounds()
    h = max(b.box_extent.z * 2.0, 1.0)
    sc = 310.0 / h
    log(f"Khaimera raw height {h:.0f} cm -> scale {sc:.2f}")
    set_rel(mesh, (0, 0, -130), (0, -90, 0), (sc, sc, sc))
    mats = look["materials"]
    mesh.set_editor_property("override_materials", [eal.load_asset(mats[str(i)]) for i in range(len(mats))])
    capsule = cdo.get_editor_property("capsule_component")
    capsule.set_editor_property("capsule_half_height", 130.0)
    capsule.set_editor_property("capsule_radius", 85.0)
    move_c = cdo.get_editor_property("character_movement")
    move_c.set_editor_property("max_walk_speed", 430.0)
    move_c.set_editor_property("orient_rotation_to_movement", True)
    cdo.set_editor_property("use_controller_rotation_yaw", False)
    cdo.set_editor_property("auto_possess_ai", unreal.AutoPossessAI.PLACED_IN_WORLD_OR_SPAWNED)
    eal.save_loaded_asset(bp)
    return bp, msgs


# ================================================================== 2. Player: axe, torch, health
def build_player():
    bp = eal.load_asset(PLAYER_BP)
    cam_h = find_handle(bp, "FirstPersonCamera")
    if cam_h is None:
        raise RuntimeError("FirstPersonCamera not found on player BP")

    wood = mi_color("MI_AxeHandle", (0.09, 0.05, 0.025))
    iron = mi_color("MI_AxeIron", (0.18, 0.18, 0.19))
    flame_mat = flame_material()
    cyl = eal.load_asset("/Engine/BasicShapes/Cylinder")
    cube = eal.load_asset("/Engine/BasicShapes/Cube")
    sph = eal.load_asset("/Engine/BasicShapes/Sphere")

    # axe: a pivot (swings) with handle + blade
    for old in ("AxeHandle", "AxeBlade", "AxeModel", "TorchStick", "TorchModel", "TorchFlame", "TorchFlame2",
                "TorchLight", "TorchSound", "AxePivot", "TorchPivot"):
        h = find_handle(bp, old)
        if h is not None:
            try:
                sds.delete_subobjects(handles(bp)[0], [h], bp)
            except Exception:
                pass
    piv_h, piv = add_comp(bp, cam_h, unreal.SceneComponent, "AxePivot")
    set_rel(piv, (70, 34, -40), (-25, -8, 0))
    ax_h, axe = add_comp(bp, piv_h, unreal.StaticMeshComponent, "AxeModel")
    axe.set_editor_property("static_mesh", eal.load_asset("/Game/Mahasona/Props/SM_PlayerAxe"))
    # grip in the hand, head up, turned a little so you see the flat of the blade
    set_rel(axe, (0, 0, -10), (0, -28, 0), (0.8, 0.8, 0.8))
    axe.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    axe.set_editor_property("cast_shadow", False)

    # torch: stick + flame + real light (left hand)
    tp_h, tpiv = add_comp(bp, cam_h, unreal.SceneComponent, "TorchPivot")
    set_rel(tpiv, (74, -34, -33), (-10, 6, 0))
    tm_h, tmodel = add_comp(bp, tp_h, unreal.StaticMeshComponent, "TorchModel")
    tmodel.set_editor_property("static_mesh", eal.load_asset("/Game/Mahasona/Props/SM_PlayerTorch"))
    set_rel(tmodel, (0, 0, -36), (0, 0, 0), (0.8, 0.8, 0.8))      # cloth head top ends at z = 7.6
    tmodel.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    tmodel.set_editor_property("cast_shadow", False)
    for fname, mi_name, hgt, wid, off in (("TorchFlame", "MI_Fire_Hand", 19.0, 26.0, (0, 0, 12.5)),
                                          ("TorchFlame2", "MI_Fire_B", 15.0, 18.0, (0.5, 1.5, 11.0))):
        _, fl = add_comp(bp, tp_h, unreal.MaterialBillboardComponent, fname)
        el = unreal.MaterialSpriteElement()
        el.set_editor_property("material", eal.load_asset("/Game/Mahasona/FX/" + mi_name))
        el.set_editor_property("base_size_x", hgt)     # this sprite type takes height first
        el.set_editor_property("base_size_y", wid)
        el.set_editor_property("size_is_in_screen_space", False)
        fl.set_editor_property("elements", [el])
        fl.set_editor_property("cast_shadow", False)
        set_rel(fl, off)
    ts_h, tsnd = add_comp(bp, tp_h, unreal.AudioComponent, "TorchSound")
    tsnd.set_editor_property("sound", eal.load_asset("/Game/Mahasona/Audio/S_fire_loop"))
    tsnd.set_editor_property("volume_multiplier", 0.16)
    tsnd.set_editor_property("auto_activate", True)
    l_h, light = add_comp(bp, tp_h, unreal.PointLightComponent, "TorchLight")
    set_rel(light, (5, 0, 16))
    light.set_editor_property("intensity", 25.0)
    light.set_editor_property("light_color", unreal.Color(r=255, g=130, b=45, a=255))
    light.set_editor_property("attenuation_radius", 1300.0)
    light.set_editor_property("source_radius", 4.0)
    light.set_editor_property("cast_shadows", True)

    add_var(bp, "Health", "Float", 100.0)
    add_var(bp, "CanSwing", "Boolean", "true")
    compile_bp(bp)

    g = G(bp)
    X, Y = 0, 3000      # put new nodes below the template's own graph
    # clear anything an earlier run left in our area (y >= 2600)
    old = BT.find_nodes(g.g, "", None, False)
    for info in BT.get_node_infos(old):
        if info.position.y >= 2600:
            BT.delete_node(info.node)

    # ---- left click: swing the axe
    make_attack_action()
    click = None
    for ref in ("entry EnhancedInput|IA_Attack", "entry EnhancedInput|/Game/Input/Actions/IA_Attack.IA_Attack", "entry EnhancedInput|/Game/Input/Actions/IA_Attack"):
        try:
            click = g.event(ref, X, Y)
            log(f"attack event via '{ref}' pins={[str(p.name) for p in click.outs]}")
            break
        except Exception as e:
            log(f"attack event '{ref}' failed: {e}")
    if click is None:
        ms = list(BT.find_node_references(g.g, "IA_Attack", None))
        log("IA_Attack refs: " + ", ".join(str(m.reference) for m in ms))
        click = g.node(str(ms[0].reference), X, Y)
    can = g.get_var("CanSwing", X + 150, Y + 200)
    br = g.palette("Branch", x=X + 350, y=Y)
    link(can, "CanSwing", br, "Condition")
    BT.connect_pins(click.o("Started"), br.i("execute"))
    no_swing = g.set_var("CanSwing", X + 600, Y)
    no_swing.set("CanSwing", "false")
    BT.connect_pins(br.o("then"), no_swing.i("execute"))

    piv_get = comp_get(g, "AxePivot", X + 700, Y - 250)
    rot_hit = rotator(g, pitch=-100.0, yaw=-8.0, x=X + 700, y=Y - 400)
    swing = g.node("SceneComponent.K2_SetRelativeRotation", X + 900, Y)
    link(piv_get, "AxePivot", swing, "self")
    link(rot_hit, "ReturnValue", swing, "NewRotation")
    chain(no_swing, swing)

    cam = comp_get(g, "FirstPersonCamera", X + 900, Y + 300)
    cam_loc = g.node("SceneComponent.K2_GetComponentLocation", X + 1100, Y + 300)
    link(cam, "FirstPersonCamera", cam_loc, "self")
    fwd = g.node("SceneComponent.GetForwardVector", X + 1100, Y + 450)
    link(cam, "FirstPersonCamera", fwd, "self")
    # hit test: is Mahasona close and in front of the camera?
    target = g.node("GameplayStatics.GetActorOfClass", X + 1100, Y + 650)
    target.set("ActorClass", "/Game/Mahasona/Blueprints/BP_Mahasona.BP_Mahasona_C")
    tloc = g.node("Actor.K2_GetActorLocation", X + 1300, Y + 650)
    link(target, "ReturnValue", tloc, "self")
    dirv = g.node("KismetMathLibrary.GetDirectionUnitVector", X + 1500, Y + 550)
    link(cam_loc, "ReturnValue", dirv, "From")
    link(tloc, "ReturnValue", dirv, "To")
    dot = g.node("KismetMathLibrary.Dot_VectorVector", X + 1700, Y + 500)
    link(fwd, "ReturnValue", dot, "A")
    link(dirv, "ReturnValue", dot, "B")
    facing = g.node("KismetMathLibrary.Greater_DoubleDouble", X + 1900, Y + 500)
    link(dot, "ReturnValue", facing, "A")
    facing.set("B", 0.45)
    dist = g.node("Actor.GetDistanceTo", X + 1500, Y + 800)
    link(target, "ReturnValue", dist, "OtherActor")
    close = g.node("KismetMathLibrary.Less_DoubleDouble", X + 1700, Y + 800)
    link(dist, "ReturnValue", close, "A")
    close.set("B", 420.0)
    both = g.node("KismetMathLibrary.BooleanAND", X + 2000, Y + 650)
    link(facing, "ReturnValue", both, "A")
    link(close, "ReturnValue", both, "B")
    br_hit = g.palette("Branch", x=X + 2050, y=Y)
    link(both, "ReturnValue", br_hit, "Condition")
    whoosh = g.node("GameplayStatics.PlaySound2D", X + 1000, Y - 200)
    whoosh.set("Sound", "/Game/Mahasona/Audio/S_axe_swing.S_axe_swing")
    whoosh.set("VolumeMultiplier", 0.8)
    chain(swing, whoosh, target, br_hit)
    dmg = g.node("GameplayStatics.ApplyDamage", X + 2350, Y)
    link(target, "ReturnValue", dmg, "DamagedActor")
    dmg.set("BaseDamage", 34.0)
    BT.connect_pins(br_hit.o("then"), dmg.i("execute"))

    d1 = g.node("KismetSystemLibrary.Delay", X + 2650, Y + 100)
    d1.set("Duration", 0.18)
    chop = sound_at(g, "/Game/Mahasona/Audio/S_axe_hit.S_axe_hit", X + 2500, Y - 200, loc_node=tloc, vol=1.0)
    chain(dmg, chop)
    BT.connect_pins(chop.o("then"), d1.i("execute"))
    BT.connect_pins(br_hit.o("else"), d1.i("execute"))
    piv2 = comp_get(g, "AxePivot", X + 2800, Y - 250)
    rot_rest = rotator(g, pitch=-25.0, yaw=-8.0, x=X + 2800, y=Y - 400)
    back = g.node("SceneComponent.K2_SetRelativeRotation", X + 2950, Y + 100)
    link(piv2, "AxePivot", back, "self")
    link(rot_rest, "ReturnValue", back, "NewRotation")
    chain(d1, back)
    d2 = g.node("KismetSystemLibrary.Delay", X + 3250, Y + 100)
    d2.set("Duration", 0.25)
    chain(back, d2)
    ok = g.set_var("CanSwing", X + 3550, Y + 100)
    ok.set("CanSwing", "true")
    chain(d2, ok)

    # ---- taking damage from Mahasona
    Y2 = Y + 1000
    hurt = g.event("ReceiveAnyDamage", X, Y2)
    hp0 = g.get_var("Health", X - 100, Y2 + 450)
    alive = g.node("KismetMathLibrary.Greater_DoubleDouble", X + 50, Y2 + 450)
    link(hp0, "Health", alive, "A")
    alive.set("B", 0.0)
    br_alive = g.palette("Branch", x=X + 150, y=Y2 - 150)
    link(alive, "ReturnValue", br_alive, "Condition")
    BT.connect_pins(hurt.o("then"), br_alive.i("execute"))
    hp = g.get_var("Health", X + 150, Y2 + 250)
    sub = g.node("KismetMathLibrary.Subtract_DoubleDouble", X + 350, Y2 + 200)
    link(hp, "Health", sub, "A")
    link(hurt, "Damage", sub, "B")
    set_hp = g.set_var("Health", X + 550, Y2)
    link(sub, "ReturnValue", set_hp, "Health")
    BT.connect_pins(br_alive.o("then"), set_hp.i("execute"))
    conv = g.node("KismetStringLibrary.Conv_DoubleToString", X + 750, Y2 + 250)
    link(set_hp, "Output_Get", conv, "InDouble")
    cat = g.node("KismetStringLibrary.Concat_StrStr", X + 950, Y2 + 250)
    cat.set("A", "Mahasona clawed you! Health: ")
    link(conv, "ReturnValue", cat, "B")
    pr = g.node("KismetSystemLibrary.PrintString", X + 1150, Y2)
    link(cat, "ReturnValue", pr, "InString")
    pr.set("TextColor", "(R=1.0,G=0.1,B=0.05,A=1.0)")
    chain(set_hp, pr)
    le = g.node("KismetMathLibrary.LessEqual_DoubleDouble", X + 1350, Y2 + 250)
    link(set_hp, "Output_Get", le, "A")
    le.set("B", 0.0)
    br_die = g.palette("Branch", x=X + 1550, y=Y2)
    link(le, "ReturnValue", br_die, "Condition")
    chain(pr, br_die)
    pr2 = g.node("KismetSystemLibrary.PrintString", X + 1800, Y2)
    pr2.set("InString", "Mahasona took you... the night starts again.")
    pr2.set("TextColor", "(R=1.0,G=0.1,B=0.05,A=1.0)")
    pr2.set("Duration", 3.0)
    BT.connect_pins(br_die.o("then"), pr2.i("execute"))
    d3 = g.node("KismetSystemLibrary.Delay", X + 2100, Y2)
    d3.set("Duration", 2.5)
    chain(pr2, d3)
    lvl = g.node("GameplayStatics.OpenLevel", X + 2400, Y2)
    lvl.set("LevelName", "L_NightYard")
    chain(d3, lvl)

    # ---- torch flicker every frame
    Y3 = Y2 + 800
    tick = g.event("ReceiveTick", X, Y3)
    tl = comp_get(g, "TorchLight", X + 150, Y3 + 200)
    rnd = g.node("KismetMathLibrary.RandomFloatInRange", X + 150, Y3 + 350)
    rnd.set("Min", 18.0).set("Max", 32.0)
    si = g.node("LightComponent.SetIntensity", X + 450, Y3)
    link(tl, "TorchLight", si, "self")
    link(rnd, "ReturnValue", si, "NewIntensity")
    chain(tick, si)

    msgs = compile_bp(bp)
    return bp, msgs


# ================================================================== 3. Level
def setup_level(mahasona_bp):
    world = unreal.EditorLevelLibrary.get_editor_world()
    if not world.get_path_name().startswith(LEVEL):
        level_sub.load_level(LEVEL)
    for a in actor_sub.get_all_level_actors():
        if a.get_actor_label() in ("NavBounds", "Mahasona"):
            actor_sub.destroy_actor(a)
    nav = actor_sub.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(800, 0, 100))
    nav.set_actor_label("NavBounds")
    nav.set_actor_scale3d(unreal.Vector(45, 45, 6))       # brush is 200 cm -> 9000 x 9000 x 1200
    nav.set_folder_path("Gameplay")
    m = actor_sub.spawn_actor_from_class(mahasona_bp.generated_class(), unreal.Vector(3700, 1500, 140),
                                         unreal.Rotator(roll=0, pitch=0, yaw=200))
    m.set_actor_label("Mahasona")
    m.set_folder_path("Gameplay")
    unreal.SystemLibrary.execute_console_command(world, "RebuildNavigation")
    level_sub.save_current_level()


# ================================================================== run
lines = []
try:
    mb, m_msgs = build_mahasona()
    lines.append("BP_Mahasona built. compile: " + (" | ".join(m_msgs) or "clean"))
except Exception:
    lines.append("BP_Mahasona FAILED:\n" + traceback.format_exc())
    mb = None
try:
    pb, p_msgs = build_player()
    lines.append("Player built. compile: " + (" | ".join(p_msgs) or "clean"))
except Exception:
    lines.append("Player FAILED:\n" + traceback.format_exc())
try:
    if mb:
        setup_level(mb)
        lines.append("Level set up.")
except Exception:
    lines.append("Level FAILED:\n" + traceback.format_exc())

lines.append("\n--- bpkit log ---\n" + "\n".join(bpkit.LOG))
open(REPORT, "w", encoding="utf-8").write("\n\n".join(lines))
unreal.log("Mahasona gameplay: report written to " + REPORT)
