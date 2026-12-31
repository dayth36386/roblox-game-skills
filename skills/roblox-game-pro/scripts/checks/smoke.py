# The least a build has to do: the body stands on something, can walk, and dies and comes back.
down = until('return game.Players.LocalPlayer.Character:FindFirstChildOfClass("Humanoid").FloorMaterial~=Enum.Material.Air', 12)
ok("the player lands on something", down)
at = client('local p=game.Players.LocalPlayer.Character.HumanoidRootPart.Position return string.format("%.1f %.1f %.1f",p.X,p.Y,p.Z)')
x, y, z = map(float, at.split())
ways = [walk([(x + dx, y, z + dz)], 5) for dx, dz in ((12, 0), (-12, 0), (0, 12), (0, -12))]
ok("the player can walk", any(w.startswith("ok") for w in ways), ways[0])
shot("start")
server('local c=game.Players:GetPlayers()[1].Character c:SetAttribute("SmokeOld",true) c:FindFirstChildOfClass("Humanoid").Health=0 return 1')
back = until('local c=game.Players.LocalPlayer.Character local h=c and c:FindFirstChildOfClass("Humanoid") return h~=nil and h.Health>0 and not c:GetAttribute("SmokeOld")', 15)
ok("the player comes back after dying", back, "" if back else "(a game with its own way of dying: check that one instead)")
