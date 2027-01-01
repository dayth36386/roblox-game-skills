"""shots.py OUT.jpg [Edit|Client] ex,ey,ez,lx,ly,lz ...  : pictures of the open place, places in the axes of the plan (x right, y back, z up); several become OUT-1.jpg ..."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from push import open_place
out, rest = sys.argv[1], sys.argv[2:]
model = rest.pop(0) if rest[0] in ("Edit", "Client") else "Edit"
s = open_place(look=True)
try:
    for i, v in enumerate(rest):
        q = list(map(float, v.split(",")))
        f = out if len(rest) == 1 else out.replace(".jpg", f"-{i + 1}.jpg")
        s.shot(f, model, [-q[0], q[2], q[1]], [-q[3], q[5], q[4]])
        print(f)
finally:
    s.p.terminate()
