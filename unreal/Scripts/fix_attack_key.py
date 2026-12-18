import unreal, os
eal = unreal.EditorAssetLibrary
out = []
imc = eal.load_asset("/Game/Input/IMC_Default")
ia = eal.load_asset("/Game/Input/Actions/IA_Attack")
k = unreal.Key()
k.set_editor_property("key_name", "LeftMouseButton")
out.append("new key text: " + k.export_text())
# remove blank mappings for IA_Attack, then map again
try:
    imc.unmap_all_keys_from_action(ia)
except Exception as e:
    out.append(f"unmap err {e}")
imc.map_key(ia, k)
eal.save_asset("/Game/Input/IMC_Default")
for m in imc.get_editor_property("default_key_mappings").get_editor_property("mappings"):
    a = m.get_editor_property("action")
    out.append(f"{a.get_name() if a else None} <- {m.get_editor_property('key').export_text()}")
open(os.path.join(os.path.dirname(__file__), "diag_out.txt"), "w").write("\n".join(out))
