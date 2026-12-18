"""Remove the broken VR 'Reset Orientation and Position' node (and the ResetVR input event) from
Khaimera's sample player BP; it stops packaging in UE 5.9. The Anim BP casts to this class, so we keep it."""
import os, unreal
BT = unreal.BlueprintToolset
out = []
bp = unreal.EditorAssetLibrary.load_asset("/Game/ParagonKhaimera/Characters/Heroes/Khaimera/KhaimeraPlayerCharacter")
g = BT.get_graph(bp, "EventGraph")
nodes = BT.find_nodes(g, "", None, False)
infos = BT.get_node_infos(nodes)
if infos:
    out.append("info fields: " + ", ".join(a for a in dir(infos[0]) if not a.startswith("_"))[:600])
for info in infos:
    txt = " ".join(str(getattr(info, a, "")) for a in ("title", "name", "node_title", "reference", "kind"))
    pins = " ".join(str(p.name) for p in list(info.input_pins) + list(info.output_pins))
    if "reset" in (txt + str(info.node)).lower():
        out.append(f"deleting: {txt} | {info.node} | pins {pins}")
        BT.delete_node(info.node)
try:
    msgs = list(BT.compile_blueprint(bp, False))
except Exception as e:
    msgs = [f"compile error {e}"]
out.append("compile: " + (" | ".join(str(m) for m in msgs) or "clean"))
unreal.EditorAssetLibrary.save_loaded_asset(bp)
open(os.path.join(os.path.dirname(__file__), "fix_khaimera_player_out.txt"), "w").write("\n".join(out))
