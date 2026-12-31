"""Search Roblox's public sound library (Pro Sound Effects, usable in any experience, nothing to upload).
python3 find_sounds.py "thunder crack" "deep impact" ...   ->  id, name, seconds, description
"""
import json
import subprocess
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

BASE = "https://apis.roblox.com/toolbox-service/v1/"
LIBRARY = "&creatorTargetId=7462895450&creatorType=1"


def get(url):  # curl: Python's own certificates are often missing on a Mac
    run = subprocess.run(["curl", "-sf", "--retry", "2", "--max-time", "20", url], capture_output=True, text=True)
    return json.loads(run.stdout or '{"data": []}')


def find(word, count=9):
    found = get(f"{BASE}marketplace/3?limit={count}&keyword={urllib.parse.quote(word)}{LIBRARY}")
    ids = ",".join(str(x["id"]) for x in found["data"])
    return word, get(f"{BASE}items/details?assetIds={ids}")["data"] if ids else []


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        for word, rows in pool.map(find, sys.argv[1:]):
            print("##", word)
            for row in rows:
                a = row["asset"]
                print(a["id"], "|", a["name"][:48], "|", a.get("duration"), "|", (a.get("description") or "")[:90].replace("\n", " "))
