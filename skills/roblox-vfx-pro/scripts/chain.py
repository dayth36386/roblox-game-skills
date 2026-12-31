"""Press skills one after the other without a pause and photograph each at its big moment. This finds what a single cast never shows:
pictures that did not come back in time, figures nobody hits, leftovers of the last skill.
python3 chain.py PLACE_ID OUT_PREFIX "Skill Name@seconds" ...
Needs Workspace.TrainingDummies (DummyBuild) and the tools in the Backpack. Starts and stops its own playtest.
"""
import sys
import time

from studio import Studio

SETUP = """if _G.L then return "yes" end
local ch = game.Players.LocalPlayer.Character
if not (ch and ch:FindFirstChild("Humanoid")) then return "no" end
_G.L = {}
local d1 = workspace:WaitForChild("TrainingDummies"):GetChildren()[1]
local remote = game.ReplicatedStorage:WaitForChild("Skills"):WaitForChild("SkillCast")
remote.OnClientEvent:Connect(function(k, f, _, to)
	local x = { t0 = os.clock(), hit = 0, slow = 0, frames = 0 }
	_G.L[k], _G.cur, _G.want = x, x, nil
	x.off = (((to or f.Position) - d1:GetPivot().Position) * Vector3.new(1, 0, 1)).Magnitude
end)
game:GetService("RunService").RenderStepped:Connect(function(dt)
	local x, n = _G.cur, 0
	if not x then return end
	x.frames += 1
	if dt > 1 / 30 then x.slow += 1 end
	for _, d in workspace.TrainingDummies:GetChildren() do
		if d.Head.LocalTransparencyModifier > 0.5 then n += 1 end
	end
	x.hit = math.max(x.hit, n)
end)
task.spawn(function()
	while task.wait(0.2) do
		if _G.want and ch:FindFirstChild(_G.want) then remote:FireServer(_G.want, d1:GetPivot().Position + Vector3.new(3, 1, 2)) end
	end
end)
return "yes" """


def main(place, out, skills):
    with Studio(place) as s:
        if "Edit" not in s.text(s.call("get_studio_state")).split("\n")[0]:
            raise SystemExit("someone is playing: ask before stopping it")
        s.call("start_stop_play", {"is_start": True})
        client = lambda code: s.run(code, "Client").strip()
        try:
            for _ in range(40):
                try:
                    if client(SETUP) == "yes":
                        break
                except Exception:
                    pass
                time.sleep(0.3)
            time.sleep(1.5)
            for i, item in enumerate(skills):
                name, at = item.split("@")
                start = time.time()
                s.run(f'local p = game.Players:GetPlayers()[1] local h = p.Character.Humanoid h:UnequipTools() h:EquipTool(p.Backpack["{name}"])', "Server")
                client(f'_G.want = "{name}"')
                while client(f'return tostring(_G.L["{name}"] ~= nil)') != "true" and time.time() - start < 14:
                    time.sleep(0.1)
                age = client(f'local x = _G.L["{name}"] return x and os.clock() - x.t0 or -1')
                if float(age) < 0:
                    print("##", name, "NEVER STARTED")
                    continue
                time.sleep(max(0, float(at) - float(age) - 0.25))
                s.shot(f"{out}_{i}.jpg", "Client")
                time.sleep(0.3)
                print("##", name, client(f'local x = _G.L["{name}"] return ("%.0f studs from the figure, figures hit %d, slow frames %d of %d"):format(x.off, x.hit, x.slow, x.frames)'), flush=True)
        finally:
            s.call("start_stop_play", {"is_start": False})


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2], sys.argv[3:])
