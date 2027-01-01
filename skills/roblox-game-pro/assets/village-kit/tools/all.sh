#!/bin/zsh
# all.sh : from nothing to the village in the open EMPTY place (called Place1, not published). Every step can also be run alone.
set -e
cd "$(dirname "$0")/.."
mkdir -p out/kit
PY=$(ls -d /Applications/Blender.app/Contents/Resources/*/python/bin/python3.* | grep -v config | head -1)
[ -f out/paint/Plaster.png ] || $PY blender/paint.py out                      # surfaces painted by code, about 20 seconds
[ -f out/Sheet.kit ] || $PY blender/sheet.py                                  # the one picture sheet of all pieces
[ -f out/kit.blend ] || tools/make.sh out/pieces.jpg 10 300 front              # all pieces, and a picture of them
python3 village/houses.py                                                      # the houses alone -> out/houses.json
python3 village/plan.py                                                        # the village -> out/village.json
python3 village/check.py                                                       # nothing in one another, no door blocked
LAND=1 RES=1500x1500 LENS=100 COLS=1 tools/view.sh out/village.json out/plan.jpg 0.1,-41,1500,0,-40,0   # look at the plan first
python3 tools/push.py src
python3 tools/push.py kit all
python3 village/ground.py
python3 village/world.py out/village.json
python3 tools/push.py run tools/setup.luau
echo "done: python3 tools/playtest.py tests/look.py tests/walk.py"
