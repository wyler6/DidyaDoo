-- The popup (DidyaDooPopup) and the checklist window (DidyaDooFrame). Both are plain,
-- non-secure frames, so they work in combat. Frames are built on first use.
local addonName, ns = ...
local safe = ns.safe

local popup, window
local popupToken = 0
local MARK = {
    ok      = "Interface\\RaidFrame\\ReadyCheck-Ready",
    missed  = "Interface\\RaidFrame\\ReadyCheck-NotReady",
    unknown = "Interface\\RaidFrame\\ReadyCheck-Waiting",
}

local BACKDROP = {
    bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
    edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
    tile = true, tileSize = 32, edgeSize = 32,
    insets = { left = 11, right = 12, top = 12, bottom = 11 },
}

------------------------------------------------------------------------
-- Positions (saved in DidyaDooDB: { point, relPoint, x, y })
------------------------------------------------------------------------
local DEFAULT_POS = {
    popupPos = { "TOP", "TOP", 0, -140 },
    framePos = { "CENTER", "CENTER", 0, 0 },
}

local function applyPos(f, key)
    local p = ns.DB()[key] or DEFAULT_POS[key]
    f:ClearAllPoints()
    f:SetPoint(p[1], UIParent, p[2], p[3], p[4])
end

local function savePos(f, key)
    local point, _, relPoint, x, y = f:GetPoint()
    if point and DidyaDooDB then DidyaDooDB[key] = { point, relPoint, x, y } end
end

local function makeDraggable(f, key)
    f:SetMovable(true)
    f:EnableMouse(true)
    f:SetClampedToScreen(true)
    f:RegisterForDrag("LeftButton")
    f:SetScript("OnDragStart", function(self) self:StartMoving() end)
    f:SetScript("OnDragStop", function(self) self:StopMovingOrSizing(); savePos(self, key) end)
end

local function newFrame(name, w, h)
    local f = CreateFrame("Frame", name, UIParent, "BackdropTemplate")
    f:SetSize(w, h)
    pcall(f.SetBackdrop, f, BACKDROP)
    return f
end

------------------------------------------------------------------------
-- Popup
------------------------------------------------------------------------
local function buildPopup()
    local f = newFrame("DidyaDooPopup", 320, 110)
    f:SetFrameStrata("HIGH")
    makeDraggable(f, "popupPos")
    f.title = f:CreateFontString(nil, "ARTWORK", "GameFontNormalLarge")
    f.title:SetPoint("TOP", f, "TOP", 0, -18)
    f.title:SetText("Didya Doo?")
    f.text = f:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    f.text:SetPoint("TOP", f.title, "BOTTOM", 0, -8)
    f.text:SetWidth(280)
    f.text:SetWordWrap(true)
    f.show = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    f.show:SetSize(110, 24)
    f.show:SetPoint("BOTTOMLEFT", f, "BOTTOM", -115, 16)
    f.show:SetText("Show me")
    f.show:SetScript("OnClick", function() f:Hide(); ns.ShowWindow() end)
    f.got = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    f.got:SetSize(110, 24)
    f.got:SetPoint("BOTTOMLEFT", f, "BOTTOM", 5, 16)
    f.got:SetText("Got it")
    f.got:SetScript("OnClick", function() f:Hide() end)
    f:Hide()
    return f
end

-- results: the list from ns.RunChecks. Shows the missed labels, or the all-good line.
function ns.ShowPopup(results)
    if not popup then popup = buildPopup() end
    local labels = {}
    for _, r in ipairs(results or {}) do
        if r.state == "missed" then labels[#labels + 1] = r.label end
    end
    if #labels == 0 then
        popup.text:SetText("All set. Have a good trip!")
    else
        local shown = {}
        for i = 1, math.min(3, #labels) do shown[i] = labels[i] end
        local line = "You forgot: " .. table.concat(shown, ", ")
        if #labels > 3 then line = line .. ", +" .. (#labels - 3) .. " more" end
        popup.text:SetText(line)
    end
    applyPos(popup, "popupPos")
    popup:Show()

    local db = ns.DB()
    if db.sound then
        -- Sound kit may be missing on some clients: stay silent then.
        pcall(function() PlaySound(SOUNDKIT.RAID_WARNING) end)
    end
    popupToken = popupToken + 1
    local token, secs = popupToken, tonumber(db.popupSeconds) or 0
    if secs > 0 and C_Timer and C_Timer.After then
        C_Timer.After(secs, function()
            if token == popupToken and popup:IsShown() then popup:Hide() end
        end)
    end
end

function ns.HidePopup() if popup then popup:Hide() end end

------------------------------------------------------------------------
-- Checklist window
------------------------------------------------------------------------
local ORDER = { missed = 1, unknown = 2, ok = 3 }
local ROW_W = 310
local rows = {}

local function getRow(i)
    local row = rows[i]
    if row then return row end
    row = CreateFrame("Frame", nil, window)
    row:SetSize(ROW_W + 24, 30)
    row.icon = row:CreateTexture(nil, "ARTWORK")
    row.icon:SetSize(18, 18)
    row.icon:SetPoint("TOPLEFT", row, "TOPLEFT", 0, 0)
    row.label = row:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    row.label:SetPoint("TOPLEFT", row, "TOPLEFT", 24, -2)
    row.label:SetJustifyH("LEFT")
    row.detail = row:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    row.detail:SetPoint("TOPLEFT", row.label, "BOTTOMLEFT", 0, -2)
    row.detail:SetWidth(ROW_W)
    row.detail:SetJustifyH("LEFT")
    row.detail:SetWordWrap(true)
    row.detail:SetTextColor(0.7, 0.7, 0.7)
    rows[i] = row
    return row
end

function ns.RefreshWindow()
    if not window then return end
    local list = {}
    for i, r in ipairs(ns.RunChecks()) do
        if r.state ~= "na" then list[#list + 1] = { r = r, i = i } end
    end
    table.sort(list, function(a, b)
        local oa, ob = ORDER[a.r.state] or 4, ORDER[b.r.state] or 4
        if oa ~= ob then return oa < ob end
        return a.i < b.i
    end)

    local y = 40 -- below the title
    for i, item in ipairs(list) do
        local r, row = item.r, getRow(i)
        row:ClearAllPoints()
        row:SetPoint("TOPLEFT", window, "TOPLEFT", 18, -y)
        row.icon:SetTexture(MARK[r.state] or MARK.unknown)
        row.label:SetText(r.label)
        row.detail:SetText(r.detail)
        local dh = safe(row.detail.GetStringHeight, row.detail) or 12
        if dh < 12 then dh = 12 end
        local h = 22 + dh + 6
        row:SetHeight(h)
        row:Show()
        y = y + h
    end
    for i = #list + 1, #rows do rows[i]:Hide() end
    window.empty:SetShown(#list == 0)
    if #list == 0 then y = y + 24 end
    window:SetHeight(y + 50) -- room for the buttons
end

local EVENTS = {
    "BAG_UPDATE_DELAYED", "UPDATE_INVENTORY_DURABILITY", "UNIT_INVENTORY_CHANGED", "MERCHANT_CLOSED",
    "TRAINER_UPDATE", "TRAINER_CLOSED", "SPELLS_CHANGED", "PLAYER_LEVEL_UP", "PLAYER_MONEY",
}

local function buildWindow()
    local f = newFrame("DidyaDooFrame", 360, 300)
    f:SetFrameStrata("DIALOG")
    makeDraggable(f, "framePos")
    f.title = f:CreateFontString(nil, "ARTWORK", "GameFontNormalLarge")
    f.title:SetPoint("TOP", f, "TOP", 0, -16)
    f.title:SetText("Didya Doo?")
    f.close = CreateFrame("Button", nil, f, "UIPanelCloseButton")
    f.close:SetPoint("TOPRIGHT", f, "TOPRIGHT", -6, -6)
    f.empty = f:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    f.empty:SetPoint("TOPLEFT", f, "TOPLEFT", 18, -44)
    f.empty:SetText("Every check is turned off or not needed.")
    f.recheck = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    f.recheck:SetSize(110, 24)
    f.recheck:SetPoint("BOTTOMLEFT", f, "BOTTOM", -115, 16)
    f.recheck:SetText("Recheck")
    f.recheck:SetScript("OnClick", function() ns.RefreshWindow() end)
    f.settings = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    f.settings:SetSize(110, 24)
    f.settings:SetPoint("BOTTOMLEFT", f, "BOTTOM", 5, 16)
    f.settings:SetText("Settings")
    f.settings:SetScript("OnClick", function() ns.OpenOptions() end)

    -- Debounced refresh while shown (a bag move fires several events in a row).
    local pending = false
    for _, e in ipairs(EVENTS) do pcall(f.RegisterEvent, f, e) end
    f:SetScript("OnEvent", function(self, event, unit)
        if not self:IsShown() then return end
        if event == "UNIT_INVENTORY_CHANGED" and unit ~= nil and unit ~= "player" then return end
        if pending then return end
        pending = true
        C_Timer.After(0.2, function()
            pending = false
            if self:IsShown() then ns.RefreshWindow() end
        end)
    end)
    f:SetScript("OnShow", function() ns.RefreshWindow() end)

    -- Esc closes it. Appending our own name to this table is the standard, taint-free way.
    if type(UISpecialFrames) == "table" then
        local have = false
        for _, n in ipairs(UISpecialFrames) do if n == "DidyaDooFrame" then have = true end end
        if not have then table.insert(UISpecialFrames, "DidyaDooFrame") end
    end
    f:Hide()
    return f
end

function ns.ShowWindow()
    if not window then window = buildWindow() end
    applyPos(window, "framePos")
    window:Show()
    ns.RefreshWindow()
end

function ns.ToggleWindow()
    if window and window:IsShown() then window:Hide() else ns.ShowWindow() end
end

function ns.ResetPositions()
    if DidyaDooDB then DidyaDooDB.popupPos, DidyaDooDB.framePos = nil, nil end
    if popup then applyPos(popup, "popupPos") end
    if window then applyPos(window, "framePos") end
end
