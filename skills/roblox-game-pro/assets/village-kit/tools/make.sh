#!/bin/zsh
# tools/make.sh LOOKFILE COLS RES VIEWS NAME... : models pieces and shows them
cd "$(dirname "$0")/.."
LOOK=$1 COLS=$2 RES=$3 VIEWS=$4 /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/make.py -- "${@:5}" 2>&1 | grep -v "Saved:\|^$\|^Blender\|Read prefs\|quit" | tail -40
