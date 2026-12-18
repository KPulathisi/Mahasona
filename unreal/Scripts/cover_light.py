"""py cover_light.py add|remove  - a temporary torch-like light on Mahasona for screenshots (never saved)"""
import sys, unreal
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mode = sys.argv[-1]
for a in sub.get_all_level_actors():
    if a.get_actor_label() == "TempCoverLight":
        sub.destroy_actor(a)
if mode == "add":
    for a in sub.get_all_level_actors():
        if a.get_actor_label() == "Mahasona":
            p = a.get_actor_location()
            l = sub.spawn_actor_from_class(unreal.PointLight, unreal.Vector(p.x - 280, p.y - 170, p.z + 110))
            l.set_actor_label("TempCoverLight")
            c = l.get_component_by_class(unreal.PointLightComponent)
            c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
            c.set_editor_property("intensity", 120.0)
            c.set_editor_property("light_color", unreal.Color(r=255, g=140, b=60, a=255))
            c.set_editor_property("attenuation_radius", 1400.0)
