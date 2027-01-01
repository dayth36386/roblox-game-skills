#!/bin/zsh
# pics.sh OUT.jpg COLS WIDTH [Edit|Client] ex,ey,ez,lx,ly,lz ... : pictures from Studio on one sheet
cd "$(dirname "$0")/.."
out=$1; cols=$2; w=$3; shift 3
T=${TMPDIR:-/tmp}/pics$$; mkdir -p $T
F=(${(f)"$(python3 tools/shots.py $T/p.jpg "$@")"})
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/sheet.py -- $out $cols $w $F >/dev/null 2>&1
ls $out
