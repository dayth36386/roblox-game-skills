"""draw.py: has Codex paint a picture (its own image tool, no Meshy, no other account) and waits for the file.

    python3 draw.py OUT.png PROMPT.txt [PICTURE ...]        the pictures are shown to it: a style to match, or a clay render to paint over

    python3 draw.py over OUT/paint/NAME.json WHAT.txt [CONCEPT.png ...]
        paints over every clay portrait of paintover.portrait() that has no painting yet. WHAT.txt: what it is; after the word DETAIL: the small things to paint

Several can run at once (three is plenty). If Codex has used up its limit this says LIMIT and stops: wait, never buy more.
Runs on any python 3; no packages."""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor


def draw(out, prompt, pictures=(), effort="low", minutes=12):
    out = os.path.abspath(os.path.expanduser(out))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    was = os.path.getmtime(out) if os.path.exists(out) else 0
    text = (f"Use your image generation tool to paint ONE picture and save it as {out} (PNG, no transparency).\n{prompt}\n"
            "Paint everything in one single picture with your image tool. Do not build it with a script: if something is off, paint it again, at most twice. "
            "Only sips may be used to convert or resize it. Look at the saved file at the end. Create only that one file and change nothing else.")
    cmd = ["codex", "exec", "--ignore-user-config", "--skip-git-repo-check", "-c", f'model_reasoning_effort="{effort}"', "-s", "workspace-write", "-C", os.path.dirname(out)]
    for p in pictures:
        cmd += ["-i", os.path.abspath(os.path.expanduser(p))]
    env = dict(os.environ, PATH="/opt/homebrew/bin:/usr/local/bin:" + os.environ.get("PATH", ""))
    t = time.time()
    try:
        r = subprocess.run(cmd + ["-"], input=text, capture_output=True, text=True, timeout=minutes * 60, env=env)
        log = r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        log = f"no answer in {minutes} minutes"
    open(out + ".log", "w").write(log)
    new = os.path.exists(out) and os.path.getmtime(out) > was
    if not new and any(w in log.lower() for w in ("usage limit", "rate limit", "limit reached", "try again at")):
        print("LIMIT: Codex has used up its share. Wait and run this again.", flush=True)
        return None
    print(("painted " if new else "NO PICTURE, read " + out + ".log: ") + out, f"{time.time() - t:.0f} s", flush=True)
    return out if new else None


PLEASE = """Square, 1536 x 1536 pixels. The FIRST attached picture is a plain render of my own 3D sculpt, seen from straight ahead ({side}), in flat working colours. Paint over it: the finished texture painting of exactly this sculpt.
KEEP THE DRAWING: the same outline, the same size, the same place in the picture, every part exactly where it is now, nothing added outside the outline, nothing moved, turned or left out; same flat light grey background. The painting is projected back onto the sculpt, so anything that shifts lands in the wrong place.
WHAT IT IS: {what}
PAINT every surface richly and finely, as in a high-end anime fantasy RPG: hand-painted materials with real small detail - {detail} - deep clean colour in the grooves, lighter worn edges, small changes of hue inside every material, full contrast. Keep the local colours of the render, but make them rich and saturated, never chalky or pale.
LIGHT: soft even light from everywhere, only a gentle darkening in the deep places. No cast shadow, no strong light from one side, no glow, no outline drawn round the figure, no text.{more}"""


def paintings(faces, what, detail="wood grain and knots, single hairs, cracks and chips in stone, scratches on metal, veins in leaves", refs=(), more="", order=None, together=3):
    """has Codex paint over every portrait that has no painting yet. The first one is shown to it again with the later ones, so that all sides agree"""
    todo = [s for s in (order or faces) if not os.path.exists(faces[s]["done"])]
    have = [s for s in faces if s not in todo]

    def one(s, shown):
        f = faces[s]
        extra = more + (f"\nThe other attached pictures show what it should look like when it is finished (design, colours, richness)" + (" and the side that is painted already: match its colours and materials exactly." if shown else ".") if refs or shown else "")
        return draw(f["done"], PLEASE.format(side=s, what=what, detail=detail, more=extra), [f["path"], *refs, *shown])
    if todo and not have:
        if one(todo[0], []) is None:
            raise SystemExit("no painting yet: " + todo[0])
        have, todo = [todo[0]], todo[1:]
    if todo:
        with ThreadPoolExecutor(together) as pool:
            got = list(pool.map(lambda s: one(s, [faces[have[0]]["done"]]), todo))
        if None in got:
            print("WARNING: not painted:", [s for s, g in zip(todo, got) if g is None])
    return [s for s in faces if os.path.exists(faces[s]["done"])]


if __name__ == "__main__":
    if sys.argv[1] == "over":
        what, _, detail = open(sys.argv[3]).read().partition("DETAIL:")
        faces = json.load(open(sys.argv[2]))
        sys.exit(0 if len(paintings(faces, what.strip(), *([detail.strip()] if detail else []), refs=sys.argv[4:])) == len(faces) else 1)
    sys.exit(0 if draw(sys.argv[1], open(sys.argv[2]).read(), sys.argv[3:]) else 1)
