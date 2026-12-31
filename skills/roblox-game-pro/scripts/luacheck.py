"""Names a Luau file uses but nobody declared (a forgotten require, a helper of another file), or uses above the line that declares them.
Luau only says so when the line runs, often on a screen nobody looked at; this reads a whole game in a second.

    python3 luacheck.py              every script of game.json
    python3 luacheck.py FILE...      only these

It is rough on purpose and knows no types. A name that is right but new to it goes into KNOWN."""
import re, sys
KNOWN = set("""and break do else elseif end false for function if in local nil not or repeat return then true until while continue type export self
game workspace script math string table task os utf8 bit32 buffer coroutine debug typeof tostring tonumber print warn error assert pcall xpcall select next pairs ipairs unpack
UserSettings Bone require setmetatable getmetatable rawget rawset rawequal rawlen newproxy tick time wait spawn delay _G shared vector loadstring plugin settings elapsedTime
Enum Instance Vector3 Vector2 CFrame Color3 UDim2 UDim Ray Region3 TweenInfo NumberRange NumberSequence NumberSequenceKeypoint ColorSequence ColorSequenceKeypoint BrickColor
Random RaycastParams OverlapParams PhysicalProperties Font DateTime Rect Axes Faces PathWaypoint SharedTable Vector3int16 BasePart Content Part Player Highlight PointLight InputObject Model MeshPart Folder ScreenGui Frame TextLabel TextButton TextBox ImageLabel ImageButton ScrollingFrame GuiObject GuiButton BillboardGui RemoteEvent RemoteFunction Humanoid Camera Sound SoundGroup Terrain Attachment Beam ParticleEmitter WeldConstraint ProximityPrompt RBXScriptConnection EnumItem UIStroke UIGradient UIScale UICorner TextChannel TextSource TextChatMessage UnreliableRemoteEvent Motor6D HumanoidDescription SurfaceAppearance ViewportFrame WorldModel CanvasGroup ValueBase Decal Tool Animation AnimationTrack buffer thread any string number boolean thread never unknown _""".split())
TOK = re.compile(r'--\[(=*)\[.*?\]\1\]|--[^\n]*|\[(=*)\[.*?\]\2\]|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|`(?:\\.|[^`\\])*`|0[xX][\da-fA-F_]+|\d[\w.]*|[A-Za-z_]\w*|\.\.\.|\.\.|::|->|[-+*/%^#<>=~(){}\[\];:,.|&?@!]', re.S)


def look(path):
    """a line for each name that is not known"""
    s = open(path, encoding="utf-8").read()
    t = [(m.group(), m.start()) for m in TOK.finditer(s) if not m.group().startswith("--")]
    said, first, kinds, out = set(), {}, set(), []

    def word(i):
        return 0 <= i < len(t) and re.match(r"[A-Za-z_]\w*$", t[i][0]) is not None

    def say(j):
        said.add(t[j][0])
        first.setdefault(t[j][0], t[j][1])

    for i, (w, _) in enumerate(t):
        if w in ("local", "for", "const"):
            j = i + 1
            if word(j) and t[j][0] == "function":
                say(j + 1)
                continue
            deep = 0
            while j < len(t) and not (deep == 0 and t[j][0] in ("=", "in", "do", ";") or t[j][0] in ("local", "return", "end", "then")):
                if t[j][0] in "({[": deep += 1
                elif t[j][0] in ")}]": deep -= 1
                elif word(j) and deep == 0: say(j)
                j += 1
        elif w == "function":
            j = i + 1
            while j < len(t) and t[j][0] != "(": j += 1
            deep, j = 1, j + 1
            while j < len(t) and deep:
                if t[j][0] == "(": deep += 1
                elif t[j][0] == ")": deep -= 1
                elif word(j): say(j)
                j += 1
        elif w == "type" and word(i + 1):
            said.add(t[i + 1][0])
            kinds.add(t[i + 1][0])
    kinds |= {x for q in re.findall(r"function[\w.: ]*<([\w, ]+)>", s) for x in re.split(r"[ ,]+", q)}  # function f<T>
    for i, (w, at) in enumerate(t):
        early = w in first and at < first[w] and w not in kinds and not (0 < i < len(t) - 1 and t[i - 1][0] in ("(", ",") and t[i + 1][0] == ":")
        if not word(i) or w in KNOWN or w in said and not early: continue
        if i and t[i - 1][0] in (".", ":", "::", "->", "|", "?"): continue
        if i + 1 < len(t) and (t[i + 1][0] == "=" and i and t[i - 1][0] in ("{", ",", ";") or t[i + 1][0] == ":" and i and t[i - 1][0] in ("{", ",")): continue
        out.append("%s:%d  %s%s" % (path, s.count("\n", 0, at) + 1, w, "  (declared further down)" if early else ""))
    return out


if __name__ == "__main__":
    files = sys.argv[1:]
    if any(a.startswith("-") for a in files):
        raise SystemExit(__doc__)
    if not files:
        from project import find, scripts
        files = [q[0] for q in scripts(*find())]
    bad = [line for f in files for line in look(f)]
    print("\n".join(bad) if bad else f"{len(files)} files, every name is declared")
    sys.exit(1 if bad else 0)
