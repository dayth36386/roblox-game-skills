#!/bin/zsh
cd "$(dirname "$0")/.."
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P blender/view.py -- "$@" 2>&1 | grep -v "Saved:\|^$\|^Blender\|Read \|quit" | tail -20
