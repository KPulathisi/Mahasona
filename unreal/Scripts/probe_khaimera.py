import os, unreal
eal = unreal.EditorAssetLibrary
out = []
skm = eal.load_asset("/Game/ParagonKhaimera/Characters/Heroes/Khaimera/Meshes/Khaimera")
for i, m in enumerate(skm.get_editor_property("materials")):
    mi = m.get_editor_property("material_interface")
    out.append(f"SLOT {i} {m.get_editor_property('material_slot_name')} -> {mi.get_path_name() if mi else None}")
    if mi:
        for kind, fn in (("V", unreal.MaterialEditingLibrary.get_vector_parameter_names),
                         ("S", unreal.MaterialEditingLibrary.get_scalar_parameter_names),
                         ("T", unreal.MaterialEditingLibrary.get_texture_parameter_names)):
            try:
                out.append(f"   {kind}: {[str(n) for n in fn(mi)]}")
            except Exception as e:
                out.append(f"   {kind}: err {e}")
        if isinstance(mi, unreal.MaterialInstance):
            for tp in mi.get_editor_property("texture_parameter_values"):
                t = tp.get_editor_property("parameter_value")
                out.append(f"   TEXVAL {tp.get_editor_property('parameter_info').get_editor_property('name')} = {t.get_path_name() if t else None}")
skel = skm.get_editor_property("skeleton")
try:
    out.append("SOCKETS: " + str([str(skm.get_socket_by_index(i).get_editor_property("socket_name")) for i in range(skm.num_sockets())]))
except Exception as e:
    out.append(f"SOCKETS err {e}")
try:
    sm = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem) if hasattr(unreal, "SkeletalMeshEditorSubsystem") else None
    comp = unreal.SkeletalMeshComponent()
    comp.set_skinned_asset_and_update(skm)
    names = [str(n) for n in comp.get_all_socket_names()]
except Exception as e:
    names = [f"err {e}"]
out.append("BONES: " + str(names))
open(os.path.join(os.path.dirname(__file__), "probe_khaimera_out.txt"), "w").write("\n".join(out))
