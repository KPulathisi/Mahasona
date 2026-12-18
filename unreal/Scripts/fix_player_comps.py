import unreal, os
eal = unreal.EditorAssetLibrary
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
SDL = unreal.SubobjectDataBlueprintFunctionLibrary
bp = eal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
out = []
hs = list(sds.k2_gather_subobject_data_for_blueprint(bp))
names = {}
for h in hs:
    d = SDL.get_data(h)
    n = str(SDL.get_variable_name(d))
    names.setdefault(n, []).append(h)
    obj = SDL.get_object(d)
    out.append(f"{n} : {obj.get_class().get_name() if obj else None}")
wanted = {"AxePivot", "AxeHandle", "AxeBlade", "TorchPivot", "TorchStick", "TorchFlame", "TorchLight"}
# anything that looks like a leftover copy: SceneComponent/StaticMeshComponent/PointLightComponent with generic or numbered names
extra = []
for n, lst in names.items():
    base = n.rstrip("0123456789").rstrip("_")
    if n not in wanted and (base in wanted or n.startswith(("Scene", "StaticMesh", "PointLight"))):
        extra += lst
out.append(f"EXTRA: {len(extra)}")
if extra:
    try:
        r = sds.delete_subobjects(hs[0], extra, bp)
        out.append(f"deleted {r}")
    except Exception as e:
        out.append(f"delete err {e}")
    unreal.BlueprintToolset.compile_blueprint(bp, False)
    eal.save_loaded_asset(bp)
hs = list(sds.k2_gather_subobject_data_for_blueprint(bp))
out.append("AFTER: " + ", ".join(str(SDL.get_variable_name(SDL.get_data(h))) for h in hs))
open(os.path.join(os.path.dirname(__file__), "fix_out.txt"), "w").write("\n".join(out))
