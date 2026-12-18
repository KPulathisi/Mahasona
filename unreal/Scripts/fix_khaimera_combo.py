"""Put back the ResetCombo custom event on KhaimeraPlayerCharacter (Khaimera_AnimBlueprint calls it)."""
import os, unreal
BT = unreal.BlueprintToolset
eal = unreal.EditorAssetLibrary
out = []
KH = "/Game/ParagonKhaimera/Characters/Heroes/Khaimera"
pc = eal.load_asset(f"{KH}/KhaimeraPlayerCharacter")
try:
    n = BT.add_event(pc, "Custom|ResetCombo", unreal.IntPoint(0, 4000))
    out.append(f"added event {n}")
except Exception as e:
    out.append(f"add event failed: {e}")
for p in (pc, eal.load_asset(f"{KH}/Khaimera_AnimBlueprint")):
    for attempt in range(2):
        try:
            msgs = list(BT.compile_blueprint(p, False))
        except Exception as e:
            msgs = [f"ERROR {e}"]
    errs = [str(m) for m in msgs if "rror" in str(m)]
    out.append(f"{p.get_name()}: " + (" | ".join(errs) if errs else "no errors"))
    eal.save_loaded_asset(p)
open(os.path.join(os.path.dirname(__file__), "fix_khaimera_combo_out.txt"), "w").write("\n".join(out))
