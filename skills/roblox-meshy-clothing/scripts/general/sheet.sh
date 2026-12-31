o=$1; shift; for f in "$@"; do [ -f $f ] || { echo missing $f; exit 0; }; done; swift sheet.swift $o "$@"
