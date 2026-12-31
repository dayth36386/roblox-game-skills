"""Tries the tools and the Luau modules of this skill in the open Studio (Edit). Changes nothing in the place and no data store.

    python3 selftest.py [--place PLACEID or a word of the window's name]

Run it once on a new computer, after a large Studio update, and whenever something in assets/luau was changed."""
import os, sys
from studio import Studio

HERE = os.path.dirname(os.path.abspath(__file__))
LUAU = os.path.join(HERE, "..", "assets", "luau")


def text(*p): return open(os.path.join(*p), encoding="utf-8").read()
def module(name, src): return f"local {name} = (function()\n{src}\nend)()\n"


def main(args):
    place = args[1] if args[:1] == ["--place"] else os.environ.get("PLACE")
    with Studio(place) as s:
        server = "".join(module(n, text(LUAU, n + ".luau").replace("--!strict", "", 1)) for n in ("Store", "Till", "Gate", "Tell", "Guard"))
        got = s.run(server + text(LUAU, "tests", "test_server.luau"), "Edit", 25)
        got += "\n" + s.run(module("Audit", text(HERE, "audit.luau")) + text(LUAU, "tests", "test_audit.luau"), "Edit", 25)
    rows = [r for r in got.splitlines() if r.startswith(("PASS", "FAIL"))]
    bad = [r for r in rows if r.startswith("FAIL")]
    print("\n".join(rows) if rows else got)
    print(f"{len(rows) - len(bad)} passed, {len(bad)} failed")
    sys.exit(1 if bad or not rows else 0)


if __name__ == "__main__":
    if "-h" in sys.argv or "--help" in sys.argv:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
