"""walk.py : the player's own body goes through every door and up and down every stair of the village (run with tools/playtest.py)"""
W = json.load(open("out/walks.json"))
V = lambda q: "{%g,%g,%g}" % tuple(q)
jobs = []
for h in W:
    for n, d in enumerate(h["doors"]):
        if d[1][1] < 1 or h["name"] == "Tower" and n == 0:     # doors on the ground: out -> in
            jobs.append((f"{h['name']} door {n}", d[0], d[1:], ""))
    for n, s in enumerate(h["stairs"]):
        inside = h["doors"][0][2]
        jobs.append((f"{h['name']} stairs up", inside, s, "path"))
        for m, d in enumerate(h["doors"]):
            if d[1][1] > 5:                                    # a door upstairs: from the top of the stair out onto the balcony
                a, b, c = d
                out = [b[i] + (a[i] - b[i]) * (.32 if i != 1 else 0) for i in range(3)]
                jobs.append((f"{h['name']} upper door {m}", s[-1], [c, b, out], "path"))
        jobs.append((f"{h['name']} stairs down", s[-1], s[::-1][1:], ""))
code = ",".join('{n=%s,from=%s,to={%s},path=%s}' % (json.dumps(n), V(a), ",".join(V(q) for q in b), "true" if p else "false") for n, a, b, p in jobs)
until("return tostring(game.Players.LocalPlayer:GetAttribute('Ready'))", 40)
client("""
local J={%s} local R={} _G.Walks=R _G.WalksDone=false
local me=game.Players.LocalPlayer.Character local hum=me:FindFirstChildOfClass("Humanoid") local root=me.HumanoidRootPart local RS=game:GetService("RunService")
local PF=game:GetService("PathfindingService")
local goal=nil RS:BindToRenderStep("CheckWalk",Enum.RenderPriority.Input.Value+6,function() if goal then local d=Vector3.new(goal.X-root.Position.X,0,goal.Z-root.Position.Z) hum:Move(d.Magnitude>.01 and d.Unit or Vector3.zero) else hum:Move(Vector3.zero) end end)
local function go(q,limit) goal=q local t,still,last=os.clock(),0,root.Position
 while os.clock()-t<limit do RS.Heartbeat:Wait() local d=Vector3.new(q.X-root.Position.X,0,q.Z-root.Position.Z) if d.Magnitude<1 then return true end
  if (root.Position-last).Magnitude<.03 then still+=1 else still=0 end last=root.Position if still>70 then return false end end return false end
task.spawn(function() hum.WalkSpeed=20
 for _,j in J do local a=Vector3.new(table.unpack(j.from)) goal=nil root.AssemblyLinearVelocity=Vector3.zero me:PivotTo(CFrame.new(a+Vector3.new(0,3.6,0))) task.wait(.35)
  local ok,why=true,"" local pts={} for _,q in j.to do table.insert(pts,Vector3.new(table.unpack(q))) end
  if j.path then local p=PF:CreatePath({AgentRadius=1.4,AgentHeight=5,AgentCanJump=false}) p:ComputeAsync(root.Position,pts[1]+Vector3.new(0,1,0))
   if p.Status==Enum.PathStatus.Success then local w={} for i,q in p:GetWaypoints() do if i>1 then table.insert(w,q.Position) end end for i=#w,1,-1 do table.insert(pts,1,w[i]) end else why="no path, straight; " end end
  local t=os.clock() for i,q in pts do if not go(q,8) then ok=false why..=string.format("stuck before %%.0f %%.0f %%.0f",q.X,q.Y,q.Z) break end end goal=nil
  local e=pts[#pts] local y=root.Position.Y-e.Y if ok and (y<1 or y>5) then ok=false why..=string.format("height %%.1f over the floor",y) end
  local p=root.Position table.insert(R,string.format("%%s|%%s|%%.1f s, at %%.0f %%.0f %%.0f %%s",ok and "ok" or "BAD",j.n,os.clock()-t,p.X,p.Y,p.Z,why)) end
 RS:UnbindFromRenderStep("CheckWalk") hum:Move(Vector3.zero) hum.WalkSpeed=16 _G.WalksDone=true end) return "started"
""" % code)
until("return tostring(_G.WalksDone)", 400)
rows = client('return table.concat(_G.Walks,"\\n")').splitlines()
for r in rows:
    a, n, d = r.split("|")
    ok(n, a == "ok", d)
ok("all ways gone", len(rows) == len(jobs), f"{len(rows)} of {len(jobs)}")
