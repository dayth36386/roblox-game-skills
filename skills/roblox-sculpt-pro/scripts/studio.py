"""Command line for the MCP server that ships with Roblox Studio. Use it when your own session does not list
execute_luau or screen_capture; it talks to the same server, so Studio's own permissions still apply.

    python3 studio.py list
    python3 studio.py --place 123456 run file.luau [Edit|Client|Server]
    python3 studio.py --place 123456 shot out.jpg [Edit|Client] [camX camY camZ lookX lookY lookZ]
    python3 studio.py --place 123456 state
    python3 studio.py --place 123456 play | stop
    python3 studio.py --place 123456 console

--place is game.PlaceId, or a word from the window's name for an unsaved place. It may be left out only while one
window is open: with several, guessing would change the wrong map. STUDIO_MCP overrides the path of the server.
From Python: with Studio(place) as s: s.run(code, "Edit"); s.shot(path, "Edit", camera, look)
"""
import base64
import glob
import json
import os
import queue
import subprocess
import sys
import threading
import time


def server_path():
    spots = [os.environ.get("STUDIO_MCP", ""), "/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"]
    spots += sorted(glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Roblox\Versions\*\StudioMCP.exe")), key=os.path.getmtime, reverse=True)
    for p in spots:
        if p and os.path.isfile(p):
            return p
    raise SystemExit("StudioMCP not found. Install or update Roblox Studio, or set STUDIO_MCP to its path.")


class Studio:
    def __init__(self, place=None):
        self.p = subprocess.Popen([server_path()], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.lines, self.n, self.place, self.id = queue.Queue(), 0, place, None
        threading.Thread(target=lambda: [self.lines.put(x) for x in self.p.stdout], daemon=True).start()
        self._ask("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "local", "version": "1"}})
        self._send({"method": "notifications/initialized"})

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.p.terminate()

    def _send(self, message):
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        self.p.stdin.flush()

    def _ask(self, method, params, wait=60):
        self.n += 1
        self._send({"id": self.n, "method": method, "params": params})
        end = time.time() + wait
        while time.time() < end:
            try:
                d = json.loads(self.lines.get(timeout=max(.01, end - time.time())))
            except queue.Empty:
                break
            if d.get("id") == self.n and "method" not in d:
                if "error" in d:
                    raise RuntimeError(d["error"].get("message", d["error"]))
                return d["result"]
        raise TimeoutError(f"{method} {params.get('name', '')}: no answer in {wait} s")

    def _tool(self, name, args, wait=60):
        r = self._ask("tools/call", {"name": name, "arguments": args}, wait)
        if r.get("isError"):
            raise RuntimeError(self.text(r))
        return r

    @staticmethod
    def text(result):
        return "\n".join(c.get("text", "") for c in result.get("content", []))

    def windows(self):
        """[{id, name, place}]"""
        for _ in range(12):  # Studio needs a moment to answer a new connection
            found = json.loads(self.text(self._tool("list_roblox_studios", {}))).get("studios", [])
            if found:
                break
            time.sleep(.5)
        out = []
        for w in found:
            try:
                r = self.text(self._tool("execute_luau", {"code": 'return game.PlaceId .. "|" .. game.Name', "datamodel_type": "Edit", "studio_id": w["id"]}, 20))
                place, _, name = r.strip().partition("|")
            except (RuntimeError, TimeoutError) as e:
                place, name = "?", str(e)[:60]
            out.append({"id": w["id"], "name": name or w.get("name", ""), "place": place})
        return out

    def _find(self):
        if self.id is None:
            all_ = self.windows()
            want = str(self.place) if self.place else None
            hits = [w for w in all_ if w["place"] == want] or [w for w in all_ if want and want.lower() in w["name"].lower()] if want else all_
            if len(hits) != 1:
                raise SystemExit(f"{len(hits)} matching windows; name one with --place:\n" + "\n".join(f"  {w['place']}  {w['name']}" for w in all_))
            self.id = hits[0]["id"]
        return self.id

    def call(self, name, args=None, wait=60):
        """Any tool of the server, always aimed at the chosen window."""
        return self._tool(name, {"studio_id": self._find(), **(args or {})}, wait)

    def run(self, code, model="Edit", wait=110):
        return self.text(self.call("execute_luau", {"code": code, "datamodel_type": model}, wait))

    def shot(self, path, model="Edit", camera=None, look=None):
        args = {"capture_id": f"shot{int(time.time() * 1000)}", "datamodel_type": model}
        if camera:
            args.update(camera_position=list(camera), look_at_position=list(look))
        r = self.call("screen_capture", args)
        for c in r["content"]:
            if c["type"] == "image":
                with open(path, "wb") as f:
                    f.write(base64.b64decode(c["data"]))
                return path
        raise RuntimeError(self.text(r) or "no picture came back")


def main(argv):
    place = None
    if argv[:1] == ["--place"]:
        place, argv = argv[1], argv[2:]
    if not argv:
        raise SystemExit(__doc__)
    do, rest = argv[0], argv[1:]
    with Studio(place) as s:
        if do == "list":
            print("\n".join(f"{w['place']}  {w['name']}" for w in s.windows()) or "no Studio window is open")
        elif do == "run":
            print(s.run(open(rest[0], encoding="utf-8").read(), *rest[1:2]))
        elif do == "shot":
            spot = [float(x) for x in rest[2:]]
            print(s.shot(rest[0], rest[1] if len(rest) > 1 else "Edit", spot[:3] or None, spot[3:6]))
        elif do in ("play", "stop"):
            print(s.text(s.call("start_stop_play", {"is_start": do == "play"})))
        elif do == "state":
            print(s.text(s.call("get_studio_state")))
        elif do == "console":
            print(s.text(s.call("get_console_output")))
        else:
            raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
