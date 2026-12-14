r"""Copy prep/flow_*.tfl into another folder, replacing the original author's project path with this laptop's.

    .venv\Scripts\python.exe -I scripts\P_repoint_local.py prep D:\DV_Project_hormuz-ports-main prep\local
"""
import json
import sys
import zipfile
from pathlib import Path

OLD = r"C:\Users\Shining star\Desktop\Data Visualization\Project\hormuz-ports"

src, root, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
esc = lambda s: json.dumps(s)[1:-1]

for flow in sorted(src.glob("flow_*.tfl")):
    n = left = 0
    with zipfile.ZipFile(flow) as zin, zipfile.ZipFile(out / flow.name, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item)
            if item.filename in ("flow", "displaySettings"):
                text = data.decode("utf-8")
                for old, new in ((esc(OLD), esc(root)), (OLD.replace("\\", "/"), root.replace("\\", "/"))):
                    n += text.count(old)
                    text = text.replace(old, new)
                left += text.count("Shining star")
                data = text.encode("utf-8")
            zout.writestr(item.filename, data)  # fresh entry headers; Prep rejects reused ones
    print(f"{flow.name}: {n} paths re-pointed, {left} old references left")
