-- Events, saved-variable defaults, the leaving-town trigger and the slash command.
-- Leaving town: the player is "in town" after using a merchant, trainer, flight master, mailbox,
-- bank or auction house. Every TICK seconds (and on zone events) we compare the position and
-- subzone with the town point; walking out of the town's area, or changing zone, confirms after
-- LEAVE_DELAY and runs the checks. In a capital city only leaving the city counts.
-- Globals written by this addon (and nothing else): SLASH_DIDYADOO1/2, SlashCmdList.DIDYADOO,
-- DidyaDooDB, DidyaDooCharDB, the frames DidyaDooPopup / DidyaDooFrame (UI.lua) and the hidden
-- tooltip DidyaDooScanTip (Trainer.lua) and the button DidyaDooMinimapButton (Minimap.lua).
-- Never replace a Blizzard global or table: that taints secure code.
local addonName, ns = ...
local safe = ns.safe

local LEAVE_DELAY = 1.5   -- wait and re-confirm before acting (ignores flicker)
local COOLDOWN = 60       -- seconds between popups
local TICK = 2            -- seconds between position checks
local NEAR_YARDS = 100    -- a subzone change counts as leaving only this far from the last in-town point
local FAR_YARDS = 200     -- when the town's subzone has no name, this far from the in-town point is leaving

local visit               -- nil, or { zone, sub, x, y, inst, city }
local pending = false     -- a leave confirmation timer is running
local lastPopup           -- GetTime() of the last popup

-- Stormwind, Orgrimmar, Ironforge, Thunder Bluff, Darnassus, Undercity (Classic Era uiMapIDs;
-- 1453 and 1456 confirmed on Forever). Custom Forever cities can be added here.
local CITY_MAPS = { [1453] = true, [1454] = true, [1455] = true, [1456] = true, [1457] = true, [1458] = true }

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
-- Returns true when the popup was shown.
function ns.RunLeavingCheck(force)
    local results = ns.RunChecks()
    local missed = 0
    for _, r in ipairs(results) do if r.state == "missed" then missed = missed + 1 end end
    if missed > 0 or force or ns.DB().popupWhenAllGood then
        lastPopup = now()
        ns.ShowPopup(results)
        return true
    end
    return false
end

local function dprint(msg)
    if DidyaDooDB and DidyaDooDB.debug then ns.Print(msg) end
end

-- Player position in yards: x, y, instance, or nil when unknown.
local function getPos()
    local y, x, _, inst = safe(UnitPosition, "player")
    if type(x) == "number" and type(y) == "number" then return x, y, inst end
    if C_Map then
        local px, py, pinst = safe(function()
            local m = C_Map.GetBestMapForUnit("player")
            local p = m and C_Map.GetPlayerMapPosition(m, "player")
            if not p then return nil end
            local cont, wp = C_Map.GetWorldPosFromMapPos(m, p)
            if not wp then return nil end
            local wx, wy = wp:GetXY()
            return wx, wy, cont
        end)
        if type(px) == "number" and type(py) == "number" then return px, py, pinst end
    end
    return nil
end

local function distance(x1, y1, x2, y2)
    local dx, dy = x1 - x2, y1 - y2
    return math.sqrt(dx * dx + dy * dy)
end

local function zoneNames()
    return safe(GetZoneText) or "", safe(GetSubZoneText) or ""
end

local function townName(zone, sub)
    if sub ~= "" then return zone .. " - " .. sub end
    return zone
end

-- True in a capital city: the best map (or a parent, up to 5 steps) is in CITY_MAPS, or the zone
-- text equals a city map's name (localized fallback; the best map can come back as the continent).
local function isCity()
    if not C_Map then return false end
    local m = safe(C_Map.GetBestMapForUnit, "player")
    for _ = 1, 5 do
        if not m then break end
        if CITY_MAPS[m] then return true end
        local info = safe(C_Map.GetMapInfo, m)
        m = type(info) == "table" and info.parentMapID or nil
    end
    local zone = safe(GetZoneText)
    if zone and zone ~= "" then
        for id in pairs(CITY_MAPS) do
            local info = safe(C_Map.GetMapInfo, id)
            if type(info) == "table" and info.name == zone then return true end
        end
    end
    return false
end

-- Start or refresh a town visit (a service was used).
local function markTown(reason)
    local zone, sub = zoneNames()
    if not visit then
        visit = {}
        visit.city = isCity()
        dprint("In town: " .. townName(zone, sub) .. " (" .. reason .. (visit.city and ", city" or "") .. ")")
    end
    visit.zone, visit.sub = zone, sub
    visit.city = isCity()
    visit.x, visit.y, visit.inst = getPos()
end

-- Short reason if the player has left the visit's town, else nil. Assumes a visit.
local function leftReason()
    local zone, sub = zoneNames()
    if zone ~= visit.zone then return "left " .. visit.zone end
    local x, y, inst = getPos()
    local known = x ~= nil and visit.x ~= nil
    if known and inst ~= visit.inst then return "left " .. visit.zone end
    if visit.city then return nil end -- in a capital city only leaving the city counts
    if visit.sub ~= "" then
        if sub == visit.sub then
            visit.x, visit.y, visit.inst = x, y, inst -- the town point follows the player inside the subzone
            return nil
        end
        if known then
            local d = distance(x, y, visit.x, visit.y)
            if d > NEAR_YARDS then
                return string.format("left %s, %d yd away", visit.sub, math.floor(d + 0.5))
            end
            return nil
        end
        return "left " .. visit.sub
    end
    if known then
        local d = distance(x, y, visit.x, visit.y)
        if d > FAR_YARDS then return string.format("%d yd from town", math.floor(d + 0.5)) end
    end
    return nil
end

local function onLeftTown(why)
    visit = nil -- the visit is over whatever happens
    dprint("Left town: " .. why .. ".")
    if safe(UnitIsDeadOrGhost, "player") then dprint("No popup: dead."); return end
    if lastPopup and now() - lastPopup < COOLDOWN then
        dprint(string.format("No popup: shown %d s ago.", math.floor(now() - lastPopup)))
        return
    end
    if not ns.RunLeavingCheck(false) then dprint("Nothing missed.") end
end

local function confirm()
    pending = false
    if not visit then return end
    local why = leftReason()
    if not why then return end -- flicker: back in town
    onLeftTown(why)
end

local function evaluate()
    if not visit or pending then return end
    if safe(UnitIsDeadOrGhost, "player") then
        visit = nil
        dprint("Town visit dropped: dead.")
        return
    end
    if not leftReason() then return end
    pending = true
    C_Timer.After(LEAVE_DELAY, confirm)
end

local EVENTS = { "ADDON_LOADED", "PLAYER_LOGIN", "PLAYER_ENTERING_WORLD",
    "ZONE_CHANGED", "ZONE_CHANGED_INDOORS", "ZONE_CHANGED_NEW_AREA" }
local SERVICE_EVENTS = {
    MERCHANT_SHOW = "merchant", TRAINER_SHOW = "trainer", TAXIMAP_OPENED = "flight master",
    MAIL_SHOW = "mailbox", BANKFRAME_OPENED = "bank", AUCTION_HOUSE_SHOW = "auction house",
}

local frame = CreateFrame("Frame")
for _, e in ipairs(EVENTS) do pcall(frame.RegisterEvent, frame, e) end
for e in pairs(SERVICE_EVENTS) do pcall(frame.RegisterEvent, frame, e) end

local function startTicker()
    if C_Timer and C_Timer.NewTicker then
        C_Timer.NewTicker(TICK, evaluate)
    else
        local acc = 0
        frame:SetScript("OnUpdate", function(_, elapsed)
            acc = acc + (elapsed or 0)
            if acc >= TICK then acc = 0; evaluate() end
        end)
    end
end

frame:SetScript("OnEvent", function(_, event, arg1)
    if event == "ADDON_LOADED" then
        if arg1 == addonName then initSaved() end
    elseif event == "PLAYER_LOGIN" then
        ns.Options_Init()
        ns.Minimap_Init()
        startTicker()
    elseif event == "PLAYER_ENTERING_WORLD" then
        -- Login, /reload and zoning all land here: start over, never warn.
        visit = nil
    elseif SERVICE_EVENTS[event] then
        markTown(SERVICE_EVENTS[event])
    else
        evaluate() -- the ZONE_CHANGED family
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
    elseif cmd == "debug" then
        local db = ns.DB()
        db.debug = not db.debug
        ns.Print(db.debug and "Debug on." or "Debug off.")
        if db.debug then
            if visit then
                local s
                if visit.city then
                    s = "In town: " .. visit.zone .. " (city)"
                else
                    s = "In town: " .. townName(visit.zone, visit.sub)
                    local x, y = getPos()
                    if x and visit.x then
                        s = s .. string.format(" (%d yd from town point)", math.floor(distance(x, y, visit.x, visit.y) + 0.5))
                    end
                end
                ns.Print(s)
            else
                ns.Print("Not in town.")
            end
        end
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
        ns.Print("/didya debug - show what the leaving-town check sees")
        ns.Print("/didya reset - reset window and button positions")
        ns.Print("/didya help - show this list")
    end
end
