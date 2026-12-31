"""Shows a finished model in the open Roblox Studio map without uploading anything: it is built from the .peek file that
Studio.pack() writes, lives only in memory, is never saved with the place, and Roblox's own light falls on it.

    python3 preview.py --place 123456 Axe.peek out.jpg [neon] [dark] [x y z]   stands it on x y z, takes 2 pictures
    python3 preview.py --place 123456 clear                               take it away again
neon: as Material Neon shows it. dark: only the light of the map, without the three lamps this script brings along.
Studio must be in Edit mode."""
import base64
import json
import sys
import time

from studio import Studio

BUILD = r'''
local A, H = game:GetService("AssetService"), game:GetService("HttpService")
local head, at, neon = H:JSONDecode([==[%s]==])[%d], Vector3.new(%s), %s
local b, o = _G.PEEK, head.start
local mesh = A:CreateEditableMesh()
if not mesh then return "Studio would not make an EditableMesh: memory for them is full, restart Studio" end
local f, i = buffer.readf32, buffer.readi32
local v, u = table.create(head.points), table.create(head.uvs)
for k = 0, head.points - 1 do local p = o + k * 12 v[k] = mesh:AddVertex(Vector3.new(f(b, p), f(b, p + 4), f(b, p + 8))) end
o += head.points * 12
for k = 0, head.uvs - 1 do local p = o + k * 8 u[k] = mesh:AddUV(Vector2.new(f(b, p), f(b, p + 4))) end
o += head.uvs * 8
local q = o + head.triangles * 12
for k = 0, head.triangles - 1 do
	local p, r = o + k * 12, q + k * 12
	local ok, face = pcall(mesh.AddTriangle, mesh, v[i(b, p)], v[i(b, p + 4)], v[i(b, p + 8)])
	if ok and face then mesh:SetFaceUVs(face, { u[i(b, r)], u[i(b, r + 4)], u[i(b, r + 8)] }) end
end
o = q + head.triangles * 12
local size = Vector2.new(head.picture[1], head.picture[2])
local image, pixels = A:CreateEditableImage({ Size = size }), buffer.create(size.X * size.Y * 4)
buffer.copy(pixels, 0, b, o, size.X * size.Y * 4)
image:WritePixelsBuffer(Vector2.zero, size, pixels)
local part = A:CreateMeshPartAsync(Content.fromObject(mesh))
part.TextureContent = Content.fromObject(image)
part.Name, part.Anchored, part.CanCollide = head.name, true, false
part.Material = neon and Enum.Material.Neon or Enum.Material.SmoothPlastic
local box = workspace:FindFirstChild("SculptPreview") or Instance.new("Folder")
box.Name, box.Archivable, box.Parent = "SculptPreview", false, workspace
local c = head.centre
part.CFrame = CFrame.new(at + Vector3.new(c[1], c[2] - head.floor, c[3]))
part.Parent = box
return H:JSONEncode({ part.Size.X, part.Size.Y, part.Size.Z })
'''
LAMPS = """local box, at, r = workspace.SculptPreview, Vector3.new(%s), %s
for _, l in { { Vector3.new(-1.1, 1.5, -1.5), 1.7, Color3.new(1, .96, .88) }, { Vector3.new(1.4, .7, .6), .8, Color3.new(.75, .85, 1) }, { Vector3.new(-.6, .9, 1.5), 1, Color3.new(1, .95, .9) } } do
	local p = Instance.new("Part") p.Name, p.Transparency, p.Anchored, p.CanCollide, p.Size = "Lamp", 1, true, false, Vector3.one * .1
	p.CFrame = CFrame.lookAt(at + l[1] * r, at) local s = Instance.new("SpotLight") s.Range, s.Angle, s.Brightness, s.Color = 60, 70, l[2], l[3] s.Parent = p p.Parent = box
end return 1"""
CLEAR = '_G.PEEK=nil local b=workspace:FindFirstChild("SculptPreview") if b then b:Destroy() return "taken away" end return "nothing there"'


def main():
    a = sys.argv[1:]
    place = None
    if "--place" in a:
        k = a.index("--place")
        place = a[k + 1]
        del a[k:k + 2]
    with Studio(place) as s:
        if a[0] == "clear":
            return print(s.run(CLEAR, "Edit"))
        neon = "neon" in a
        a = [x for x in a if x not in ("neon", "dark")]
        at = [float(x) for x in a[2:5]] or [0.0, 0.0, 0.0]
        raw = open(a[0], "rb").read()
        cut = raw.index(b"\n")
        head, body = json.loads(raw[:cut]), raw[cut + 1:]
        s.run(CLEAR, "Edit")
        s.run(f"_G.PEEK=buffer.create({len(body)}) return 1", "Edit")
        step = 360000                                     # a multiple of 3, so the pieces join without padding
        for k in range(0, len(body), step):
            text = base64.b64encode(body[k:k + step]).decode()
            s.run(f'local d=game:GetService("EncodingService"):Base64Decode(buffer.fromstring("{text}")) buffer.copy(_G.PEEK,{k},d) return 1', "Edit")
        size = head[0]["whole"]
        for n in range(len(head)):
            out = s.run(BUILD % (json.dumps(head), n + 1, ",".join(map(str, at)), str(neon).lower()), "Edit")
            print(head[n]["name"], out)
        far = max(size[1] * .82, max(size[0], size[2]) * .50) + .62 * max(min(size[0], size[2]), .4)
        mid = (at[0], at[1] + size[1] / 2, at[2])
        if "dark" not in sys.argv:                         # lamps of its own, so a night map does not hide the model; Lighting is left alone
            s.run(LAMPS % (",".join(map(str, mid)), max(size)), "Edit")
            time.sleep(1.2)                               # Studio lights the scene a moment later
        stem, dot, end = a[1].rpartition(".")
        for tag, way in (("front", (-.62, .22, -1)), ("back", (.75, .25, .9))):
            s.shot(f"{stem}_{tag}.{end}", "Edit", [m + w * far / sum(q * q for q in way) ** .5 for m, w in zip(mid, way)], list(mid))
        print("pictures:", f"{stem}_front.{end}", f"{stem}_back.{end}")


if __name__ == "__main__":
    main()
