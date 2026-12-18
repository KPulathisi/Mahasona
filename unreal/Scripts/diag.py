import unreal, os
eal = unreal.EditorAssetLibrary
out = []
bp = eal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
cdo = unreal.get_default_object(bp.generated_class())
for v in ("CanSwing", "Health"):
    try:
        out.append(f"{v} = {cdo.get_editor_property(v)}")
    except Exception as e:
        out.append(f"{v} err {e}")
for imcp in ("/Game/Input/IMC_Default", "/Game/Input/IMC_MouseLook"):
    imc = eal.load_asset(imcp)
    for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings"):
        out.append(f"{imcp}: {m.get_editor_property('action').get_name() if m.get_editor_property('action') else None} <- {m.get_editor_property('key')}")
BT = unreal.BlueprintToolset
g = BT.get_graph(bp, "EventGraph")
for i in BT.get_node_infos(BT.find_nodes(g, "IA_Attack", None, False)):
    out.append(f"NODE {i.reference} outs={[(str(p.name), len(p.connected_pins)) for p in i.output_pins]}")
open(os.path.join(os.path.dirname(__file__), "diag_out.txt"), "w").write("\n".join(out))
