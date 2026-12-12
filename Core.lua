-- Events, saved-variable defaults, the leaving-town trigger and the slash command.
-- Globals written by this addon (and nothing else): SLASH_DIDYADOO1/2, SlashCmdList.DIDYADOO,
-- DidyaDooDB, DidyaDooCharDB, the frames DidyaDooPopup / DidyaDooFrame (UI.lua) and the hidden
-- tooltip DidyaDooScanTip (Trainer.lua) and the button DidyaDooMinimapButton (Minimap.lua).
-- Never replace a Blizzard global or table: that taints secure code.
local addonName, ns = ...
local safe = ns.safe

local LEAVE_DELAY = 1.5   -- wait after leaving a rested area, to ignore flicker at its edge
local COOLDOWN = 60       -- seconds between popups
local REST_MIN = 30       -- after the first popup, a later one needs this many seconds of rest first
local wasResting = false
local restStart           -- GetTime() when the player last became rested
local lastPopup           -- GetTime() of the last popup
local shownThisSession = false

local function now() return (GetTime and GetTime()) or 0 end

-- Fill keys that are missing; never overwrite what the user set.
local function fill(dst, src)
    for k, v in pairs(src) do
        if type(v) == "table" then
            if type(dst[k]) ~= "table" then dst[k] = {} end
            fill(dst[k], v)
        elseif dst[k] == nil then
            dst[k] = v
        end
    end
end

local function initSaved()
    DidyaDooDB = DidyaDooDB or {}
    DidyaDooCharDB = DidyaDooCharDB or {}
    DidyaDooCharDB.settings = DidyaDooCharDB.settings or {}
    fill(DidyaDooDB, ns.Defaults.account)
    fill(DidyaDooCharDB.settings, ns.Defaults.char)
end

-- Run the checks and show the popup. force (the /didya check command) also shows it when all is well.
function ns.RunLeavingCheck(force)
    local results = ns.RunChecks()
    local missed = 0
    for _, r in ipairs(results) do if r.state == "missed" then missed = missed + 1 end end
    if missed > 0 or force or ns.DB().popupWhenAllGood then
        lastPopup = now()
        shownThisSession = true
        ns.ShowPopup(results)
    end
end

local function onLeftTown(restedFor)
    -- Still resting again (flicker), dead, or just warned: stay quiet.
    if safe(IsResting) then return end
    if safe(UnitIsDeadOrGhost, "player") then return end
    if lastPopup and now() - lastPopup < COOLDOWN then return end
    -- Anti-nag: a quick in/out of a rested area is not a town trip. The first popup of the session
    -- is exempt so a fresh login still gets a warning.
    if shownThisSession and not (restedFor and restedFor >= REST_MIN) then return end
    ns.RunLeavingCheck(false)
end

local function onRestingChanged()
    local resting = safe(IsResting) and true or false
    if wasResting and not resting then
        -- Measure the rest now, not when the timer fires (the delay must not count as rest).
        local restedFor = restStart and (now() - restStart) or nil
        C_Timer.After(LEAVE_DELAY, function() onLeftTown(restedFor) end)
    elseif resting and not wasResting then
        restStart = now()
    end
    wasResting = resting
end

local frame = CreateFrame("Frame")
for _, e in ipairs({ "ADDON_LOADED", "PLAYER_LOGIN", "PLAYER_ENTERING_WORLD", "PLAYER_UPDATE_RESTING" }) do
    pcall(frame.RegisterEvent, frame, e)
end
frame:SetScript("OnEvent", function(_, event, arg1)
    if event == "ADDON_LOADED" then
        if arg1 == addonName then initSaved() end
    elseif event == "PLAYER_LOGIN" then
        ns.Options_Init()
        ns.Minimap_Init()
    elseif event == "PLAYER_ENTERING_WORLD" then
        -- Login, /reload and zoning all land here: remember the state, never warn.
        wasResting = safe(IsResting) and true or false
        if wasResting then restStart = now() end
    elseif event == "PLAYER_UPDATE_RESTING" then
        onRestingChanged()
    end
end)

------------------------------------------------------------------------
-- Slash command
------------------------------------------------------------------------
SLASH_DIDYADOO1 = "/didya"
SLASH_DIDYADOO2 = "/didyadoo"
SlashCmdList.DIDYADOO = function(msg)
    local cmd = tostring(msg or ""):lower():match("^%s*(%S*)")
    if cmd == "" then
        ns.ToggleWindow()
    elseif cmd == "check" then
        ns.RunLeavingCheck(true)
    elseif cmd == "config" or cmd == "options" or cmd == "settings" then
        ns.OpenOptions()
    elseif cmd == "minimap" then
        ns.SetMinimapShown(not ns.MinimapShown())
        ns.Print(ns.MinimapShown() and "Minimap button shown." or "Minimap button hidden. Type /didya minimap to bring it back.")
    elseif cmd == "reset" then
        ns.ResetPositions()
        ns.ResetMinimapPosition()
        ns.Print("Window and button positions reset.")
    else
        ns.Print("Commands:")
        ns.Print("/didya - open or close the checklist")
        ns.Print("/didya check - run the leaving-town check now")
        ns.Print("/didya config - open settings")
        ns.Print("/didya minimap - show or hide the minimap button")
        ns.Print("/didya reset - reset window and button positions")
        ns.Print("/didya help - show this list")
    end
end
