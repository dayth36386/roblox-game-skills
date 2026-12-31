"""One playtest, many checks. Starting and stopping Studio is the slow and fragile part, so everything that has to be seen runs in one go.

    python3 playtest.py checks/smoke.py my_check.py ...        --keep leaves the game running at the end

A check is a small Python file. These names are ready in it (each check gets fresh ones, so nothing it calls "s" or "c" breaks the next):
    server(luau)  client(luau)      runs code there; `return` something to get it back as text. At most 20 seconds a call
    until(luau, seconds, "Client")  waits for the code to return true
    walk([(x, y, z), ...], seconds) the player's own body walks there with real collisions. "ok ..." or "STUCK ... at x y z"
    shot("name", (camera), (look))  picture into ./shots/name.jpg; without places: what the player sees
    ok("what", condition, "detail") one line PASS or FAIL
    ab(on, off, rounds=6)           mean frame time with a thing on and off by turns, in milliseconds
    errors()                        what the console holds that looks like a fault
It never starts while somebody plays, only stops what it started itself, and ends with 1 when a line failed."""
import json, os, subprocess, sys, time, traceback
from project import find
from studio import Studio

WALK = '''local pts={%s} local RS=game:GetService("RunService") local me=game.Players.LocalPlayer.Character local hum=me:FindFirstChildOfClass("Humanoid") local root=me.HumanoidRootPart
local i,t0,stuck,last=1,os.clock(),0,root.Position
local function go() local q=pts[i] if not q then return end local d=Vector3.new(q.X-root.Position.X,0,q.Z-root.Position.Z) if d.Magnitude<1.3 then i+=1 else hum:Move(d.Unit) end end
local a=RS.PreSimulation:Connect(go) RS:BindToRenderStep("CheckWalk",Enum.RenderPriority.Input.Value+6,go)
while pts[i] and os.clock()-t0<%g do task.wait(.1) if (root.Position-last).Magnitude<.15 then stuck+=.1 else stuck=0 end last=root.Position if stuck>2.5 then break end end
a:Disconnect() RS:UnbindFromRenderStep("CheckWalk") hum:Move(Vector3.zero) local p=root.Position
return string.format("%%s %%d of %%d points, %%.0f s, at %%.1f %%.1f %%.1f",pts[i] and "STUCK" or "ok",i-1,#pts,os.clock()-t0,p.X,p.Y,p.Z)'''
AB = '''local RS=game:GetService("RunService") local sum,n={0,0},{0,0}
local function on() %s end local function off() %s end
for r=1,%d do for k,f in {on,off} do f() task.wait(.25) local t=os.clock() while os.clock()-t<1.1 do sum[k]+=RS.RenderStepped:Wait() n[k]+=1 end end end on()
return string.format("%%.2f %%.2f",sum[1]/n[1]*1000,sum[2]/n[2]*1000)'''


def locked():
    """True while the screen of a Mac is locked: Studio draws nothing then, so pictures fail and render steps stand still"""
    if sys.platform != "darwin":
        return False
    t = subprocess.run(["ioreg", "-n", "Root", "-d1", "-a"], capture_output=True, text=True).stdout
    i = t.find("CGSSessionScreenIsLocked")
    return i >= 0 and "<true/>" in t[i:i + 60]


def tools(st, tally):
    def server(code): return st.run(code, "Server", 25).strip()
    def client(code): return st.run(code, "Client", 25).strip()

    def until(code, seconds=20, model="Client"):
        end = time.time() + seconds
        while time.time() < end:
            try:
                if st.run(code, model, 20).strip() == "true":
                    return True
            except (RuntimeError, TimeoutError):
                pass
            time.sleep(.4)
        return False

    def walk(points, seconds=17):
        return client(WALK % (",".join("Vector3.new(%g,%g,%g)" % tuple(p) for p in points), min(seconds, 17)))

    def shot(name, camera=None, look=None):
        if locked():
            print("  no picture, the screen is locked:", name)
            return None
        os.makedirs("shots", exist_ok=True)
        path = st.shot(f"shots/{name}.jpg", "Client", camera, look)
        print("  picture", path, flush=True)
        return path

    def ok(what, good, detail=""):
        tally.append(bool(good))
        print("PASS" if good else "FAIL", what, detail, flush=True)
        return bool(good)

    def ab(on, off, rounds=6):
        a, b = map(float, client(AB % (on, off, min(rounds, 7))).split())
        print(f"  on {a:.2f} ms, off {b:.2f} ms, costs {a - b:+.2f} ms a frame", flush=True)
        return a, b

    def errors():
        """lines of the console that look like a fault. A store that cannot be reached is normal in Studio"""
        lines = st.text(st.call("get_console_output")).splitlines()
        signs = ("error", "attempt to", "is not a valid member", "stack begin", "infinite yield", "exhausted")
        return [x for x in lines if any(k in x.lower() for k in signs) and "datastore" not in x.lower()]

    return dict(server=server, client=client, until=until, walk=walk, shot=shot, ok=ok, ab=ab, errors=errors, locked=locked, studio=st, json=json, time=time, __name__="check")


def main(args):
    keep, files = "--keep" in args, [os.path.abspath(a) for a in args if not a.startswith("--")]
    for f in files:
        compile(open(f, encoding="utf-8").read(), f, "exec")  # a slip in a check is found before the game starts
    root, said = find()
    tally = []
    with Studio(said["place"] or None) as st:
        if "Edit" not in st.text(st.call("get_studio_state")).split("\n")[0]:
            raise SystemExit("somebody is playing in Studio: not started")
        t0 = time.time()
        st.call("start_stop_play", {"is_start": True}, 90)
        try:
            use = tools(st, tally)
            if not use["ok"]("the player can play", use["until"](said["ready"], 60), f"after {time.time() - t0:.0f} s"):
                files = []
            for f in files:
                print("==", os.path.basename(f), flush=True)
                try:
                    exec(compile(open(f, encoding="utf-8").read(), f, "exec"), tools(st, tally))
                except Exception:
                    tally.append(False)
                    print("FAIL the check itself broke\n" + traceback.format_exc(limit=-3), flush=True)
            bad = use["errors"]()
            use["ok"]("nothing red in the console", not bad, "\n  ".join([""] + bad[-12:]))
        finally:
            if not keep:
                st.call("start_stop_play", {"is_start": False}, 60)
    print(f"{sum(tally)} passed, {len(tally) - sum(tally)} failed")
    sys.exit(0 if all(tally) else 1)


if __name__ == "__main__":
    if len(sys.argv) < 2 or any(a.startswith("-") and a != "--keep" for a in sys.argv[1:]):
        raise SystemExit(__doc__)
    main(sys.argv[1:])
