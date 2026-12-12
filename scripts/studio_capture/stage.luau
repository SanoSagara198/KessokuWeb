--!nocheck
-- Kessoku catalog photo stage for Roblox Studio (Edit mode, run through MCP execute_luau).
--
-- Running this chunk installs _G.KessokuStage(MODE, ITEMS, OPTS):
--   MODE  = "test" | "run" | "restore"
--   ITEMS = { {kind = "weapon"|"operator"|"vehicle", name = "...", number = n?, folder = "Service.Path"?,
--             flip = bool?, yaw = n?, tilt = n?, roll = n?, elev = n? (vehicles)}, ... }
--   OPTS  = { holdW = seconds on white, holdB = seconds on black, backdrop = "white"|"black" (test) }
--
-- Every item is shown twice, on a pure white and a pure black unlit backdrop, so the
-- capture side can recover a clean alpha channel from the pair (difference matting).
-- Lighting and camera changes are recorded and restored when the run ends.

local Lighting = game:GetService("Lighting")
local RS = game:GetService("ReplicatedStorage")
local ContentProvider = game:GetService("ContentProvider")
local Selection = game:GetService("Selection")

local STAGE_NAME = "__KessokuPhotoStage"
local ORIGIN = Vector3.new(0, 3000, 6000)
local FOV = 20
local FILL = 0.62 -- fraction of the viewport the subject may fill
local WHITE = Color3.new(1, 1, 1)
local BLACK = Color3.new(0, 0, 0)
local MAGENTA = Color3.fromRGB(255, 0, 255)

local cam = workspace.CurrentCamera

local function resolvePath(path)
	local node = game
	for part in string.gmatch(path, "[^%.]+") do
		node = node and node:FindFirstChild(part)
	end
	return node
end

local function findSource(item)
	if item.folder then
		-- Generic source: item.folder is a dotted path from game; the model name may be
		-- written with or without spaces (e.g. "Smoke Grenade" vs "SmokeGrenade").
		local folder = resolvePath(item.folder)
		local model = item.model or item.name
		return folder and (folder:FindFirstChild(model) or folder:FindFirstChild((model:gsub("%s+", ""))))
	end
	if item.kind == "operator" then
		return RS.AvatarAssets.Rigs:FindFirstChild(tostring(item.number))
	end
	local w = RS.WeaponsAssets
	return w.AuthoredModels:FindFirstChild(item.name) or w.DisabledSecondaryAssets:FindFirstChild(item.name)
end

local function getStage()
	return workspace:FindFirstChild(STAGE_NAME)
end

local function saveState(stage)
	local bloom = {}
	for _, e in ipairs(Lighting:GetChildren()) do
		if e:IsA("PostEffect") then
			table.insert(bloom, e)
			e:SetAttribute("__kessokuWasEnabled", e.Enabled)
			e.Enabled = false
		end
	end
	local atm = Lighting:FindFirstChildOfClass("Atmosphere")
	if atm then
		stage:SetAttribute("AtmDensity", atm.Density)
		stage:SetAttribute("AtmHaze", atm.Haze)
		stage:SetAttribute("AtmGlare", atm.Glare)
		atm.Density, atm.Haze, atm.Glare = 0, 0, 0
	end
	stage:SetAttribute("Brightness", Lighting.Brightness)
	stage:SetAttribute("ClockTime", Lighting.ClockTime)
	stage:SetAttribute("Ambient", Lighting.Ambient)
	stage:SetAttribute("OutdoorAmbient", Lighting.OutdoorAmbient)
	stage:SetAttribute("CamCFrame", cam.CFrame)
	stage:SetAttribute("CamFocus", cam.Focus)
	stage:SetAttribute("CamFov", cam.FieldOfView)
	stage:SetAttribute("CamType", cam.CameraType.Name)
	-- Soft daylight from above; the light rig does the shaping.
	Lighting.Brightness = 1.6
	Lighting.ClockTime = 13
	Lighting.Ambient = Color3.fromRGB(70, 72, 80)
	Lighting.OutdoorAmbient = Color3.fromRGB(110, 112, 120)
end

local function restoreState()
	local stage = getStage()
	if not stage then
		return "nothing to restore"
	end
	for _, e in ipairs(Lighting:GetChildren()) do
		local was = e:GetAttribute("__kessokuWasEnabled")
		if was ~= nil then
			e.Enabled = was
			e:SetAttribute("__kessokuWasEnabled", nil)
		end
	end
	local atm = Lighting:FindFirstChildOfClass("Atmosphere")
	if atm and stage:GetAttribute("AtmDensity") ~= nil then
		atm.Density = stage:GetAttribute("AtmDensity")
		atm.Haze = stage:GetAttribute("AtmHaze")
		atm.Glare = stage:GetAttribute("AtmGlare")
	end
	Lighting.Brightness = stage:GetAttribute("Brightness")
	Lighting.ClockTime = stage:GetAttribute("ClockTime")
	Lighting.Ambient = stage:GetAttribute("Ambient")
	Lighting.OutdoorAmbient = stage:GetAttribute("OutdoorAmbient")
	cam.CameraType = Enum.CameraType[stage:GetAttribute("CamType")]
	cam.FieldOfView = stage:GetAttribute("CamFov")
	cam.CFrame = stage:GetAttribute("CamCFrame")
	cam.Focus = stage:GetAttribute("CamFocus")
	stage:Destroy()
	return "restored"
end

local function newPart(parent, name)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Locked = true
	p.Size = Vector3.new(0.2, 0.2, 0.2)
	p.Transparency = 1
	p.Parent = parent
	return p
end

local function buildStage()
	local stage = getStage()
	if stage then
		return stage
	end
	stage = Instance.new("Folder")
	stage.Name = STAGE_NAME
	stage.Archivable = false
	stage.Parent = workspace
	saveState(stage)

	local back = newPart(stage, "Backdrop")
	back.Transparency = 0
	back.Material = Enum.Material.SmoothPlastic
	back.Size = Vector3.new(10, 10, 0.2)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Front
	gui.LightInfluence = 0
	gui.Brightness = 1
	gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	gui.CanvasSize = Vector2.new(64, 64)
	gui.Parent = back
	local frame = Instance.new("Frame")
	frame.Name = "Fill"
	frame.Size = UDim2.fromScale(1, 1)
	frame.BorderSizePixel = 0
	frame.BackgroundColor3 = MAGENTA
	frame.Parent = gui

	local function light(name, class, props)
		local holder = newPart(stage, name)
		local l = Instance.new(class)
		for k, v in pairs(props) do
			l[k] = v
		end
		l.Shadows = true
		l.Parent = holder
		return holder
	end
	light("Key", "SpotLight", { Face = Enum.NormalId.Front, Angle = 70, Brightness = 6, Color = Color3.fromRGB(255, 244, 228) })
	light("Fill", "SpotLight", { Face = Enum.NormalId.Front, Angle = 90, Brightness = 2.2, Color = Color3.fromRGB(214, 226, 255) })
	light("Rim", "SpotLight", { Face = Enum.NormalId.Front, Angle = 60, Brightness = 9, Color = Color3.fromRGB(255, 255, 255) })
	light("Kicker", "SpotLight", { Face = Enum.NormalId.Front, Angle = 60, Brightness = 4, Color = Color3.fromRGB(190, 210, 255) })
	return stage
end

local function setBackdrop(stage, color)
	stage.Backdrop.Color = color
	stage.Backdrop.SurfaceGui.Fill.BackgroundColor3 = color
end

-- Oriented box around visible parts only, aligned to the largest visible part. Used for
-- models whose invisible helper parts (hitboxes, attachments) inflate GetBoundingBox.
local function visibleBounds(inst)
	local parts = {}
	for _, d in ipairs(inst:GetDescendants()) do
		if d:IsA("BasePart") and d.Transparency < 0.99 then
			table.insert(parts, d)
		end
	end
	if inst:IsA("BasePart") then
		table.insert(parts, inst)
	end
	if #parts == 0 then
		return nil
	end
	local big = parts[1]
	for _, p in ipairs(parts) do
		if p.Size.X * p.Size.Y * p.Size.Z > big.Size.X * big.Size.Y * big.Size.Z then
			big = p
		end
	end
	local frame = big.CFrame.Rotation
	local lo = Vector3.new(math.huge, math.huge, math.huge)
	local hi = -lo
	for _, p in ipairs(parts) do
		local h = p.Size / 2
		for _, sx in ipairs({ -1, 1 }) do
			for _, sy in ipairs({ -1, 1 }) do
				for _, sz in ipairs({ -1, 1 }) do
					local l = frame:PointToObjectSpace(p.CFrame:PointToWorldSpace(Vector3.new(h.X * sx, h.Y * sy, h.Z * sz)))
					lo = Vector3.new(math.min(lo.X, l.X), math.min(lo.Y, l.Y), math.min(lo.Z, l.Z))
					hi = Vector3.new(math.max(hi.X, l.X), math.max(hi.Y, l.Y), math.max(hi.Z, l.Z))
				end
			end
		end
	end
	return CFrame.new(frame:PointToWorldSpace((lo + hi) / 2)) * frame, hi - lo
end

-- Returns centre CFrame and size of the subject's oriented bounding box.
-- item.fit = "visible" ignores invisible parts; item.extent = {x, y, z} overrides the size
-- (SpecialMesh scaling is not part of a part's Size).
local function boundsOf(inst, item)
	local cf, size
	if item.fit == "visible" then
		cf, size = visibleBounds(inst)
	end
	if not cf then
		if inst:IsA("Model") then
			cf, size = inst:GetBoundingBox()
		else
			cf, size = inst.CFrame, inst.Size
		end
	end
	if item.extent then
		size = Vector3.new(item.extent[1], item.extent[2], item.extent[3])
	end
	return cf, size
end

-- Rigs keep their joints unanchored so Motor6Ds place the limbs in the rest pose rather
-- than whatever pose the stored copy was saved in; only the root stays anchored.
local function lockAll(inst, keepJoints)
	for _, d in ipairs(inst:GetDescendants()) do
		if d:IsA("BasePart") then
			d.Locked = true
			d.Anchored = not keepJoints or d.Name == "HumanoidRootPart"
			d.CanCollide = false
		elseif d:IsA("Script") or d:IsA("LocalScript") then
			d.Disabled = true
		elseif d:IsA("ParticleEmitter") or d:IsA("Beam") or d:IsA("Trail") then
			d.Enabled = false
		end
	end
	if inst:IsA("BasePart") then
		inst.Locked = true
		inst.Anchored = true
	end
end

-- Pick a camera basis. Weapons: look along the thinnest axis with the longest axis horizontal.
-- Operators: face the rig from the front with a slight three-quarter turn.
local function cameraBasis(item, subject, cf, size)
	if item.kind == "vehicle" then
		-- Front three-quarter view from slightly above. Catalog vehicles face their
		-- AssetRoot's LookVector.
		local root = subject:FindFirstChild("AssetRoot") or subject:FindFirstChildWhichIsA("VehicleSeat", true)
		local fwd = root and root.CFrame.LookVector or cf.LookVector
		fwd = Vector3.new(fwd.X, 0, fwd.Z).Unit
		local h = (CFrame.fromAxisAngle(Vector3.yAxis, math.rad(item.yaw or 38)) * fwd).Unit
		local e = math.rad(item.elev or 16)
		local back = (h * math.cos(e) + Vector3.yAxis * math.sin(e)).Unit
		local right = Vector3.yAxis:Cross(back).Unit
		local up = back:Cross(right).Unit
		return right, up, back
	end
	if item.kind == "operator" then
		local root = subject:FindFirstChild("HumanoidRootPart")
		local look = root and root.CFrame.LookVector or cf.LookVector
		look = Vector3.new(look.X, 0, look.Z).Unit
		local yaw = math.rad(item.yaw or 28)
		local back = (CFrame.fromAxisAngle(Vector3.yAxis, yaw) * look).Unit
		local up = Vector3.yAxis
		local right = up:Cross(back).Unit
		return right, up, back
	end
	local axes = {
		{ v = cf.RightVector, s = size.X },
		{ v = cf.UpVector, s = size.Y },
		{ v = -cf.LookVector, s = size.Z },
	}
	local back, up
	if item.upright then
		-- Stand the subject on its world-up axis and view it from the side (turrets, props).
		table.sort(axes, function(a, b)
			return math.abs(a.v.Y) > math.abs(b.v.Y)
		end)
		up = axes[1].v
		back = axes[2].s < axes[3].s and axes[2].v or axes[3].v
	else
		table.sort(axes, function(a, b)
			return a.s < b.s
		end)
		back = axes[1].v
		up = axes[2].v
	end
	if up.Y < -1e-3 then
		up = -up
	end
	if item.flip then
		back = -back
	end
	-- A little turn and tilt so the subject reads as 3D rather than a flat silhouette.
	local right = up:Cross(back).Unit
	local defTilt, defYaw = -8, 14
	if item.upright then
		defTilt, defYaw = -16, 32
	end
	local tilt = CFrame.fromAxisAngle(right, math.rad(item.tilt or defTilt)) * CFrame.fromAxisAngle(up, math.rad(item.yaw or defYaw))
	back = (tilt * back).Unit
	up = (tilt * up).Unit
	if item.roll then
		-- Spin the frame around the view axis (e.g. 180 for models authored upside down).
		up = (CFrame.fromAxisAngle(back, math.rad(item.roll)) * up).Unit
	end
	right = up:Cross(back).Unit
	return right, up, back
end

local function frameItem(stage, item)
	local old = stage:FindFirstChild("Subject")
	if old then
		old:Destroy()
	end
	local src = findSource(item)
	if not src then
		return false, "missing source for " .. item.name
	end
	local subject = src:Clone()
	subject.Name = "Subject"
	lockAll(subject, item.kind == "operator")
	if subject:IsA("Model") then
		subject:PivotTo(CFrame.new(ORIGIN) * subject:GetPivot().Rotation)
	else
		subject.CFrame = CFrame.new(ORIGIN) * subject.CFrame.Rotation
	end
	subject.Parent = stage

	local cf, size = boundsOf(subject, item)
	local right, up, back = cameraBasis(item, subject, cf, size)
	local center = cf.Position

	-- Projected half extents of the oriented box on the camera's right/up axes.
	local function proj(axis)
		local h = size / 2
		return math.abs(cf.RightVector:Dot(axis)) * h.X + math.abs(cf.UpVector:Dot(axis)) * h.Y + math.abs(cf.LookVector:Dot(axis)) * h.Z
	end
	local halfW, halfH = proj(right), proj(up)
	local depth = proj(back)
	local vp = cam.ViewportSize
	local aspect = vp.X / vp.Y
	local tanV = math.tan(math.rad(FOV / 2))
	-- Box corners overshoot rounded silhouettes (cars) seen at an angle, so those fill more.
	local fill = item.fill or (item.kind == "vehicle" and 0.8 or FILL)
	local distV = halfH / (tanV * fill)
	local distH = halfW / (tanV * aspect * fill)
	local dist = math.max(distV, distH) + depth

	local camPos = center + back * dist
	cam.CameraType = Enum.CameraType.Scriptable
	cam.FieldOfView = FOV
	cam.CFrame = CFrame.fromMatrix(camPos, right, up, back)
	cam.Focus = CFrame.new(center)

	-- Backdrop well behind the subject, big enough to fill the frustum.
	local backDist = dist + math.max(depth * 3, 4)
	local h = 2 * backDist * tanV * 1.6
	-- Square and aligned to the camera's up vector so it still fills a rolled frame.
	stage.Backdrop.Size = Vector3.new(h * aspect, h * aspect, 0.2)
	stage.Backdrop.CFrame = CFrame.lookAt(center - back * (backDist - dist), camPos, up)

	local r = math.max(halfW, halfH, depth) * 2 + 2
	local function aim(name, offset, range)
		local holder = stage[name]
		-- Light Range caps at 60 studs, so big subjects (vehicles) get lights placed closer.
		local rr = math.min(r, 22)
		holder.CFrame = CFrame.lookAt(center + offset * rr, center)
		holder:FindFirstChildWhichIsA("Light").Range = math.min(60, range * r)
	end
	aim("Key", (-right * 0.9 + up * 0.8 + back * 1.0), 3)
	aim("Fill", (right * 1.1 + up * 0.1 + back * 0.9), 3)
	aim("Rim", (right * 0.7 + up * 1.0 - back * 1.1), 3)
	aim("Kicker", (-right * 1.0 + up * 0.2 - back * 0.9), 3)
	Selection:Set({})
	return true
end

local function preload(items)
	local list = {}
	for _, item in ipairs(items) do
		local src = findSource(item)
		if src then
			table.insert(list, src)
		end
	end
	pcall(function()
		ContentProvider:PreloadAsync(list)
	end)
end

-- Exposed so a later execute_luau call can replace one function without reinstalling.
local K = {
	frameItem = frameItem,
	cameraBasis = cameraBasis,
	boundsOf = boundsOf,
	setBackdrop = setBackdrop,
	buildStage = buildStage,
	restoreState = restoreState,
	preload = preload,
}
_G.KessokuStageLib = K

_G.KessokuStage = function(MODE, ITEMS, OPTS)
	OPTS = OPTS or {}
	local frameItem, setBackdrop, buildStage, restoreState, preload = K.frameItem, K.setBackdrop, K.buildStage, K.restoreState, K.preload
	if MODE == "restore" then
		return restoreState()
	end

	local stage = buildStage()

	if MODE == "test" then
		preload(ITEMS)
		local ok, err = frameItem(stage, ITEMS[1])
		setBackdrop(stage, OPTS.backdrop == "black" and BLACK or WHITE)
		return ok and ("framed " .. ITEMS[1].name) or err
	end

	-- MODE == "run": shows a magenta start card, then each item on white then black, then a
	-- magenta end card, then restores the scene. Runs in the background so the call returns.
	preload(ITEMS)
	local missing = {}
	task.spawn(function()
		-- Aim the camera at the backdrop first, or a fresh stage's start card is off-screen.
		frameItem(stage, ITEMS[1])
		setBackdrop(stage, MAGENTA)
		task.wait(2.5)
		for _, item in ipairs(ITEMS) do
			local ok = frameItem(stage, item)
			if not ok then
				table.insert(missing, item.name)
			end
			setBackdrop(stage, WHITE)
			task.wait((OPTS.holdW or 1.4))
			setBackdrop(stage, BLACK)
			task.wait((OPTS.holdB or 0.9))
		end
		local s = stage:FindFirstChild("Subject")
		if s then
			s:Destroy()
		end
		setBackdrop(stage, MAGENTA)
		task.wait(2.5)
		restoreState()
	end)
	return "running " .. #ITEMS .. " items"
end

return "KessokuStage installed"
