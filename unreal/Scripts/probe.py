import unreal, os
out = []
for name in ["BlueprintToolset", "BlueprintDslToolset", "NavMeshToolset", "InputToolset", "FabToolset", "AgentSkillToolset"]:
    cls = getattr(unreal, name, None)
    out.append(f"=== {name}: {cls}")
    if cls is None:
        continue
    for m in dir(cls):
        if m.startswith("_"):
            continue
        try:
            doc = (getattr(cls, m).__doc__ or "").strip().replace("\n", " | ")
        except Exception:
            doc = ""
        out.append(f"{m} :: {doc[:700]}")
p = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Scripts", "probe_out.txt")
open(p, "w", encoding="utf-8").write("\n".join(out))
unreal.log("PROBE written " + p)
