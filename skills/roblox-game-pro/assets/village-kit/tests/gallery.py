"""gallery.py : one of every piece in the air over the village: which meshes does the game really draw?"""
time.sleep(1)
print(client('''local seen,L={},{} for _,p in workspace.Village:GetDescendants() do if p:IsA("MeshPart") and not seen[p.Name] then seen[p.Name]=true table.insert(L,p) end end
table.sort(L,function(a,b) return a.Name<b.Name end) local F=Instance.new("Folder") F.Name="Gallery" F.Parent=workspace local o={}
for i,p in L do local c=p:Clone() for _,t in c:GetTags() do c:RemoveTag(t) end local x,y=(i-1)%21,(i-1)//21 local s=math.max(p.Size.X,p.Size.Y,p.Size.Z) c.Size=p.Size*(9/s) c.CFrame=CFrame.new(x*11,400-y*11,0) c.Parent=F
local b=Instance.new("Part") b.Anchored=true b.Size=Vector3.new(9.6,9.6,.2) b.CFrame=CFrame.new(x*11,400-y*11,8) b.Color=Color3.new(.25,.25,.3) b.Material="SmoothPlastic" b.Parent=F table.insert(o,x..","..y.." "..p.Name) end return table.concat(o,"; ")'''))
time.sleep(2)
shot("gallery1", (52, 370, -95), (52, 370, 0))
shot("gallery2", (165, 370, -95), (165, 370, 0))
