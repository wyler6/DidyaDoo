-- Settings panel (Esc > Options > AddOns > Didya Doo). Registered like HowFarHaveIBeen's:
-- a canvas category. The controls are built on first show, so the class's reagent list is read
-- when the character is surely loaded. Called by Core at PLAYER_LOGIN, never at file load.
local addonName, ns = ...
local safe = ns.safe

local category, canvas
local built = false
local refreshers = {} -- functions that copy the saved values into the controls

local function addCheck(parent, x, y, text, get, set)
    local cb = CreateFrame("CheckButton", nil, parent, "UICheckButtonTemplate")
    cb:SetPoint("TOPLEFT", parent, "TOPLEFT", x, -y)
    cb:SetSize(24, 24)
    local fs = parent:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    fs:SetPoint("LEFT", cb, "RIGHT", 4, 1)
    fs:SetText(text)
    cb:SetScript("OnClick", function(self) set(self:GetChecked() and true or false) end)
    refreshers[#refreshers + 1] = function() cb:SetChecked(get() and true or false) end
    return cb
end

-- Number box: whole numbers from lo to hi only; anything else snaps back to the saved value.
local function addNumber(parent, x, y, text, lo, hi, get, set)
    local fs = parent:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    fs:SetPoint("TOPLEFT", parent, "TOPLEFT", x, -y - 4)
    fs:SetText(text)
    local eb = CreateFrame("EditBox", nil, parent, "InputBoxTemplate")
    eb:SetSize(50, 20)
    eb:SetPoint("TOPLEFT", parent, "TOPLEFT", x + 190, -y)
    eb:SetAutoFocus(false)
    eb:SetMaxLetters(5)
    local function show() eb:SetText(tostring(get())) end
    local function commit()
        local n = tonumber(eb:GetText())
        if n and n >= lo and n <= hi and n == math.floor(n) then set(n) end
        show()
    end
    eb:SetScript("OnEnterPressed", function(self) commit(); self:ClearFocus() end)
    eb:SetScript("OnEditFocusLost", commit)
    eb:SetScript("OnEscapePressed", function(self) show(); self:ClearFocus() end)
    refreshers[#refreshers + 1] = show
    return eb
end

local function header(parent, x, y, text)
    local fs = parent:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    fs:SetPoint("TOPLEFT", parent, "TOPLEFT", x, -y)
    fs:SetText(text)
end

local function build()
    if built then return end
    built = true
    local acc = function() return ns.DB() end
    local set = function() return ns.Settings() end
    local ROW = 28
    local LX, RX = 16, 300

    local title = canvas:CreateFontString(nil, "ARTWORK", "GameFontNormalLarge")
    title:SetPoint("TOPLEFT", canvas, "TOPLEFT", 16, -16)
    title:SetText("Didya Doo")

    -- Left column: popup, then which checks run.
    local y = 56
    header(canvas, LX, y, "Popup and button"); y = y + 24
    addCheck(canvas, LX, y, "Play a sound", function() return acc().sound end, function(v) acc().sound = v end); y = y + ROW
    addNumber(canvas, LX, y, "Hide after seconds (0 = never)", 0, 600,
        function() return acc().popupSeconds end, function(n) acc().popupSeconds = n end); y = y + ROW
    addCheck(canvas, LX, y, "Show popup when nothing is missed",
        function() return acc().popupWhenAllGood end, function(v) acc().popupWhenAllGood = v end); y = y + ROW
    addCheck(canvas, LX, y, "Show minimap button", function() return ns.MinimapShown() end,
        function(v) ns.SetMinimapShown(v) end); y = y + ROW + 12
    header(canvas, LX, y, "Checks to run"); y = y + 24
    for _, c in ipairs(ns.CheckOrder) do
        addCheck(canvas, LX, y, c.label, function() return set().enabled[c.id] ~= false end,
            function(v) set().enabled[c.id] = v end)
        y = y + ROW
    end

    -- Right column: thresholds, then this class's reagent minimums.
    y = 56
    header(canvas, RX, y, "Minimums (this character)"); y = y + 24
    addNumber(canvas, RX, y, "Free bag slots", 0, 200, function() return set().minFreeSlots end, function(n) set().minFreeSlots = n end); y = y + ROW
    addCheck(canvas, RX, y, "Warn about grey junk", function() return set().warnJunk end, function(v) set().warnJunk = v end); y = y + ROW
    addNumber(canvas, RX, y, "Food", 0, 9999, function() return set().minFood end, function(n) set().minFood = n end); y = y + ROW
    addNumber(canvas, RX, y, "Water", 0, 9999, function() return set().minWater end, function(n) set().minWater = n end); y = y + ROW
    addCheck(canvas, RX, y, "Only count food, water and ammo for my level", function() return set().forLevel end, function(v) set().forLevel = v end); y = y + ROW
    addNumber(canvas, RX, y, "Ammo", 0, 99999, function() return set().minAmmo or ns.DefaultMinAmmo() end, function(n) set().minAmmo = n end); y = y + ROW
    addNumber(canvas, RX, y, "Repair below %", 0, 100, function() return set().repairPct end, function(n) set().repairPct = n end); y = y + ROW + 12

    local class = select(2, safe(UnitClass, "player"))
    local entries = class and ns.Reagents[class]
    if entries then
        header(canvas, RX, y, "Reagent minimums"); y = y + 24
        for _, e in ipairs(entries) do
            addNumber(canvas, RX, y, e.label, 0, 9999,
                function() return tonumber(set().reagentMin[e.key]) or e.min end,
                function(n) set().reagentMin[e.key] = n end)
            y = y + ROW
        end
    end

    canvas:SetScript("OnShow", function() for _, fn in ipairs(refreshers) do fn() end end)
    for _, fn in ipairs(refreshers) do fn() end
end

function ns.Options_Init()
    if category then return end
    if not (Settings and Settings.RegisterCanvasLayoutCategory and Settings.RegisterAddOnCategory) then return end
    pcall(function()
        canvas = CreateFrame("Frame")
        canvas:SetScript("OnShow", build) -- replaced by build() with a refresher once built
        category = Settings.RegisterCanvasLayoutCategory(canvas, "Didya Doo")
        Settings.RegisterAddOnCategory(category)
    end)
    ns.optionsCanvas = canvas
end

function ns.OpenOptions()
    if not category then ns.Print("Settings are not available on this client."); return end
    if canvas and not built then pcall(build) end
    if Settings and Settings.OpenToCategory then
        pcall(Settings.OpenToCategory, category:GetID())
    end
end
