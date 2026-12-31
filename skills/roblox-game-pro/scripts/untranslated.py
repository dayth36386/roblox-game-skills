"""Finds texts of the game that a player of another language would see untouched.

    python3 untranslated.py --book locale/en.tsv [--script thai]        what is not in the book yet
    python3 untranslated.py --book locale/en.tsv --add 40               writes the first 40 of them into the book with an empty second column

The book is one line for each text: original, tab, translation. --script names the writing the game was made in (thai, latin, cyrillic, japanese,
korean, chinese, arabic); only strings that hold it are looked at. With latin every string between quotes with a space in it counts.
A text joined from pieces ("got " .. n .. " gold") cannot be translated into a language with another order: make it one text with a gap ("got %d gold")."""
import argparse, os, re, sys
from project import find, scripts

LETTERS = {"thai": "\u0e00-\u0e7f", "latin": "A-Za-z", "cyrillic": "\u0400-\u04ff", "japanese": "\u3040-\u30ff", "korean": "\uac00-\ud7af", "chinese": "\u4e00-\u9fff", "arabic": "\u0600-\u06ff"}


def strings(s):
    """(place, text) of every string in double quotes, comments left out"""
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if s.startswith("--[[", i):
            j = s.find("]]", i)
            i = n if j < 0 else j + 2
        elif s.startswith("--", i):
            j = s.find("\n", i)
            i = n if j < 0 else j
        elif c in "\"'`":
            j = i + 1
            while j < n and s[j] != c and s[j] != "\n":
                j += 2 if s[j] == "\\" else 1
            if c == '"':
                yield i, s[i + 1:j]
            i = j + 1
        else:
            i += 1


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--book", required=True)
    a.add_argument("--script", default="thai", choices=LETTERS)
    a.add_argument("--add", type=int, default=0)
    a.add_argument("--most", type=int, default=40)
    q = a.parse_args()
    root, said = find()
    sign = re.compile("[" + LETTERS[q.script] + "]")
    path = q.book if os.path.isabs(q.book) else os.path.join(root, q.book)
    book = {}
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            p = line.rstrip("\n").split("\t")
            book[p[0]] = p[1] if len(p) > 1 else ""
    seen = {}
    for file, _, _, _ in scripts(root, said):
        s = open(file, encoding="utf-8").read()
        for at, text in strings(s):
            if sign.search(text) and (q.script != "latin" or " " in text.strip()) and not re.search(r"(warn|print|error)\($", s[max(0, at - 6):at]):
                seen.setdefault(text, f"{os.path.relpath(file, root)}:{s.count(chr(10), 0, at) + 1}")
    todo = [(t, at) for t, at in seen.items() if not book.get(t)]
    for t, at in todo[:q.most]:
        print(f"{at}  {t[:90]}")
    print(f"{len(todo)} of {len(seen)} texts have no translation; {sum(1 for t in book if t not in seen)} in the book are no longer used")
    new = [t for t, _ in todo if t not in book][:q.add]
    if new:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "a", encoding="utf-8") as out:
            out.writelines(t + "\t\n" for t in new)
        print(len(new), "written into", path)
    sys.exit(1 if todo else 0)


if __name__ == "__main__":
    main()
