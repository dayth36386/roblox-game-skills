"""push.py kit [NAME...|all]   sends the numbers of out/kit/NAME.kit (only what is new) into ServerStorage.KitData of the open EMPTY place and builds
                            the live pieces in ServerStorage.Kit. Nothing is uploaded to Roblox.
push.py kit again           builds every piece afresh, when roofs or leaves are missing in the map (then village/world.py and setup.luau)
push.py src                 writes the scripts of src/ into the place (folder name = service path, see WHERE)
push.py run FILE [Edit]     runs a Luau file and prints what it returns
The place is found by its name (PLACE, default Place1); a place that is published is refused, so the main game can never be hit."""
import base64, compression.zstd as zstd, glob, hashlib, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import Studio
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLACE = os.environ.get("PLACE", "Place1")
OUT = ROOT + "/out"
WHERE = {"shared": "ReplicatedStorage/Village", "server": "ServerScriptService", "client": "StarterPlayer/StarterPlayerScripts"}


def path(name):
    return next(p for p in (f"{OUT}/kit/{name}.kit", f"{OUT}/{name}.kit") if os.path.exists(p))


def mark(name):
    return hashlib.sha1(open(path(name), "rb").read()).hexdigest()[:12]


def lua(text):
    n = 0
    while "]" + "=" * n + "]" in text or text.endswith("]" + "=" * n):
        n += 1
    return "[" + "=" * n + "[\n" + text + "]" + "=" * n + "]"


def open_place(look=False):
    """look: only to take pictures or read, allowed while the game runs"""
    s = Studio(PLACE)
    if not look and "Edit" not in s.text(s.call("get_studio_state", {})).split("\n")[0]:
        sys.exit("somebody plays: nothing was changed")
    if s.run("return tostring(game.PlaceId)").strip() != "0":
        sys.exit("this is not the empty test place: nothing was touched")
    return s


HEAD = '''local S=game.ServerStorage local D=S:FindFirstChild("KitData") or Instance.new("Folder") D.Name="KitData" D.Parent=S
local function put(name,i,bytes,pieces,mark,text) local f=D:FindFirstChild(name) if f and i==1 then f:Destroy() f=nil end
if not f then f=Instance.new("Folder") f.Name=name f.Parent=D end
f:SetAttribute("Bytes",bytes) f:SetAttribute("Pieces",pieces) f:SetAttribute("Mark",mark)
local v=Instance.new("StringValue") v.Name=tostring(i) v.Value=text v.Parent=f end\n'''
BUILD = '''local R=game.ServerStorage local K=R:FindFirstChild("Kit") or Instance.new("Folder") K.Name="Kit" K.Parent=R
if not R:FindFirstChild("PaintKeep") then local f=Instance.new("Folder") f.Name="PaintKeep" f.Parent=R end
local copy=game.ReplicatedStorage.Village.KitBuilder:Clone() copy.Parent=R local t=os.clock()
local B=require(copy) copy:Destroy() local n=0
for _,name in string.split("%s",",") do local ok,m=pcall(B.model,R.KitData[name]) if not ok then return name..": "..tostring(m) end
local old=K:FindFirstChild(m.Name) if old then old:Destroy() end m.Parent=K n+=1 end
return string.format("%%d built in %%.1f s",n,os.clock()-t)'''


def kit(s, names):
    if names == ["again"]:                                                          # the models were never uploaded: after some playtests the map loses them bit by bit
        s.run('local k=game.ServerStorage:FindFirstChild("Kit") if k then k:Destroy() end local p=game.ServerStorage:FindFirstChild("PaintKeep") if p then p:Destroy() end return 1')
        names = ["all"]
    if not names or names == ["all"]:
        names = sorted(os.path.basename(p)[:-4] for p in glob.glob(OUT + "/*.kit")) + sorted(os.path.basename(p)[:-4] for p in glob.glob(OUT + "/kit/*.kit"))  # skins first
    have = json.loads(s.run('local o={_=1} local D=game.ServerStorage:FindFirstChild("KitData") for _,f in D and D:GetChildren() or {} do o[f.Name]=f:GetAttribute("Mark") or "?" end return game:GetService("HttpService"):JSONEncode(o)'))
    new = [n for n in names if have.get(n) != mark(n)]
    calls, size, total = [HEAD], 0, 0
    for name in new:
        raw = open(path(name), "rb").read()
        cut = raw.index(b"\n")
        head = json.loads(raw[:cut])
        j = f"{OUT}/kit/{name}.json"
        if os.path.exists(j):
            info = json.load(open(j))
            head.update({k: info[k] for k in ("solid", "ramps", "lamps", "spots") if info.get(k)})
        text = json.dumps(head, separators=(",", ":")).encode()
        pack = zstd.compress(len(text).to_bytes(4, "little") + text + raw[cut + 1:], 12)
        step, n = 147000, -(-len(pack) // 147000)
        total += len(pack)
        for i in range(n):
            b = base64.b64encode(pack[i * step:(i + 1) * step]).decode()
            if size + len(b) > 180000 and size:
                calls.append(HEAD)
                size = 0
            calls[-1] += f'put("{name}",{i + 1},{len(pack)},{n},"{mark(name)}","{b}")\n'
            size += len(b)
    if new:
        for c in calls:
            s.run(c + "return 1")
        print(len(new), "pieces sent,", f"{total / 1e6:.2f} MB in {len(calls)} calls", flush=True)
    built = set(json.loads(s.run('local o={"_"} local D=game.ServerStorage:FindFirstChild("Kit") for _,f in D and D:GetChildren() or {} do table.insert(o,f.Name) end return game:GetService("HttpService"):JSONEncode(o)')))
    new = [n for n in names if n in new or n not in built]                              # also those that were sent before but could not be built
    live = [n for n in new if json.loads(open(path(n), "rb").readline())["parts"]]
    for i in range(0, len(live), 25):
        print(s.run(BUILD % ",".join(live[i:i + 25])), flush=True)


KINDS = {".server.luau": "Script", ".client.luau": "LocalScript", ".luau": "ModuleScript"}
WRITE = '''local at=game for w in string.gmatch("%s","[^/]+") do local n=at:FindFirstChild(w) if not n then n=Instance.new("Folder") n.Name=w n.Parent=at end at=n end
local o=at:FindFirstChild("%s") if o and o.ClassName~="%s" then o:Destroy() o=nil end
if not o then o=Instance.new("%s") o.Name="%s" o.Parent=at end
local text=%s if o.Source~=text then o.Source=text return "new" end return "same"'''


def src(s):
    files = [(w, p) for k, w in WHERE.items() for p in sorted(glob.glob(f"{ROOT}/src/{k}/*.luau"))] + [(WHERE["shared"], ROOT + "/studio/KitBuilder.luau")]
    for place, f in files:
        kind = next(k for k in KINDS if f.endswith(k))
        name = os.path.basename(f)[:-len(kind)]
        if "new" in s.run(WRITE % (place, name, KINDS[kind], KINDS[kind], name, lua(open(f, encoding="utf-8").read()))):
            print("  wrote", place + "/" + name, flush=True)


if __name__ == "__main__":
    s = open_place()
    try:
        if "Edit" not in s.text(s.call("get_studio_state", {})).split("\n")[0]:
            sys.exit("somebody plays: nothing was pushed")
        if sys.argv[1] == "kit":
            kit(s, sys.argv[2:])
        elif sys.argv[1] == "src":
            src(s)
        elif sys.argv[1] == "run":
            print(s.run(open(sys.argv[2]).read(), *(sys.argv[3:4] or ["Edit"])))
    finally:
        s.p.terminate()
