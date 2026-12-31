"""Writes the scripts on disk into the place that is open in Studio. The files are the truth: they can be searched, compared and kept in git.

    python3 push.py              all folders of game.json
    python3 push.py client Shop  only files whose path holds one of these words
    python3 push.py --dry        only checks; nothing is written

It looks first and writes after: names nobody declared (luacheck.py), then every file through Studio's own compiler. One bad file and
nothing at all is written, because half a push leaves a game that does not start. It also refuses while somebody plays: what is written
during a playtest is lost when it stops. The place is not saved and not published by this; that stays with its owner."""
import sys
import luacheck
from project import find, scripts
from studio import Studio


def lua(text):
    """a Luau long string that holds this text, whatever is in it"""
    n = 0
    while "]" + "=" * n + "]" in text or text.endswith("]" + "=" * n):
        n += 1
    return "[" + "=" * n + "[\n" + text + "]" + "=" * n + "]"


LOOK = '''local at=game for w in string.gmatch("%s","[^/]+") do at=at and at:FindFirstChild(w) end
local o=at and at:FindFirstChild("%s") local text=%s
if o and o.ClassName=="%s" and o.Source==text then return "same" end
local f,why=loadstring(text) return if f then "new" else "BAD "..tostring(why)'''
WRITE = '''local at=game for w in string.gmatch("%s","[^/]+") do local n=at:FindFirstChild(w) if not n then n=Instance.new("Folder") n.Name=w n.Parent=at end at=n end
local o=at:FindFirstChild("%s") if o and o.ClassName~="%s" then
	if not o:IsA("LuaSourceContainer") then return "BAD there is a "..o.ClassName.." of that name already" end
	local n=Instance.new("%s") for _,c in o:GetChildren() do c.Parent=n end o:Destroy() n.Name="%s" n.Parent=at o=n
end
if not o then o=Instance.new("%s") o.Name="%s" o.Parent=at end o.Source=%s return "ok"'''


def playing(s):
    return "Edit" not in s.text(s.call("get_studio_state")).split("\n")[0]


def main(args):
    odd = [a for a in args if a.startswith("-") and a != "--dry"]
    if odd:  # also --help: a word this tool does not know must never end in writing
        raise SystemExit(__doc__)
    dry, words = "--dry" in args, args and [a for a in args if a != "--dry"]
    root, said = find()
    todo = [q for q in scripts(root, said) if not words or any(w in q[0][len(root):] for w in words)]
    if not todo:
        raise SystemExit("no scripts found; look at \"scripts\" in game.json")
    bad = [line for q in todo for line in luacheck.look(q[0])]
    if bad:
        raise SystemExit("\n".join(bad) + "\nnothing was written")
    with Studio(said["place"] or None) as s:
        if playing(s):
            raise SystemExit("somebody is playing in Studio: nothing was written")
        new, faults = [], []
        for f, where, name, kind in todo:
            text = open(f, encoding="utf-8").read()
            got = s.run(LOOK % (where, name, lua(text), kind)).strip()
            if got.startswith("BAD"):
                faults.append(f"{f[len(root) + 1:]}: {got[4:]}")
            elif got != "same":
                new.append((f, where, name, kind, text))
        if faults:
            raise SystemExit("\n".join(faults) + "\nnothing was written")
        for f, where, name, kind, text in new:
            got = "would write" if dry else s.run(WRITE % (where, name, kind, kind, name, kind, name, lua(text))).strip()
            print(got if dry else "wrote" if got == "ok" else got, f"{where}/{name}", flush=True)
        print(f"{len(new)} changed, {len(todo) - len(new)} the same")


if __name__ == "__main__":
    main(sys.argv[1:])
