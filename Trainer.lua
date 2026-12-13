-- Class trainer scan (cached per character) and the spellbook's known-spell set.
-- Trainer API usage is copied from OneForAll's TrainerSpells.lua, which is proven on this client.
local addonName, ns = ...
local safe = ns.safe

local Trainer = {}
ns.Trainer = Trainer

local scanning = false      -- synchronous re-entry guard (restoring filters fires TRAINER_UPDATE)
local readThisVisit = false -- one read per trainer visit (see the notes below)
local scanTip
local knownCache -- name -> highest rank seen (0 for rankless); nil = rebuild

local function rankNumber(text) return tonumber(tostring(text or ""):match("%d+")) or 0 end

------------------------------------------------------------------------
-- Known spells
------------------------------------------------------------------------
local function addKnown(known, name, sub)
    if type(name) ~= "string" or name == "" then return end
    local r = rankNumber(sub)
    if known[name] == nil or r > known[name] then known[name] = r end
end

local function scanModern(known)
    local C = C_SpellBook
    if not (C and C.GetNumSpellBookSkillLines and C.GetSpellBookSkillLineInfo and C.GetSpellBookItemName) then return end
    local bank = (Enum and Enum.SpellBookSpellBank and Enum.SpellBookSpellBank.Player) or 0
    local lines = safe(C.GetNumSpellBookSkillLines) or 0
    for line = 1, lines do
        local li = safe(C.GetSpellBookSkillLineInfo, line)
        if type(li) == "table" then
            local first = li.itemIndexOffset or 0
            for i = first + 1, first + (li.numSpellBookItems or 0) do
                local name, sub = safe(C.GetSpellBookItemName, i, bank)
                if not name then -- some builds only fill the info table
                    local info = safe(C.GetSpellBookItemInfo, i, bank)
                    if type(info) == "table" then name, sub = info.name, info.subName end
                end
                addKnown(known, name, sub)
            end
        end
    end
end

local function scanLegacy(known)
    if not (GetNumSpellTabs and GetSpellTabInfo and GetSpellBookItemName) then return end
    local book = BOOKTYPE_SPELL or "spell"
    for tab = 1, safe(GetNumSpellTabs) or 0 do
        local _, _, offset, num = safe(GetSpellTabInfo, tab)
        for i = (offset or 0) + 1, (offset or 0) + (num or 0) do
            local name, sub = safe(GetSpellBookItemName, i, book)
            addKnown(known, name, sub)
        end
    end
end

-- Modern first, legacy if that found nothing.
function Trainer.Known()
    if knownCache then return knownCache end
    local known = {}
    pcall(scanModern, known)
    if next(known) == nil then pcall(scanLegacy, known) end
    knownCache = known
    return known
end

function Trainer.InvalidateKnown() knownCache = nil end

------------------------------------------------------------------------
-- Trainer scan. Notes on how and why (Forever client, learned from OneForAll's TrainerSpells.lua):
-- 1. Once per visit. Rescanning on every TRAINER_UPDATE froze the game for OneForAll users, so the
--    first non-empty read sets `readThisVisit`; TRAINER_SHOW and TRAINER_CLOSED clear it. The list
--    can be empty on TRAINER_SHOW, so the first TRAINER_UPDATE may be the one that reads.
-- 2. Spell IDs. Forever gives no rank text for trainer lines, so every rank of a spell has the same
--    name. The real spell behind a line is read from a hidden tooltip (SetTrainerService + GetSpell).
--    Rank text is kept only for display labels and unique cache keys.
-- 3. Only class trainers replace the cache. Weapon masters and pet trainers also pass
--    IsTradeskillTrainer() == false. A scan counts only if it has at least MIN_CLASS_ENTRIES lines
--    (a class trainer lists every rank up to level 60; weapon masters list fewer than 15) and at
--    least MIN_KNOWN_MATCHES line names are in the player's spellbook (our own class trainer lists
--    our known spells as "used"; pet abilities and weapon skills are not in the player spellbook).
-- 4. Return layout. Forever's GetTrainerServiceInfo(i) returns name, status, icon file ID (no rank
--    text); Classic returns name, rank, status. readServices accepts either: status is whichever of
--    the 2nd or 3rd return is available / unavailable / used / header (checked in that order).
--    Learned lines report level 0 on Forever, so same-name ranks are ordered by (level, cost, spell ID):
--    cost rises with rank. Cache format 2 holds the corrected status and rank; older caches (the
--    status was an icon number) are ignored until the next class trainer visit.
-- 5. Learned = status "used" at scan time, or the spell ID is known (IsSpellKnown / IsPlayerSpell,
--    plus SUPERSEDED), or a higher rank of the same name is learned that way. On Forever the lower
--    ranks of a spell test false with IsSpellKnown once a higher rank is learned, and ranks trained
--    in the same visit as the scan are only known by their highest ID afterward.
--    Lines with no spell ID fall back to the spellbook name and rank.
-- 6. Blocked. A line that is "unavailable" although the player already has its level is held back by
--    something else (usually a missing talent, like Pyroblast). Its NAME goes in trainer.blocked and
--    is never reported as trainable or as "next at level". Every scan recomputes the set.
------------------------------------------------------------------------
local MIN_CLASS_ENTRIES = 20
local MIN_KNOWN_MATCHES = 2

local STATUS = { available = true, unavailable = true, used = true, header = true }

local function serviceSpellID(i)
    if not scanTip then
        local ok, tip = pcall(CreateFrame, "GameTooltip", "DidyaDooScanTip", nil, "GameTooltipTemplate")
        if not ok then return nil end
        scanTip = tip
    end
    local id
    pcall(function()
        scanTip:SetOwner(UIParent, "ANCHOR_NONE")
        scanTip:SetTrainerService(i)
        id = select(2, scanTip:GetSpell())
        scanTip:Hide()
    end)
    return tonumber(id)
end

-- Read every non-header line. The default filters hide "used" (already learned) and often
-- "unavailable" lines, so those filters are switched on for the read and only the ones we
-- changed are switched back. The client wants explicit true/false here.
local function readServices()
    local entries = {}
    for i = 1, safe(GetNumTrainerServices) or 0 do
        local r = { safe(GetTrainerServiceInfo, i) }
        local name, rank, category = r[1], "", nil
        if STATUS[r[2]] then
            category = r[2] -- Forever: name, status, icon
        elseif STATUS[r[3]] then
            category, rank = r[3], r[2] or "" -- Classic: name, rank, status
        end
        if type(rank) ~= "string" then rank = "" end
        if name and category ~= "header" then
            local level = tonumber((safe(GetTrainerServiceLevelReq, i))) or 0
            local cost = tonumber((safe(GetTrainerServiceCost, i))) or 0
            entries[#entries + 1] = { name = name, rank = rank, level = level, cost = cost,
                                      status = category, spellID = serviceSpellID(i) }
        end
    end
    return entries
end

-- With no rank text, ranks of one spell look identical. Number them by level, then cost, then spell ID
-- (lowest = rank 1; learned lines report level 0 on Forever)
-- and label them "Rank N": display and unique keys only; learned-ness uses spell IDs.
local function fixRanks(entries)
    local groups = {}
    for _, e in ipairs(entries) do
        e.rankNum = rankNumber(e.rank)
        if e.rank == "" or e.rankNum == 0 then
            groups[e.name] = groups[e.name] or {}
            table.insert(groups[e.name], e)
        end
    end
    for _, g in pairs(groups) do
        if #g > 1 then
            table.sort(g, function(a, b)
                if a.level ~= b.level then return a.level < b.level end
                if a.cost ~= b.cost then return a.cost < b.cost end
                return (a.spellID or math.huge) < (b.spellID or math.huge)
            end)
            for n, e in ipairs(g) do
                if e.rankNum == 0 then e.rankNum = n; e.rank = "Rank " .. n end
            end
        end
    end
end

function Trainer.Scan()
    if scanning then return false end
    if (safe(GetNumTrainerServices) or 0) == 0 then return false end -- list not filled yet
    readThisVisit = true
    if safe(IsTradeskillTrainer) then return false end -- profession trainer: not our business

    scanning = true
    local changed = {}
    if GetTrainerServiceTypeFilter and SetTrainerServiceTypeFilter then
        for _, t in ipairs({ "available", "unavailable", "used" }) do
            local ok, on = pcall(GetTrainerServiceTypeFilter, t)
            if ok and not (on == true or on == 1) and pcall(SetTrainerServiceTypeFilter, t, true) then
                changed[#changed + 1] = t
            end
        end
    end
    local ok, entries = pcall(readServices)
    for _, t in ipairs(changed) do pcall(SetTrainerServiceTypeFilter, t, false) end
    scanning = false
    if not ok or #entries < MIN_CLASS_ENTRIES then return false end

    knownCache = nil -- the spellbook may have changed since it was cached
    local known, matches, seen = Trainer.Known(), 0, {}
    for _, e in ipairs(entries) do
        if known[e.name] ~= nil and not seen[e.name] then seen[e.name] = true; matches = matches + 1 end
    end
    if matches < MIN_KNOWN_MATCHES then return false end

    fixRanks(entries)
    local level = safe(UnitLevel, "player") or 0
    local spells, blocked = {}, {}
    for _, e in ipairs(entries) do
        spells[e.name .. "|" .. e.rank] = e
        if e.status == "unavailable" and e.level <= level then blocked[e.name] = true end
    end
    local db = DidyaDooCharDB
    if type(db) ~= "table" then return false end
    db.trainer = { format = 2, scannedAt = (time and time()) or 0, scanLevel = level, blocked = blocked, spells = spells }
    return true
end

function Trainer.HasCache()
    local t = DidyaDooCharDB and DidyaDooCharDB.trainer
    return type(t) == "table" and t.format == 2 and type(t.spells) == "table"
end

-- Spells the spellbook drops once a later spell is learned: id -> the later spell's id
-- (from OneForAll's TrainerSpells.lua). Without this a druid with Dire Bear Form is told to train Bear Form.
local SUPERSEDED = { [5487] = 9634 } -- Bear Form -> Dire Bear Form

local function spellKnownByID(id)
    local ok, yes = pcall(IsSpellKnown or function() end, id)
    if ok and yes then return true end
    if IsPlayerSpell then
        ok, yes = pcall(IsPlayerSpell, id)
        if ok and yes then return true end
    end
    if SUPERSEDED[id] then return spellKnownByID(SUPERSEDED[id]) end
    return false
end

local function isLearned(e, known)
    if e.status == "used" then return true end
    if e.spellID then return spellKnownByID(e.spellID) end
    return known[e.name] ~= nil and known[e.name] >= (e.rankNum or 0)
end

-- Entries that are not learned yet. Returns trainable-now list (by level, name), their total
-- cost, and the lowest level among later untrained entries (nil if none).
function Trainer.Trainable()
    local list, cost, nextLevel = {}, 0, nil
    if not Trainer.HasCache() then return list, cost, nextLevel end
    local t = DidyaDooCharDB.trainer
    local blocked = t.blocked or {}
    local known = Trainer.Known()
    local level = safe(UnitLevel, "player") or 0
    -- Highest rank per name that is learned directly; any lower rank counts as learned too.
    local maxLearned = {}
    for _, e in pairs(t.spells) do
        if (e.rankNum or 0) > 0 and (e.status == "used" or (e.spellID and spellKnownByID(e.spellID)))
            and (e.rankNum > (maxLearned[e.name] or 0)) then
            maxLearned[e.name] = e.rankNum
        end
    end
    for _, e in pairs(t.spells) do
        -- A blocked name hides only ranks the trainer did not offer. A rank that was "available" at
        -- the visit is still reported: if ranks must be trained in order, the next one is "available"
        -- while the one after it is "unavailable" at a level already reached.
        if not (blocked[e.name] and e.status ~= "available") and not isLearned(e, known)
            and not ((e.rankNum or 0) > 0 and (e.rankNum < (maxLearned[e.name] or 0))) then
            if (e.level or 0) <= level then
                list[#list + 1] = e
                cost = cost + (e.cost or 0)
            elseif not nextLevel or e.level < nextLevel then
                nextLevel = e.level
            end
        end
    end
    table.sort(list, function(a, b)
        if a.level ~= b.level then return a.level < b.level end
        if a.name ~= b.name then return a.name < b.name end
        return (a.rankNum or 0) < (b.rankNum or 0)
    end)
    return list, cost, nextLevel
end

------------------------------------------------------------------------
-- Events (LEARNED_SPELL_IN_TAB does not exist on Forever; the pcall'd RegisterEvent skips it)
------------------------------------------------------------------------
local frame = CreateFrame("Frame")
for _, e in ipairs({ "TRAINER_SHOW", "TRAINER_UPDATE", "TRAINER_CLOSED", "SPELLS_CHANGED", "LEARNED_SPELL_IN_TAB" }) do
    pcall(frame.RegisterEvent, frame, e)
end
frame:SetScript("OnEvent", function(_, event)
    if event == "TRAINER_SHOW" then
        readThisVisit = false
        pcall(Trainer.Scan)
    elseif event == "TRAINER_UPDATE" then
        if not readThisVisit then pcall(Trainer.Scan) end
    elseif event == "TRAINER_CLOSED" then
        readThisVisit = false
    else
        knownCache = nil
    end
end)
