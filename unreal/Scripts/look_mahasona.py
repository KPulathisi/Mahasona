"""Point the editor camera at Mahasona and write facts about him to look_out.txt."""
import os, unreal
out = []
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
m = None
for a in sub.get_all_level_actors():
    if a.get_actor_label() == "Mahasona":
        m = a
if m is None:
    out.append("Mahasona not found")
else:
    loc = m.get_actor_location()
    mesh = m.get_editor_property("mesh")
    out.append(f"loc {loc}")
    out.append(f"mesh {mesh.get_editor_property('skeletal_mesh_asset')}")
    out.append(f"anim {mesh.get_editor_property('anim_class')}")
    out.append(f"scale {mesh.get_editor_property("relative_scale3d")} rel {mesh.get_editor_property("relative_location")}")
    o, e = m.get_actor_bounds(False)
    out.append(f"bounds origin {o} extent {e}")
    cam = unreal.Vector(loc.x - 600, loc.y - 600, loc.z + 120)
    ues.set_level_viewport_camera_info(cam, unreal.MathLibrary.find_look_at_rotation(cam, loc))
open(os.path.join(os.path.dirname(__file__), "look_out.txt"), "w").write("\n".join(out))
