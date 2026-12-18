"""
Mahasona props (UE 5.9): import SourceAssets/Props, make materials, work out how each
Mahasona part sits on its bone (written to mahasona_attach.json for build_gameplay.py).
Run:  py "D:/Unreal Projects/Mahasona/Scripts/build_props.py"
"""
import os, json, math, traceback
import unreal

eal = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary
actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

HERE = os.path.dirname(__file__)
SRC = os.path.join(os.path.dirname(HERE), "SourceAssets", "Props")
PD = "/Game/Mahasona/Props"
TD = "/Game/Mahasona/Props/Textures"
MD = "/Game/Mahasona/Props/Materials"
KH = "/Game/ParagonKhaimera/Characters/Heroes/Khaimera"
out = []


def note(m):
    out.append(str(m))
    unreal.log("build_props: " + str(m))


def imp(fname, dest, name):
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
        # interchange may name it after the file
        for p in t.get_editor_property("imported_object_paths") or []:
            note(f"  imported {p}")
        raise RuntimeError("import failed " + fname)
    return a


def fresh(name, d, cls, fac):
    p = f"{d}/{name}"
    if eal.does_asset_exist(p):
        eal.delete_asset(p)
    return tools.create_asset(name, d, cls, fac)


def make_prop_material(masked=False):
    name = "M_PropMasked" if masked else "M_Prop"
    m = fresh(name, MD, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("two_sided", True)
    if masked:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        m.set_editor_property("opacity_mask_clip_value", 0.35)
    tex = mel.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 0)
    tex.set_editor_property("parameter_name", "BaseTex")
    tex.set_editor_property("texture", eal.load_asset(f"{TD}/T_Wood"))
    tint = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 250)
    tint.set_editor_property("parameter_name", "Tint")
    tint.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 0)
    mel.connect_material_expressions(tex, "RGB", mul, "A")
    mel.connect_material_expressions(tint, "", mul, "B")
    mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for i, (pn, dv, prop) in enumerate((("Roughness", 0.8, unreal.MaterialProperty.MP_ROUGHNESS),
                                        ("Metallic", 0.0, unreal.MaterialProperty.MP_METALLIC))):
        s = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -400, 200 + i * 120)
        s.set_editor_property("parameter_name", pn)
        s.set_editor_property("default_value", dv)
        mel.connect_material_property(s, "", prop)
    if masked:
        mel.connect_material_property(tex, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    else:
        # texture alpha = glow mask (torch embers)
        ec = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -700, 500)
        ec.set_editor_property("parameter_name", "GlowColor")
        ec.set_editor_property("default_value", unreal.LinearColor(0, 0, 0, 1))
        em = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -400, 500)
        mel.connect_material_expressions(tex, "A", em, "A")
        mel.connect_material_expressions(ec, "", em, "B")
        mel.connect_material_property(em, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def mi(name, parent, tex, rough, metal, tint=(1, 1, 1), glow=None):
    m = fresh(name, MD, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    m.set_editor_property("parent", parent)
    mel.set_material_instance_texture_parameter_value(m, "BaseTex", eal.load_asset(f"{TD}/{tex}"))
    mel.set_material_instance_scalar_parameter_value(m, "Roughness", rough)
    mel.set_material_instance_scalar_parameter_value(m, "Metallic", metal)
    mel.set_material_instance_vector_parameter_value(m, "Tint", unreal.LinearColor(tint[0], tint[1], tint[2], 1))
    if glow:
        mel.set_material_instance_vector_parameter_value(m, "GlowColor", unreal.LinearColor(glow[0], glow[1], glow[2], 1))
    mel.update_material_instance(m)
    eal.save_loaded_asset(m)
    return m


def invisible():
    m = fresh("M_Invisible", MD, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 0)
    c.set_editor_property("r", 0.0)
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_OPACITY_MASK)
    mel.recompile_material(m)
    eal.save_loaded_asset(m)
    return m


def dark_skin():
    """Khaimera recoloured: charcoal fur and skin like the reference art"""
    res = {}
    plan = {
        "M00_Body": ("MI_Mahasona_Body", {"PeltColor": (0.012, 0.012, 0.012), "LeatherTint": (0.05, 0.03, 0.02),
                                          "BodyPaintTint": (0.015, 0.015, 0.015), "BoneColor": (0.35, 0.33, 0.3),
                                          "EyeColor": (1.0, 0.35, 0.03), "MudTint": (0.06, 0.05, 0.04),
                                          "GrimeColor_Pelt": (0.02, 0.02, 0.02)}, {"PeltDesat": 1.0, "BrightnessAdjust": 0.45}),
        "M01_ArmsLegsCloth": ("MI_Mahasona_Wraps", {"PeltColor": (0.03, 0.03, 0.03), "BeltColor": (0.3, 0.02, 0.01),
                                                    "PaintColor": (0.02, 0.02, 0.02), "LeatherGrime": (0.02, 0.02, 0.02)}, {}),
        "M06_ArmsLegsskin": ("MI_Mahasona_Limbs", {"SkinColor": (0.03, 0.03, 0.032), "BaseColortint": (0.07, 0.068, 0.07),
                                                   "PaintColor": (0.02, 0.02, 0.02), "MudTint": (0.05, 0.045, 0.04)}, {"BrightnessAdjust": 0.6}),
        "M07_Bodyskin": ("MI_Mahasona_Torso", {"SkinColor": (0.03, 0.03, 0.032), "BaseColortint": (0.07, 0.068, 0.07),
                                               "EyeColor": (1.0, 0.35, 0.03)}, {"BrightnessAdjust": 0.6}),
    }
    skm = eal.load_asset(f"{KH}/Meshes/Khaimera")
    mats = skm.get_editor_property("materials")
    inv = invisible()
    for i, sm in enumerate(mats):
        slot = str(sm.get_editor_property("material_slot_name"))
        base = sm.get_editor_property("material_interface")
        if slot in plan:
            name, vecs, scal = plan[slot]
            m = fresh(name, MD, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            m.set_editor_property("parent", base)
            have_v = [str(x) for x in mel.get_vector_parameter_names(base)]
            have_s = [str(x) for x in mel.get_scalar_parameter_names(base)]
            for k, v in vecs.items():
                if k in have_v:
                    mel.set_material_instance_vector_parameter_value(m, k, unreal.LinearColor(v[0], v[1], v[2], 1))
            for k, v in scal.items():
                if k in have_s:
                    mel.set_material_instance_scalar_parameter_value(m, k, v)
            mel.update_material_instance(m)
            eal.save_loaded_asset(m)
            res[i] = m.get_path_name()
        elif slot in ("M02_WeaponLoinCloth", "M03_Feathers"):
            res[i] = inv.get_path_name()      # his axe, loincloth and feathers go; sarong and sword replace them
        else:
            res[i] = base.get_path_name()
    return res


# ------------------------------------------------------------------ attachment maths
def V(x, y, z):
    return unreal.Vector(x, y, z)


def compute_attach():
    """Pose Khaimera exactly like BP_Mahasona's Mesh (capsule frame = world origin)."""
    skm = eal.load_asset(f"{KH}/Meshes/Khaimera")
    b = skm.get_bounds()
    sc = 310.0 / max(b.box_extent.z * 2.0, 1.0)
    a = actor_sub.spawn_actor_from_class(unreal.SkeletalMeshActor, V(0, 0, -130), unreal.Rotator(roll=0, pitch=0, yaw=-90))
    try:
        comp = a.get_component_by_class(unreal.SkeletalMeshComponent)
        comp.set_skinned_asset_and_update(skm)
        a.set_actor_scale3d(V(sc, sc, sc))

        def bw(n):
            return comp.get_socket_transform(n, unreal.RelativeTransformSpace.RTS_WORLD)

        def loc(n):
            return bw(n).translation

        def rel(bone, wloc, wrot, wscale):
            desired = unreal.Transform(wloc, wrot, wscale)
            r = desired.make_relative(bw(bone))
            rr = r.rotation.rotator()
            return {"socket": bone,
                    "loc": [r.translation.x, r.translation.y, r.translation.z],
                    "rot": [rr.pitch, rr.yaw, rr.roll],
                    "scale": [r.scale3d.x, r.scale3d.y, r.scale3d.z]}

        def sub(p, q):
            return V(p.x - q.x, p.y - q.y, p.z - q.z)

        def norm(v):
            L = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z) or 1
            return V(v.x / L, v.y / L, v.z / L)

        def lerp(p, q, t):
            return V(p.x + (q.x - p.x) * t, p.y + (q.y - p.y) * t, p.z + (q.z - p.z) * t)

        P = {n: loc(n) for n in ("pelvis", "thigh_l", "thigh_r", "calf_l", "calf_r", "head", "neck_01",
                                 "hand_r", "index_01_r", "pinky_01_r", "middle_01_r", "lowerarm_r", "spine_01")}
        for n, p in P.items():
            note(f"bone {n}: {p.x:.0f} {p.y:.0f} {p.z:.0f}")
        upright = unreal.Rotator(roll=0, pitch=0, yaw=0)
        res = {}
        # sarong: top at the waist, a little above the hip joints, reaching the knees
        hip_w = math.dist((P["thigh_l"].x, P["thigh_l"].y), (P["thigh_r"].x, P["thigh_r"].y))
        knee_z = (P["calf_l"].z + P["calf_r"].z) / 2
        top_z = P["pelvis"].z + hip_w * 0.35
        s_xy = max(hip_w * 0.95 / 19.5, 0.6)
        s_z = (top_z - knee_z) * 1.08 / 50.0
        mid = lerp(P["thigh_l"], P["thigh_r"], 0.5)
        res["Sarong"] = rel("pelvis", V(mid.x, mid.y, top_z), upright, V(s_xy, s_xy, s_z))
        note(f"sarong hip_w {hip_w:.0f} scale {s_xy:.2f} x {s_z:.2f}")
        # mane: on the head and down the neck
        head_len = math.dist((P["head"].x, P["head"].y, P["head"].z), (P["neck_01"].x, P["neck_01"].y, P["neck_01"].z))
        hc = V(P["head"].x - 4, P["head"].y, P["head"].z + head_len * 0.45)
        s_m = max(head_len / 14.0, 0.8)
        res["Mane"] = rel("head", hc, upright, V(s_m, s_m, s_m))
        note(f"mane head_len {head_len:.0f} scale {s_m:.2f}")
        # kaduwa in the right fist: grip across the knuckles, edge to the front of the fist
        d = norm(sub(P["index_01_r"], P["pinky_01_r"]))
        e = norm(sub(P["middle_01_r"], P["hand_r"]))
        dot = e.x * d.x + e.y * d.y + e.z * d.z
        e = norm(V(e.x - d.x * dot, e.y - d.y * dot, e.z - d.z * dot))
        rot = unreal.MathLibrary.make_rot_from_zx(d, e)
        palm = lerp(P["hand_r"], lerp(P["index_01_r"], P["pinky_01_r"], 0.5), 0.7)
        s_k = 1.35
        res["Kaduwa"] = rel("hand_r", V(palm.x + d.x * 8 * s_k, palm.y + d.y * 8 * s_k, palm.z + d.z * 8 * s_k), rot, V(s_k, s_k, s_k))
        # gold bracelet on the right wrist
        ax = norm(sub(P["hand_r"], P["lowerarm_r"]))
        fore = math.dist((P["hand_r"].x, P["hand_r"].y, P["hand_r"].z), (P["lowerarm_r"].x, P["lowerarm_r"].y, P["lowerarm_r"].z))
        wrist = lerp(P["lowerarm_r"], P["hand_r"], 0.86)
        s_b = max(fore * 0.17 / 5.2, 0.8)
        res["Bracelet"] = rel("lowerarm_r", wrist, unreal.MathLibrary.make_rot_from_z(ax), V(s_b, s_b, s_b))
        note(f"forearm {fore:.0f} bracelet scale {s_b:.2f}")
        return res
    finally:
        actor_sub.destroy_actor(a)


# ------------------------------------------------------------------ run
try:
    for junk in ("Cloth", "Sash"):
        if eal.does_asset_exist(f"{PD}/{junk}"):
            eal.delete_asset(f"{PD}/{junk}")
    for t in ("T_Sarong", "T_Steel", "T_Iron", "T_Wood", "T_WoodDark", "T_Leather", "T_Gold", "T_TorchCloth", "T_Hair"):
        imp(t + ".png", TD, t)
    meshes = {}
    for m in ("SM_Sarong", "SM_Kaduwa", "SM_Bracelet", "SM_Mane", "SM_PlayerAxe", "SM_PlayerTorch"):
        sm = imp(m + ".obj", PD, m)
        meshes[m] = sm
        bb = sm.get_bounding_box()
        slots = [str(x.get_editor_property("material_slot_name")) for x in sm.get_editor_property("static_materials")]
        note(f"{m}: min {bb.min.x:.1f},{bb.min.y:.1f},{bb.min.z:.1f} max {bb.max.x:.1f},{bb.max.y:.1f},{bb.max.z:.1f} slots {slots}")
    base = make_prop_material(False)
    hair = make_prop_material(True)
    mats = {
        "Cloth": mi("MI_Sarong", base, "T_Sarong", 0.9, 0.0),
        "Sash": mi("MI_Sash", base, "T_Gold", 0.4, 1.0),
        "Blade": mi("MI_Blade", base, "T_Steel", 0.28, 1.0),
        "Brass": mi("MI_Brass", base, "T_Gold", 0.35, 1.0, (0.9, 0.75, 0.5)),
        "Grip": mi("MI_Grip", base, "T_WoodDark", 0.7, 0.0),
        "Gold": mi("MI_GoldBand", base, "T_Gold", 0.22, 1.0),
        "Hair": mi("MI_Hair", hair, "T_Hair", 0.65, 0.0),
        "Wood": mi("MI_PropWood", base, "T_Wood", 0.75, 0.0),
        "Leather": mi("MI_PropLeather", base, "T_Leather", 0.6, 0.0),
        "Iron": mi("MI_PropIron", base, "T_Iron", 0.42, 0.9),
        "TorchCloth": mi("MI_TorchCloth", base, "T_TorchCloth", 0.95, 0.0, glow=(6.0, 1.6, 0.25)),
    }
    # put the materials on the meshes themselves, by slot name
    slotmap = {"SM_PlayerTorch": {"Cloth": "TorchCloth"}}
    for mname, sm in meshes.items():
        sms = sm.get_editor_property("static_materials")
        for i, s in enumerate(sms):
            sn = str(s.get_editor_property("material_slot_name"))
            key = slotmap.get(mname, {}).get(sn, sn)
            for k in mats:
                if key.lower().startswith(k.lower()):
                    sm.set_material(i, mats[k])
                    break
            else:
                note(f"{mname}: no material for slot {sn}")
        eal.save_loaded_asset(sm)
    skin = dark_skin()
    att = compute_attach()
    data = {"materials": skin, "parts": {
        "Sarong": dict(att["Sarong"], mesh=f"{PD}/SM_Sarong"),
        "Mane": dict(att["Mane"], mesh=f"{PD}/SM_Mane"),
        "Kaduwa": dict(att["Kaduwa"], mesh=f"{PD}/SM_Kaduwa"),
        "Bracelet": dict(att["Bracelet"], mesh=f"{PD}/SM_Bracelet")}}
    json.dump(data, open(os.path.join(HERE, "mahasona_attach.json"), "w"), indent=1)
    note("attach json written")
except Exception:
    note("FAILED\n" + traceback.format_exc())
open(os.path.join(HERE, "build_props_report.txt"), "w").write("\n".join(out))
