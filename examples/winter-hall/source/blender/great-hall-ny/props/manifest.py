"""Inventory of model variants in this particular Blender export."""
from pathlib import Path

def update(path, infos):
    rows=["# Blender export", "", "Dimensions are in metres. The origin is the placement pivot.", "",
          "| Model | Width × depth × height | Triangles | Materials |", "| --- | --- | ---: | --- |"]
    for asset in infos:
        size=" × ".join("%.3f" % n for n in asset["size"])
        rows.append("| %s | %s | %s | %s |" % (asset["name"],size,asset["tris"],", ".join(asset["slots"])))
    dest=Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(rows)+"\n",encoding="utf-8")
