"""py tune_fire.py A B Hand  - set fire brightness on the three fire material instances"""
import sys, unreal
mel = unreal.MaterialEditingLibrary
eal = unreal.EditorAssetLibrary
vals = [float(v) for v in sys.argv[1:4]]
for name, v in zip(("MI_Fire_A", "MI_Fire_B", "MI_Fire_Hand"), vals):
    m = eal.load_asset("/Game/Mahasona/FX/" + name)
    mel.set_material_instance_scalar_parameter_value(m, "Brightness", v)
    mel.update_material_instance(m)
    eal.save_loaded_asset(m)
unreal.log("fire brightness set")
