"""
Mahasona - tune the night look of L_NightYard.
Run after build_night_yard.py. Safe to run many times.
"""
import unreal

actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
level_sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def find(label):
    for a in actor_sub.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None


def setp(obj, name, value):
    try:
        obj.set_editor_property(name, value)
    except Exception as e:
        unreal.log_warning(f"Mahasona tune: skipped {name}: {e}")


# --- exposure: auto, but clamped so night stays dark
ppv = find("NightMood")
s = ppv.settings
for name, val in [
    ("override_auto_exposure_method", True),
    ("auto_exposure_method", unreal.AutoExposureMethod.AEM_HISTOGRAM),
    ("override_auto_exposure_bias", True),
    ("auto_exposure_bias", 0.0),
    ("override_auto_exposure_apply_physical_camera_exposure", True),
    ("auto_exposure_apply_physical_camera_exposure", False),
    ("override_auto_exposure_min_brightness", True),
    ("auto_exposure_min_brightness", -1.5),
    ("override_auto_exposure_max_brightness", True),
    ("auto_exposure_max_brightness", 0.5),
    ("override_auto_exposure_speed_up", True),
    ("auto_exposure_speed_up", 1.0),
    ("override_auto_exposure_speed_down", True),
    ("auto_exposure_speed_down", 0.6),
    ("override_bloom_intensity", True),
    ("bloom_intensity", 0.4),
    ("override_white_temp", True),
    ("white_temp", 6500.0),      # neutral, so torch fire stays orange
]:
    setp(s, name, val)
ppv.set_editor_property("settings", s)

# --- moon: low in the sky, cold, a little stronger so shapes read
moon = find("Moonlight")
mc = moon.get_component_by_class(unreal.DirectionalLightComponent)
moon.set_actor_rotation(unreal.Rotator(roll=0, pitch=-40, yaw=-130), False)
setp(mc, "intensity", 0.5)
setp(mc, "light_color", unreal.Color(r=150, g=175, b=255, a=255))

# --- sky light: almost nothing, night ambient
sky = find("SkyLight")
sc = sky.get_component_by_class(unreal.SkyLightComponent)
setp(sc, "intensity", 0.08)

# --- fog: thinner, darker, hugging the ground
fog = find("GroundMist")
fc = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
setp(fc, "fog_density", 0.02)
setp(fc, "fog_height_falloff", 0.6)
setp(fc, "fog_inscattering_luminance", unreal.LinearColor(0.004, 0.006, 0.012, 1))
setp(fc, "volumetric_fog_albedo", unreal.Color(r=120, g=130, b=150, a=255))
setp(fc, "volumetric_fog_extinction_scale", 2.0)
setp(fc, "fog_max_opacity", 0.95)

# --- torches: stronger so they are the main light source
for a in actor_sub.get_all_level_actors():
    if a.get_actor_label().endswith("_Light") and a.get_actor_label().startswith("Torch_"):
        pc = a.get_component_by_class(unreal.PointLightComponent)
        setp(pc, "intensity", 60.0)      # candela; a real torch is ~10-100
        setp(pc, "attenuation_radius", 1600.0)
        setp(pc, "light_color", unreal.Color(r=255, g=120, b=40, a=255))

level_sub.save_current_level()
unreal.log("Mahasona: night look tuned")
