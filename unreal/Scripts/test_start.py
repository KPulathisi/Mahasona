"""Toggle PlayerStart between its real spot and a test spot near Mahasona.
   py test_start.py near   /   py test_start.py home"""
import sys, unreal
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mode = sys.argv[-1]
for a in sub.get_all_level_actors():
    if a.get_actor_label() == "PlayerStart":
        if mode == "near":
            a.set_actor_location(unreal.Vector(2400, 700, 120), False, False)
            a.set_actor_rotation(unreal.Rotator(0, 0, 32), False)   # roll, pitch, yaw -> face the graveyard
        else:
            a.set_actor_location(unreal.Vector(-900, -400, 120), False, False)
            a.set_actor_rotation(unreal.Rotator(0, 0, 25), False)
        unreal.log("PlayerStart -> " + mode)
if mode != "near":
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log("saved")
