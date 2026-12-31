# What the server spends, and which functions spend it. Run it alone, then again with as many pretend players as one server may hold:
# a loop that is cheap for one player is often players x monsters, and only shows itself when the server is full.
FRAMES = '''local RS=game:GetService("RunService") local St=game:GetService("Stats") local n,t0,h,big,p=0,os.clock(),0,0,0
while os.clock()-t0<8 do RS.Heartbeat:Wait() n+=1 local q=St.HeartbeatTime h+=q big=math.max(big,q) p+=St.PhysicsStepTime end
return string.format("%.1f|%.2f|%.1f|%.2f|%.0f|%d",n/(os.clock()-t0),h/n*1000,big*1000,p/n*1000,St:GetTotalMemoryUsageMb(),#game.Players:GetPlayers())'''
fps, beat, worst, phys, mem, people = map(float, server(FRAMES).split("|"))
print(f"  {people:.0f} players: {fps:.0f} steps a second, scripts {beat:.2f} ms a step (worst {worst:.1f}), physics {phys:.2f} ms, {mem:.0f} MB")
ok("the server keeps its pace", fps > 55, f"{fps:.0f} of 60")
ok("scripts leave room", beat < 5, f"{beat:.2f} ms of the 16.6 a step has")
if server('return tostring((pcall(function() game:GetService("ScriptProfilerService"):ServerStart(1000) end)))') == "true":
    time.sleep(6)
    top = server('''local S=game:GetService("ScriptProfilerService") local got local c=S.OnNewData:Connect(function(_,j) got=j end) S:ServerRequestData() S:ServerStop()
local t=os.clock() while not got and os.clock()-t<6 do task.wait(.1) end c:Disconnect() if not got then return "no answer" end
local o={} for _,f in S:DeserializeJSON(got).Functions or {} do table.insert(o,{f.TotalDuration or 0,f.Name or "?",f.Source or "?",f.Line or 0}) end table.sort(o,function(a,b) return a[1]>b[1] end)
local r={} for i=1,math.min(12,#o) do r[i]=string.format("  %.2f ms/s  %s  %s:%d",o[i][1]*1000/6,o[i][2],string.sub(o[i][3],-50),o[i][4]) end return table.concat(r,"\\n")''')
    print(top)
