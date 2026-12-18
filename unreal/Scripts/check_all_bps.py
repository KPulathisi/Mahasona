"""Compile every Blueprint under /Game and list the ones with errors (packaging fails on any)."""
import os, unreal
BT = unreal.BlueprintToolset
eal = unreal.EditorAssetLibrary
ar = unreal.AssetRegistryHelpers.get_asset_registry()
out = []
n = 0
for d in ar.get_assets_by_path("/Game", recursive=True):
    cls = str(d.asset_class_path.asset_name)
    if cls not in ("Blueprint", "AnimBlueprint", "WidgetBlueprint"):
        continue
    path = str(d.package_name)
    n += 1
    try:
        bp = eal.load_asset(path)
        msgs = [str(m) for m in BT.compile_blueprint(bp, False)]
    except Exception as e:
        msgs = [f"Error: {e}"]
    errs = [m for m in msgs if "rror" in m]
    if errs:
        out.append(f"{path}: {' | '.join(errs)[:400]}")
out.insert(0, f"checked {n} blueprints, {len(out)} with errors")
open(os.path.join(os.path.dirname(__file__), "check_all_bps_out.txt"), "w").write("\n".join(out))
