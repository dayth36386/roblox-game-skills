"""Looks through the open map for what players find first: things that hang in the air, sink into the ground or stand in one another, walls
one walks through, seats that look at a wall, parts that fall when the game starts. Works on any place, only reads.

    python3 audit_place.py                         the whole workspace, as it stands in Edit
    python3 audit_place.py --box X Z R             only within R studs of a spot (or --box X Z R YLOW YHIGH for one storey or a cave)
    python3 audit_place.py --client                in a running playtest, as the player's machine sees it (models that scripts load)
    python3 audit_place.py --reach X Y Z           also: can one walk from here to every seat and prompt?
    --skip Far,Effects                             leave out whatever has one of these words in its full name (copies for far away, effects)
    --most N  lines for each kind (20)             --json FILE  everything

It judges boxes, not taste. A line may be right as it is (a hanging lamp, a bush in a wall): read the list, look at a picture of each kind,
fix, run it again. What it cannot see is in references/qa.md: holes in a floor, backs of faces, crooked models, broken far versions."""
import json, os, re, sys
from project import find
from studio import Studio

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "audit.luau"), encoding="utf-8").read()


def number(args, flag, n):
    i = args.index(flag)
    out = []
    for a in args[i + 1:i + 1 + n]:
        if not re.fullmatch(r"-?[\d.]+", a):
            break
        out.append(float(a))
    return out


def main(args):
    model = "Client" if "--client" in args else "Edit"
    opts = "{}"
    lo = hi = "nil"
    if "--box" in args:
        q = number(args, "--box", 5)
        x, z, r = q[:3]
        y0, y1 = q[3:5] if len(q) == 5 else (-1e5, 1e5)
        lo, hi = f"Vector3.new({x - r},{y0},{z - r})", f"Vector3.new({x + r},{y1},{z + r})"
        opts = "{lo=%s,hi=%s}" % (lo, hi)
    if "--skip" in args:
        words = ",".join(json.dumps(w) for w in args[args.index("--skip") + 1].split(","))
        opts = "{" + (f"lo={lo},hi={hi}," if lo != "nil" else "") + "skip={" + words + "}}"
    most = int(number(args, "--most", 1)[0]) if "--most" in args else 20
    _, said = find()
    with Studio(said["place"] or None) as s:
        n = s.run(f"local A=(function() {SRC} end)() _G.AuditPlace=A _G.AuditRun=A.begin({opts}) return #_G.AuditRun.list", model).strip()
        print(n, "things", flush=True)
        while s.run("return tostring(_G.AuditPlace.step(_G.AuditRun,12))", model).strip() != "true":
            print("  ...", s.run("return _G.AuditRun.at", model).strip(), flush=True)
        # the answer of one call may only be so long, so a long one is fetched in pieces
        size = int(s.run("_G.AuditText=_G.AuditPlace.report(_G.AuditRun) return utf8.len(_G.AuditText) and #_G.AuditText or #_G.AuditText", model))
        text = b"".join(bytes.fromhex(s.run(f'return (string.gsub(string.sub(_G.AuditText,{i + 1},{i + 40000}),".",function(c) return string.format("%02x",string.byte(c)) end))', model).strip()) for i in range(0, size, 40000))
        got = json.loads(text.decode("utf-8", "replace"))
        if not isinstance(got["found"], dict):
            got["found"] = {}
        if "--reach" in args:
            x, y, z = number(args, "--reach", 3)
            at, far = 1, []
            while at:
                r = json.loads(s.run(f"local n,o=_G.AuditPlace.reach(Vector3.new({x},{y},{z}),{lo},{hi},12,{at}) return game.HttpService:JSONEncode({{n=n,o=o}})", model))
                at, far = int(r["n"]), far + list(r["o"])
            if far:
                got["found"]["cannot be reached"] = far
        s.run("_G.AuditPlace,_G.AuditRun,_G.AuditText=nil,nil,nil return 1", model)
    for kind, rows in sorted(got["found"].items(), key=lambda q: -len(q[1])):
        print(f"\n{kind}: {len(rows)}")
        print("\n".join("  " + r for r in rows[:most]) + (f"\n  ... and {len(rows) - most} more" if len(rows) > most else ""))
    q = got["sum"]
    print(f"\nparts {q['parts']}, meshes {q['meshes']}, cast a shadow {q['shadows']}, lights {q['lights']}, seats {q['seats']}, meshes with the dearest collision {q['fine']}")
    if "--json" in args:
        json.dump(got, open(args[args.index("--json") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    sys.exit(1 if got["found"] else 0)


if __name__ == "__main__":
    if "-h" in sys.argv or "--help" in sys.argv:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
