import unreal, os
BT = unreal.BlueprintToolset
out = []
def w(x): out.append(str(x))
w("PinID fields: " + str([p for p in dir(unreal.BlueprintPinID) if not p.startswith('_')]))
w("NodeInfo fields: " + str([p for p in dir(unreal.BlueprintNodeInfo) if not p.startswith('_')]))
for n in ["BlueprintPinInfo", "BlueprintNodeReferenceMatch", "BlueprintAddVariableOptions"]:
    c = getattr(unreal, n, None)
    w(f"{n}: " + (str([p for p in dir(c) if not p.startswith('_')]) if c else "none"))
path = "/Game/Mahasona/Test"
if unreal.EditorAssetLibrary.does_asset_exist(path + "/BP_Probe"):
    unreal.EditorAssetLibrary.delete_asset(path + "/BP_Probe")
bp = BT.create(path, "BP_Probe", unreal.Actor)
ev = BT.add_event(bp, "ReceiveBeginPlay", None)
g = BT.get_graph(bp, "EventGraph")
for q in ["Print String", "Set Actor Location", "AI MoveTo", "Get Player Pawn", "Apply Damage", "Line Trace By Channel"]:
    ms = BT.find_node_references(g, q, None)
    w(f"FIND {q}: " + " || ".join(f"{m}" for m in list(ms)[:4]))
ps = BT.create_node(g, "KismetSystemLibrary.PrintString", unreal.IntPoint(400, 0))
infos = BT.get_node_infos([ev, ps])
for i in infos:
    w("INFO: " + str(i))
p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "probe2_out.txt")
open(p, "w", encoding="utf-8").write("\n".join(out))
unreal.log("PROBE2 written")
