"""Finds the project the other tools work on: the nearest game.json above the folder one stands in (or GAME=path/to/game.json).

    {
      "place": "123456789",                      game.PlaceId, or a word from the window's name while the place is not on Roblox yet
      "scripts": {                               folder on disk -> where its scripts live in the place
        "src/shared": "ReplicatedStorage/Shared",
        "src/server": "ServerScriptService/Server",
        "src/client": "StarterPlayer/StarterPlayerScripts/Client"
      },
      "ready": "return game.Players.LocalPlayer.Character ~= nil"      optional: Luau on the client, true once one can play
    }

python3 project.py new PLACE   writes such a file and the three folders into the folder one stands in."""
import json, os, sys

EMPTY = {"place": "", "scripts": {"src/shared": "ReplicatedStorage/Shared", "src/server": "ServerScriptService/Server", "src/client": "StarterPlayer/StarterPlayerScripts/Client"},
         "ready": "return game.Players.LocalPlayer.Character ~= nil"}


def find():
    """(folder of the project, what game.json says)"""
    path = os.environ.get("GAME")
    if not path:
        d = os.getcwd()
        while not os.path.exists(os.path.join(d, "game.json")):
            if os.path.dirname(d) == d:
                raise SystemExit("no game.json here or above. Make one: python3 project.py new PLACEID")
            d = os.path.dirname(d)
        path = os.path.join(d, "game.json")
    said = {**EMPTY, **json.load(open(path, encoding="utf-8"))}
    said["place"] = os.environ.get("PLACE") or str(said["place"])
    return os.path.dirname(os.path.abspath(path)), said


KINDS = {".server.luau": "Script", ".client.luau": "LocalScript", ".luau": "ModuleScript"}


def scripts(root, said):
    """every script on disk: (file, place it lives in, name, class)"""
    for folder, where in said["scripts"].items():
        top = os.path.join(root, folder)
        for at, dirs, files in os.walk(top):
            dirs.sort()
            under = os.path.relpath(at, top).replace(os.sep, "/")
            for f in sorted(files):
                end = next((k for k in KINDS if f.endswith(k)), None)
                if end:
                    yield os.path.join(at, f), where + ("" if under == "." else "/" + under), f[:-len(end)], KINDS[end]


if __name__ == "__main__":
    if sys.argv[1:2] != ["new"]:
        raise SystemExit(__doc__)
    if os.path.exists("game.json"):
        raise SystemExit("game.json is here already")
    json.dump({**EMPTY, "place": sys.argv[2] if len(sys.argv) > 2 else ""}, open("game.json", "w", encoding="utf-8"), indent=2)
    for d in EMPTY["scripts"]:
        os.makedirs(d, exist_ok=True)
    print("made game.json and", ", ".join(EMPTY["scripts"]))
