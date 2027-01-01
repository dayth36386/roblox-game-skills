#!/bin/sh
# start.sh NEWFOLDER : a village of its own to build on. Copies this example and the tools it needs out of the skills beside it.
set -eu
[ $# = 1 ] || { sed -n '2p' "$0"; exit 1; }
[ ! -e "$1" ] || { echo "$1 is there already: nothing was changed"; exit 1; }
here=$(cd "$(dirname "$0")" && pwd); game=$(cd "$here/../.." && pwd); skills=$(dirname "$game")
for f in "$skills/roblox-sculpt-pro/scripts/sculpt.py" "$skills/roblox-vfx-pro/scripts/pil_lite.py"; do
	[ -f "$f" ] || { echo "missing: $f (install the skill it belongs to)"; exit 1; }
done
mkdir -p "$1/out/kit"
for d in blender village studio src tools tests game.json README.md; do cp -R "$here/$d" "$1/"; done
cp "$skills/roblox-sculpt-pro/scripts/sculpt.py" "$skills/roblox-vfx-pro/scripts/pil_lite.py" "$1/blender/"
for f in studio.py project.py playtest.py audit_place.py audit.luau; do cp "$game/scripts/$f" "$1/tools/"; done
printf 'out/\nshots/\n__pycache__/\n' > "$1/.gitignore"
echo "ready: open an empty place in Studio, then $1/tools/all.sh"
