import os, unreal
out = []
eal = unreal.EditorAssetLibrary
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
for a in sub.get_all_level_actors():
    lab = a.get_actor_label()
    cls = a.get_class().get_name()
    if any(k in lab.lower() for k in ("lamp", "light", "torch", "flame", "lantern", "fire")) or "Light" in cls:
        out.append(f"ACTOR {lab} | {cls} | {a.get_actor_location()} | folder {a.get_folder_path()}")
for p in ["/Game/ParagonKhaimera/FX/Textures/Explosions/T_FireySmoke_01_Fire",
          "/Game/ParagonKhaimera/FX/Textures/Explosions/T_FireySmoke_01_Fire_E"]:
    t = eal.load_asset(p)
    if t:
        out.append(f"TEX {p} {t.blueprint_get_size_x()}x{t.blueprint_get_size_y()}")
for root in ["/Niagara/DefaultAssets", "/Game/ParagonKhaimera/FX/ParticleSystems"]:
    try:
        for x in eal.list_assets(root, True, False)[:200]:
            out.append("ASSET " + x)
    except Exception as e:
        out.append(f"list {root} failed {e}")
out.append("SOUNDS:")
for x in eal.list_assets("/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Sounds/SoundCues", True, False):
    out.append(x)
open(os.path.join(os.path.dirname(__file__), "probe_fx_out.txt"), "w").write("\n".join(out))
