"""Cap big textures at 1024 px so the packaged game is much smaller (night scene, 1K is plenty)."""
import os, unreal
eal = unreal.EditorAssetLibrary
ar = unreal.AssetRegistryHelpers.get_asset_registry()
out = []
done = 0
for root in ("/Game/ParagonKhaimera", "/Game/Characters"):
    for d in ar.get_assets_by_path(root, recursive=True):
        if str(d.asset_class_path.asset_name) != "Texture2D":
            continue
        t = eal.load_asset(str(d.package_name))
        try:
            w, h = t.blueprint_get_size_x(), t.blueprint_get_size_y()
        except Exception:
            continue
        if max(w, h) > 1024 and t.get_editor_property("max_texture_size") != 1024:
            t.set_editor_property("max_texture_size", 1024)
            eal.save_loaded_asset(t, False)
            done += 1
out.append(f"capped {done} textures at 1024")
open(os.path.join(os.path.dirname(__file__), "shrink_textures_out.txt"), "w").write("\n".join(out))
