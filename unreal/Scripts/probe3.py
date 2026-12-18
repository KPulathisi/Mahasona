import unreal, os
eal = unreal.EditorAssetLibrary
out = []
def w(x): out.append(str(x))
for root in ["/Game/FirstPerson", "/Game/Characters", "/Game/Input"]:
    for p in eal.list_assets(root, recursive=True, include_folder=False):
        d = eal.find_asset_data(p)
        w(f"{str(d.asset_class_path.asset_name):28s} {p}")
# components of the player BP
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
for p in eal.list_assets("/Game/FirstPerson/Blueprints", recursive=True, include_folder=False):
    bp = eal.load_asset(p)
    if isinstance(bp, unreal.Blueprint):
        try:
            par = bp.generated_class().get_super_class() if hasattr(bp,'generated_class') else None
        except Exception as e:
            par = e
        w(f"--- {p} parent={par}")
        try:
            handles = sds.k2_gather_subobject_data_for_blueprint(bp)
            for h in handles:
                data = unreal.SubobjectDataBlueprintFunctionLibrary.get_data(h)
                obj = unreal.SubobjectDataBlueprintFunctionLibrary.get_object(data)
                w(f"    comp {unreal.SubobjectDataBlueprintFunctionLibrary.get_variable_name(data)} : {obj.get_class().get_name() if obj else None}")
        except Exception as e:
            w(f"    comps err {e}")
        try:
            for g in unreal.BlueprintToolset.list_graphs(bp):
                w(f"    graph {g.get_name()}")
        except Exception as e:
            w(f"    graphs err {e}")
gm = unreal.get_default_object(unreal.GameMapsSettings) if hasattr(unreal, "get_default_object") else None
p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "probe3_out.txt")
open(p, "w", encoding="utf-8").write("\n".join(out))
unreal.log("PROBE3 written")
