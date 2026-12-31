#!/bin/sh
# Copies the skills of this repo to where Claude Code and Codex look for them.
#   ./install.sh                     into ~/.claude/skills, and ~/.codex/skills when Codex is there
#   ./install.sh --to DIR            into another folder, for example my-game/.claude/skills
#   ./install.sh --force             also replaces a skill that is there and differs; the old one is kept beside the folder as skills-old-DATE
# A skill that is there already and differs is left alone without --force: it may hold lessons this repo does not have yet.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
force=no; to=""
while [ $# -gt 0 ]; do
	case "$1" in
		--force) force=yes ;;
		--to) shift; to=$1 ;;
		*) sed -n '2,6p' "$0"; exit 1 ;;
	esac
	shift
done
put() {
	mkdir -p "$1"
	for s in "$here"/skills/*/; do
		name=$(basename "$s")
		if [ -e "$1/$name" ]; then
			if diff -rq -x __pycache__ -x .DS_Store -x Combined_Templates.zip "$s" "$1/$name" >/dev/null 2>&1; then echo "same     $1/$name"; continue; fi
			if [ "$force" = no ]; then echo "SKIPPED  $1/$name is there and differs (--force replaces it)"; continue; fi
			old="$(dirname "$1")/skills-old-$(date +%Y%m%d-%H%M%S)"
			mkdir -p "$old"; mv "$1/$name" "$old/"; echo "kept     $old/$name"
			cp -R "$s" "$1/$name"
			# Roblox's own template is not in this repo: take it over from the copy that was there
			if [ -f "$old/$name/assets/Combined_Templates.zip" ]; then cp "$old/$name/assets/Combined_Templates.zip" "$1/$name/assets/"; fi
		else cp -R "$s" "$1/$name"; fi
		echo "put      $1/$name"
	done
}
if [ -n "$to" ]; then put "$to"; else
	put "$HOME/.claude/skills"
	if [ -d "$HOME/.codex" ]; then put "$HOME/.codex/skills"; fi
fi
