"""py look_at.py <ActorLabel> [distance] [height]  - point the editor camera at an actor"""
import sys, unreal
label = sys.argv[1]
dist = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
hgt = float(sys.argv[3]) if len(sys.argv) > 3 else 40.0
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = ues.get_game_world()
actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor) if world else sub.get_all_level_actors()
for a in actors:
    if a.get_actor_label() == label:
        p = a.get_actor_location()
        p = unreal.Vector(p.x, p.y, p.z + 30)
        cam = unreal.Vector(p.x - dist * 0.8, p.y - dist * 0.6, p.z + hgt)
        ues.set_level_viewport_camera_info(cam, unreal.MathLibrary.find_look_at_rotation(cam, p))
