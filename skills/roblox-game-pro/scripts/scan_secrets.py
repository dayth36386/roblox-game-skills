"""Before anything goes to GitHub: keys, passwords, connection strings, home folders, mail addresses. Prints where, never the value itself.

    python3 scan_secrets.py [FOLDER] [--word NAME ...]     --word: more that must not be in it (a real name, a place id)

In a git repository it looks at what git would send, and says when a .env is among it. What is found in an old commit stays in the
history when the file is changed: then the key has to be replaced where it came from."""
import argparse, os, re, subprocess, sys

SIGNS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "Roblox cookie": r"_\|WARNING:-DO-NOT-SHARE",
    "GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_\w{30,})",
    "API key": r"\b(?:sk|msy|rk|pk)[-_](?:live|test|ant|proj)?[-_]?[A-Za-z0-9]{24,}",
    "AWS key": r"\bAKIA[0-9A-Z]{16}\b",
    "Google key": r"\bAIza[0-9A-Za-z_-]{35}",
    "connection string with a password": r"\b[a-z][a-z0-9+]*://[^\s:/@\"'<>{}$]+:(?!\*|<|\$|\{|password@|pass@)[^\s@\"'<>{}$]+@",
    "Discord webhook": r"discord(?:app)?\.com/api/webhooks/\d+/[\w-]{20,}",
    "signed link": r"[?&](?:X-Amz-Signature|Signature|sig)=[A-Za-z0-9%+/=]{16,}",
    "value of a secret": r"(?i)\b(?:api[_-]?key|secret|password|passwd|token)\b[\"']?\s*[:=]\s*[\"'][^\"'\s$<{]{12,}[\"']",
    "home folder": r"(?:/Users/|/home/|C:\\Users\\)(?!you|me|name|user|USER|\$|<|\.\.\.)[\w.-]+",
    "mail address": r"\b[\w.+-]+@(?!example\.|users\.noreply\.|noreply\.|anthropic\.com)[\w-]{2,}\.(?:com|net|org|io|co|th|me|dev)\b",
}
SKIP = {".git", "node_modules", "__pycache__", ".next", "dist", "build"}


def files(top):
    r = subprocess.run(["git", "-C", top, "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True)
    if r.returncode == 0:
        return [os.path.join(top, p) for p in r.stdout.decode().split("\0") if p]
    return [os.path.join(d, f) for d, ds, fs in os.walk(top) if not ds.__setitem__(slice(None), [x for x in ds if x not in SKIP]) for f in fs]


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder", nargs="?", default=".")
    a.add_argument("--word", action="append", default=[])
    q = a.parse_args()
    signs = {k: re.compile(v) for k, v in SIGNS.items()}
    signs.update({"word " + str(i + 1): re.compile(re.escape(w), re.I) for i, w in enumerate(q.word)})
    found, looked = 0, 0
    for path in files(q.folder):
        if not os.path.isfile(path):
            continue
        name, short = os.path.basename(path), os.path.relpath(path, q.folder)
        if re.fullmatch(r"\.env(\.(?!example|sample|template).*)?|credentials\.json|id_(rsa|ed25519)|.*\.(pem|p12|keystore)", name):
            print(f"{short}  is a file that holds secrets")
            found += 1
        raw = open(path, "rb").read(4_000_000)
        looked += 1
        if b"\0" in raw[:4096]:
            continue
        for i, line in enumerate(raw.decode("utf-8", "replace").split("\n"), 1):
            for what, sign in signs.items():
                if sign.search(line) and "scan: fine" not in line:
                    print(f"{short}:{i}  {what}")
                    found += 1
    print(f"{looked} files, {found} findings")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
