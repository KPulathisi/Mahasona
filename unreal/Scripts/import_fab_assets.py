"""
Mahasona - import the free Fab / Megascans downloads into the project.

Reads from  <Project>/FabDownloads  (downloaded with the Epic launcher)
Writes to   /Game/Mahasona/Fab/...

 - 3D models (.gltf / .glb)  -> /Game/Mahasona/Fab/Models/<Name>
 - texture sets (surfaces)   -> /Game/Mahasona/Fab/Surfaces/<Name>  + a material M_<Name>

Safe to run again: existing assets are skipped.
"""
import os
import glob
import unreal

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary

ROOT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "FabDownloads")
DEST = "/Game/Mahasona/Fab"

# folder name in FabDownloads -> short asset name
MODELS = {
    "Alexandra Palm": "AlexandraPalm",
    "Tropical Palm": "TropicalPalm",
    "Clay Pot": "ClayPot",
    "Dead Tree": "DeadTree",
    "Fallen Log": "FallenLog",
    "Granite Rock": "GraniteRock",
    "Icelandic Mossy Rock": "MossyRock",
    "Modular Wooden Fence": "WoodenFence",
    "Mossy Tree Stump": "TreeStump",
    "Old Tomb": "OldTomb",
    "Historic Medieval Library Torch Metal Rusty 03": "WallTorch",
}
SURFACES = {
    "Dry Mud Ground": "DryMudGround",
    "Mud Plastered Wall": "MudWall",
    "Hay": "Hay",
}


def log(msg):
    unreal.log("Mahasona import: " + msg)


def find_dir(prefix):
    for d in os.listdir(ROOT):
        if d.startswith(prefix + "-"):
            return os.path.join(ROOT, d)
    return None


def pick_model_file(folder):
    files = glob.glob(os.path.join(folder, "**", "*.gl*"), recursive=True)
    files = [f for f in files if f.lower().endswith((".gltf", ".glb"))]
    # plants: use the "_fixed" copy (the plain glTF with its ../ paths corrected)
    fixed = [f for f in files if "_fixed" in f.lower()]
    plain = [f for f in files if "nonue" not in f.lower()]
    return (fixed or plain or files or [None])[0]


def run_import(files, dest):
    tasks = []
    for f in files:
        t = unreal.AssetImportTask()
        t.set_editor_property("filename", f)
        t.set_editor_property("destination_path", dest)
        t.set_editor_property("automated", True)
        t.set_editor_property("replace_existing", True)
        t.set_editor_property("save", True)
        tasks.append(t)
    asset_tools.import_asset_tasks(tasks)
    out = []
    for t in tasks:
        out += list(t.get_editor_property("imported_object_paths") or [])
    return out


# ------------------------------------------------------------------ models
for folder_name, short in MODELS.items():
    dest = f"{DEST}/Models/{short}"
    if eal.does_directory_exist(dest) and eal.list_assets(dest, recursive=True):
        log(f"{short}: already imported")
        continue
    folder = find_dir(folder_name)
    if not folder:
        log(f"{short}: download folder missing, skipped")
        continue
    f = pick_model_file(folder)
    if not f:
        log(f"{short}: no glTF file found, skipped")
        continue
    paths = run_import([f], dest)
    log(f"{short}: imported {len(paths)} assets from {os.path.basename(f)}")


# ------------------------------------------------------------------ surfaces
def tex_settings(tex, kind):
    if kind == "normal":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif kind == "mask":
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property("srgb", False)
    eal.save_loaded_asset(tex)


def sampler(mat, tex, x, y, uv, kind):
    s = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, x, y)
    s.set_editor_property("texture", tex)
    if kind == "normal":
        s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    elif kind == "mask":
        s.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    mel.connect_material_expressions(uv, "", s, "UVs")
    return s


for folder_name, short in SURFACES.items():
    dest = f"{DEST}/Surfaces/{short}"
    mat_path = f"{dest}/M_{short}"
    if eal.does_asset_exist(mat_path):
        log(f"M_{short}: already built")
        continue
    folder = find_dir(folder_name)
    if not folder:
        log(f"{short}: download folder missing, skipped")
        continue
    wanted = {}
    for f in glob.glob(os.path.join(folder, "**", "*.jpg"), recursive=True):
        n = os.path.basename(f)
        for key in ("BaseColor", "Normal", "Roughness", "AO"):
            if n.endswith(f"_{key}.jpg"):
                wanted[key] = f
    run_import(list(wanted.values()), dest)

    tex = {}
    for key, f in wanted.items():
        p = f"{dest}/{os.path.splitext(os.path.basename(f))[0]}"
        if eal.does_asset_exist(p):
            tex[key] = eal.load_asset(p)
    if "Normal" in tex:
        tex_settings(tex["Normal"], "normal")
    for k in ("Roughness", "AO"):
        if k in tex:
            tex_settings(tex[k], "mask")

    mat = asset_tools.create_asset(f"M_{short}", dest, unreal.Material, unreal.MaterialFactoryNew())
    # tiling as a parameter, so each use can set its own repeat
    tile = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1200, 0)
    tile.set_editor_property("parameter_name", "Tiling")
    tile.set_editor_property("default_value", 1.0)
    tc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1200, -200)
    uv = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -1000, -100)
    mel.connect_material_expressions(tc, "", uv, "A")
    mel.connect_material_expressions(tile, "", uv, "B")

    y = -400
    if "BaseColor" in tex:
        s = sampler(mat, tex["BaseColor"], -700, y, uv, "color")
        mel.connect_material_property(s, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    if "Normal" in tex:
        s = sampler(mat, tex["Normal"], -700, y + 300, uv, "normal")
        mel.connect_material_property(s, "RGB", unreal.MaterialProperty.MP_NORMAL)
    if "Roughness" in tex:
        s = sampler(mat, tex["Roughness"], -700, y + 600, uv, "mask")
        mel.connect_material_property(s, "R", unreal.MaterialProperty.MP_ROUGHNESS)
    if "AO" in tex:
        s = sampler(mat, tex["AO"], -700, y + 900, uv, "mask")
        mel.connect_material_property(s, "R", unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    mel.recompile_material(mat)
    eal.save_asset(mat_path)
    log(f"M_{short}: built from {len(tex)} textures")

log("done")
