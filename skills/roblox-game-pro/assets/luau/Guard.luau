--!strict
-- Watches how bodies move. A player's body is moved by the player's own machine, so a changed game can run too fast or jump across the map.
-- Each player has a purse of studs that fills at the lawful speed. Who has spent it is put back to where they last were in order.
-- Nobody is judged for one bad moment of the line: the purse holds several seconds of silence. Kicking is only for doing it again and again.
--
--	Guard.start({ exempt = function(player) return isAdminFlying(player) end, told = function(player, why, strikes) end })
--	Guard.moved(player)   call it whenever the SERVER moves somebody (teleport, respawn, a seat, a boat), or your own code is taken for a cheat
--
-- The other half of the rule: every state that "explains" odd movement (sits, rides, is carried) has to be checked against the thing itself.
-- Trusting the state alone means a cheater only has to sit down once.
local Players = game:GetService("Players")
local Guard = {}
Guard.STEP, Guard.LEAP, Guard.QUIET, Guard.SLACK, Guard.SEND_OFF = .25, 60, 4, 1.3, 14
local watch: { [Player]: any } = {}

function Guard.moved(player: Player) local s = watch[player] watch[player] = { strikes = s and s.strikes or 0, at = nil } end

-- one look. speed: what is lawful now. Returns nil, or why this body has to go back
function Guard.check(g: any, p: Vector3, speed: number, dt: number): string?
	if not g.at then g.at, g.good, g.purse, g.up = p, p, Guard.LEAP, Guard.LEAP return nil end
	local d = p - g.at
	g.at = p
	local full = Guard.LEAP + speed * Guard.QUIET
	g.purse = math.min(full, g.purse + speed * Guard.SLACK * dt) - math.sqrt(d.X * d.X + d.Z * d.Z)
	g.up = math.min(full, g.up + speed * Guard.SLACK * dt) - math.max(d.Y, 0)
	if g.purse < 0 then return "too fast" end
	if g.up < 0 then return "up too fast" end
	if g.purse > Guard.LEAP * .4 then g.good = p end -- only a place reached in order is a place to go back to
	return nil
end

function Guard.start(q: { exempt: ((Player) -> boolean)?, told: ((Player, string, number) -> ())? })
	Players.PlayerRemoving:Connect(function(p) watch[p] = nil end)
	Players.PlayerAdded:Connect(function(p) p.CharacterAdded:Connect(function() Guard.moved(p) end) end)
	return task.spawn(function()
		local last = os.clock()
		while true do
			task.wait(Guard.STEP)
			local now = os.clock()
			local dt = math.min(now - last, 2)
			last = now
			for _, player in Players:GetPlayers() do
				local c = player.Character
				local root = c and c.PrimaryPart
				local hum = c and c:FindFirstChildOfClass("Humanoid")
				if not c or not root or not hum or root.Anchored or hum.Health <= 0 or q.exempt and q.exempt(player) then watch[player] = nil continue end
				local g = watch[player] or { strikes = 0 }
				watch[player] = g
				g.strikes = math.max(0, g.strikes - dt / 60) -- one is forgiven every minute
				local why = Guard.check(g, root.Position, math.max(hum.WalkSpeed, 16), dt)
				if why then
					g.strikes += 1
					c:PivotTo(CFrame.new(g.good) * root.CFrame.Rotation)
					root.AssemblyLinearVelocity = Vector3.zero
					g.at, g.purse, g.up = g.good, Guard.LEAP * .5, Guard.LEAP * .5
					if g.strikes >= 3 and q.told then q.told(player, why, g.strikes) end
					if g.strikes >= Guard.SEND_OFF then player:Kick("Your movement could not be followed. If your connection is unsteady, please join again.") end
				end
			end
		end
	end)
end
return Guard
