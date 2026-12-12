-- Minimap button, no libraries. Left-click the checklist, right-click settings, drag to move
-- around the minimap edge. The position is an angle in degrees in DidyaDooDB.minimap.angle.
local addonName, ns = ...

local DEFAULT_ANGLE = 225
local btn
local ICON = "Interface\\AddOns\\DidyaDoo\\Media\\icon"

local function cfg()
    local db = DidyaDooDB
    if db and type(db.minimap) ~= "table" then db.minimap = { hide = false, angle = DEFAULT_ANGLE } end
    return (db and db.minimap) or ns.Defaults.account.minimap
end

-- Put the button on the minimap rim at `angle` degrees (0 = right, 90 = up). A square minimap
-- (GetMinimapShape == "SQUARE", set by minimap addons) gets the point pushed out to the edge.
local function place(angle)
    if not btn then return end
    local r = Minimap:GetWidth() / 2 + 5
    local rad = math.rad(angle)
    local x, y = math.cos(rad), math.sin(rad)
    local shape = GetMinimapShape and ns.safe(GetMinimapShape)
    if shape == "SQUARE" then
        local m = math.max(math.abs(x), math.abs(y))
        x, y = x / m * r, y / m * r
    else
        x, y = x * r, y * r
    end
    btn:ClearAllPoints()
    btn:SetPoint("CENTER", Minimap, "CENTER", x, y)
end

local function cursorAngle()
    local cx, cy = GetCursorPosition()
    local s = Minimap:GetEffectiveScale()
    local mx, my = Minimap:GetCenter()
    local dx, dy = cx / s - mx, cy / s - my
    local a = math.deg((math.atan2 or math.atan)(dy, dx))
    return a % 360
end

local function onEnter(self)
    GameTooltip:SetOwner(self, "ANCHOR_LEFT")
    GameTooltip:SetText("Didya Doo")
    local missed, unknown = {}, {}
    for _, r in ipairs(ns.RunChecks()) do
        if r.state == "missed" then missed[#missed + 1] = r
        elseif r.state == "unknown" then unknown[#unknown + 1] = r end
    end
    for _, r in ipairs(missed) do GameTooltip:AddLine(r.label .. ": " .. r.detail, 1, 0.3, 0.3, true) end
    if #missed == 0 then GameTooltip:AddLine("All set.", 0.3, 1, 0.3, true) end
    for _, r in ipairs(unknown) do GameTooltip:AddLine(r.label .. ": " .. r.detail, 1, 0.82, 0, true) end
    GameTooltip:AddLine(" ")
    GameTooltip:AddLine("Left-click: checklist", 0.7, 0.7, 0.7)
    GameTooltip:AddLine("Right-click: settings", 0.7, 0.7, 0.7)
    GameTooltip:AddLine("Drag: move", 0.7, 0.7, 0.7)
    GameTooltip:Show()
end

local function build()
    local b = CreateFrame("Button", "DidyaDooMinimapButton", Minimap)
    b:SetSize(31, 31)
    b:SetFrameStrata("MEDIUM")
    b:SetFrameLevel(8)
    b:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    b:RegisterForDrag("LeftButton")
    b:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")

    local bg = b:CreateTexture(nil, "BACKGROUND")
    bg:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
    bg:SetSize(20, 20)
    bg:SetPoint("CENTER", b, "CENTER", 0, 0)
    local icon = b:CreateTexture(nil, "ARTWORK")
    icon:SetTexture(ICON)
    icon:SetSize(18, 18)
    icon:SetPoint("CENTER", b, "CENTER", 0, 0)
    icon:SetTexCoord(0.05, 0.95, 0.05, 0.95)
    local border = b:CreateTexture(nil, "OVERLAY")
    border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
    border:SetSize(53, 53)
    border:SetPoint("TOPLEFT", b, "TOPLEFT", 0, 0)

    b:SetScript("OnClick", function(_, button)
        GameTooltip:Hide()
        if button == "RightButton" then ns.OpenOptions() else ns.ToggleWindow() end
    end)
    b:SetScript("OnEnter", onEnter)
    b:SetScript("OnLeave", function() GameTooltip:Hide() end)
    b:SetScript("OnDragStart", function(self)
        GameTooltip:Hide()
        self:LockHighlight()
        self:SetScript("OnUpdate", function() place(cursorAngle()) end)
    end)
    b:SetScript("OnDragStop", function(self)
        self:SetScript("OnUpdate", nil)
        self:UnlockHighlight()
        cfg().angle = cursorAngle()
        place(cfg().angle)
    end)
    return b
end

-- Called by Core at PLAYER_LOGIN, after the saved variables are filled.
function ns.Minimap_Init()
    if btn then return end
    if not Minimap then return end
    btn = build()
    place(tonumber(cfg().angle) or DEFAULT_ANGLE)
    btn:SetShown(not cfg().hide)
end

function ns.SetMinimapShown(show)
    cfg().hide = not show
    if not btn then ns.Minimap_Init() end
    if btn then btn:SetShown(show and true or false) end
end

function ns.MinimapShown() return not cfg().hide end

function ns.ResetMinimapPosition()
    cfg().angle = DEFAULT_ANGLE
    place(DEFAULT_ANGLE)
end
