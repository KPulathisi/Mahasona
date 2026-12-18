import os, unreal
BT = unreal.BlueprintToolset
out = []
for p in ("/Game/Mahasona/Blueprints/BP_Mahasona", "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter"):
    bp = unreal.EditorAssetLibrary.load_asset(p)
    g = BT.get_graph(bp, "EventGraph")
    nodes = BT.find_nodes(g, "PlaySound", None, False)
    for info in BT.get_node_infos(nodes):
        for pin in info.input_pins:
            if str(pin.name) == "Sound":
                vals = {}
                for k in ("default_value", "default_object", "value"):
                    try:
                        vals[k] = str(getattr(pin, k))
                    except Exception:
                        pass
                out.append(f"{p.split('/')[-1]} {info.title if hasattr(info,'title') else ''} {vals}")
    if not out:
        out.append(f"{p}: no nodes; info attrs: {dir(BT.get_node_infos(BT.find_nodes(g, '', None, False))[0].input_pins[0])}")
open(os.path.join(os.path.dirname(__file__), "probe_sounds_out.txt"), "w").write("\n".join(out))
