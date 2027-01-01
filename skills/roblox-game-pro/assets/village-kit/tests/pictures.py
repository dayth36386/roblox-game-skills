"""pictures.py : the pictures to show, by day, at dusk and by night. Places are in the axes of the plan (x right, y to the back, z up)"""
ok("meshes made again", until("return tostring(game.Players.LocalPlayer:GetAttribute('Ready'))", 15))
client("""local p=game.Players.LocalPlayer p.PlayerGui.Village.Enabled=false
for _,d in p.Character:GetDescendants() do if d:IsA("BasePart") or d:IsA("Decal") then d.LocalTransparencyModifier=1 end end
p.Character.HumanoidRootPart.Anchored=true p.Character:PivotTo(CFrame.new(-8,-40,139)) return 1""")
V = lambda *q: ([-q[0], q[2], q[1]], [-q[3], q[5], q[4]])
def hour(h):
    client('game.Players.LocalPlayer:SetAttribute("Hour",%g) return 1' % h)
    time.sleep(1)
def look(name, *q):
    """the body of the player stands (unseen) where the picture is taken from: far rooms are not drawn, and the camera cannot be moved for longer than one call"""
    client("game.Players.LocalPlayer.Character:PivotTo(CFrame.new(%g,%g,%g)) task.wait(.8) return 1" % tuple(V(*q)[0]))
    shot(name, *V(*q))
DAY = dict(above=(62, -235, 74, -4, -30, 6), square=(10, -60, 7, -4, 40, 15), bridge=(40, -128, 5, -40, -78, 13), lane=(8, -140, 6, -36, -176, 9),
           garden=(38, 56, 7, 80, 92, 11), inn=(-65, -14, 7, -86, 12, 4.5), bakery=(56, 30, 6, 76, 12, 5), tower=(76, -146, 8, 108, -190, 34))
for n, q in DAY.items():
    look("p-" + n, *q)
hour(18.0)
look("p-dusk", 44, -100, 6, -60, -92, 10)
hour(20.5)
for n in ("above", "square", "inn"):
    look("p-night-" + n, *DAY[n])
HAS = 'local o={} for _,m in workspace.Village:GetChildren() do if m:FindFirstChild("Near") then table.insert(o,m.Name) end end table.sort(o) return table.concat(o," ")'
near = client(HAS)
ok("the inn has its furniture while somebody stands in it", "Inn" in near, near)
client("game.Players.LocalPlayer.Character:PivotTo(CFrame.new(-125,8,-18)) task.wait(1) return 1")
far = client(HAS)
ok("a far house is without it", "Inn" not in far and "Honey" in far, far)
