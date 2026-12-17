-- Pure check logic. Each check is { id, label, run = function(settings) -> { state, detail [, label] } }.
-- state: "ok" | "missed" | "unknown" (cannot tell yet, not counted as forgotten) | "na" (not for this character).
local addonName, ns = ...
local safe = ns.safe
local D = ns.Defaults.char

local function opt(settings, key)
    local v = settings and settings[key]
    if v == nil and key == "minAmmo" then return ns.DefaultMinAmmo() end
    if v == nil then v = D[key] end
    return v
end

local function plural(n, one, many) return n == 1 and one or many end

------------------------------------------------------------------------
-- Money text: coin textures where the client offers them, else "1g 2s 3c".
------------------------------------------------------------------------
function ns.Money(copper)
    copper = math.floor(tonumber(copper) or 0)
    local fn = GetCoinTextureString or GetMoneyString
    if fn then
        local s = safe(fn, copper)
        if type(s) == "string" then return s end
    end
    local g, s, c = math.floor(copper / 10000), math.floor(copper / 100) % 100, copper % 100
    local parts = {}
    if g > 0 then parts[#parts + 1] = g .. "g" end
    if s > 0 then parts[#parts + 1] = s .. "s" end
    if c > 0 or #parts == 0 then parts[#parts + 1] = c .. "c" end
    return table.concat(parts, " ")
end

------------------------------------------------------------------------
-- API wrappers (resolved at call time; modern C_ namespaces first, legacy globals as fallback)
------------------------------------------------------------------------
local function spellName(id)
    local C = C_Spell
    if C and C.GetSpellName then
        local n = safe(C.GetSpellName, id)
        if type(n) == "string" then return n end
    end
    if C and C.GetSpellInfo then
        local info = safe(C.GetSpellInfo, id)
        if type(info) == "table" and info.name then return info.name end
    end
    local n = safe(GetSpellInfo, id)
    if type(n) == "string" then return n end
end
ns.SpellName = spellName

local function itemInfo(id) -- name, ..., 11th = sell price
    return safe((C_Item and C_Item.GetItemInfo) or GetItemInfo, id)
end
local function itemInstant(id) -- itemID, type, subType, equipLoc, icon, classID, subClassID
    return safe((C_Item and C_Item.GetItemInfoInstant) or GetItemInfoInstant, id)
end
local function itemSpell(id)
    return (safe((C_Item and C_Item.GetItemSpell) or GetItemSpell, id))
end
local function itemCount(id)
    return safe((C_Item and C_Item.GetItemCount) or GetItemCount, id) or 0
end

local function bagSlots(bag)
    return safe((C_Container and C_Container.GetContainerNumSlots) or GetContainerNumSlots, bag) or 0
end

-- Normalized item at a bag slot: { itemID, stackCount, quality, hasNoValue, hyperlink } or nil.
local function itemAt(bag, slot)
    local C = C_Container
    if C and C.GetContainerItemInfo then
        local info = safe(C.GetContainerItemInfo, bag, slot)
        if type(info) == "table" and info.itemID then return info end
        return nil
    end
    -- legacy tuple: icon, count, locked, quality, readable, lootable, link, filtered, noValue, itemID
    local icon, count, _, quality, _, _, link, _, noValue, id = safe(GetContainerItemInfo, bag, slot)
    if icon and id then
        return { itemID = id, stackCount = count, quality = quality, hasNoValue = noValue, hyperlink = link }
    end
end

local function forEachBagItem(fn)
    for bag = 0, NUM_BAG_SLOTS or 4 do
        for slot = 1, bagSlots(bag) do
            local info = itemAt(bag, slot)
            if info then fn(info, bag, slot) end
        end
    end
end
ns.ForEachBagItem = forEachBagItem

------------------------------------------------------------------------
-- bags
------------------------------------------------------------------------
local function bagsCheck(settings)
    -- Only general-purpose bags (family 0) count as free space: a quiver or soul bag
    -- with empty slots cannot hold loot.
    local free = 0
    for bag = 0, NUM_BAG_SLOTS or 4 do
        local f, family = safe((C_Container and C_Container.GetContainerNumFreeSlots) or GetContainerNumFreeSlots, bag)
        if f and (family or 0) == 0 then free = free + f end
    end
    local junkCount, junkValue = 0, 0
    forEachBagItem(function(info)
        if info.quality == 0 and not info.hasNoValue then
            local price = select(11, itemInfo(info.hyperlink or info.itemID))
            if type(price) == "number" and price > 0 then
                local n = info.stackCount or 1
                junkCount, junkValue = junkCount + n, junkValue + price * n
            end
        end
    end)

    local want = opt(settings, "minFreeSlots")
    local lowSpace = free < want
    local junk = junkCount > 0 and opt(settings, "warnJunk")
    local junkText = junkCount .. " junk " .. plural(junkCount, "item", "items") .. " worth " .. ns.Money(junkValue)
    local slotText = free .. " free " .. plural(free, "slot", "slots")
    if lowSpace then slotText = slotText .. " (want " .. want .. ")" end
    local detail
    if lowSpace or junk then
        detail = slotText .. (junk and (" \194\183 " .. junkText) or "")
    else
        detail = slotText .. (junkCount == 0 and ", no junk" or "")
    end
    return { state = (lowSpace or junk) and "missed" or "ok", detail = detail }
end

------------------------------------------------------------------------
-- food / water: by the spell the item uses, not by item ID, so every conjured or bought
-- food counts. Names are localized by asking the client for spells 433 (Food), 430 (Drink).
------------------------------------------------------------------------
-- Vendor food and water come in tiers by required level. With the "for my level" setting an item
-- counts only if its required level is at least the player's tier (the highest tier <= level),
-- so conjured or higher-level items count and starter food at level 60 does not.
local FOOD_TIERS = { 1, 5, 15, 25, 35, 45 }
local function playerTier()
    local level = safe(UnitLevel, "player")
    if type(level) ~= "number" or level < 1 then return 1 end
    local tier = 1
    for _, t in ipairs(FOOD_TIERS) do
        if t <= level then tier = t end
    end
    return tier
end

local function consumableCheck(settings, spellID, want, noun)
    local names, any = {}, false
    for _, id in ipairs({ spellID, 43180 }) do -- 43180 = Refreshment (counts for both)
        local n = spellName(id)
        if n then names[n] = true; any = true end
    end
    if not any then return { state = "unknown", detail = "Spell names not available yet." } end
    local forLevel = opt(settings, "forLevel") ~= false
    local tier = forLevel and playerTier()
    local total, tooLow, cache, minCache = 0, 0, {}, {}
    forEachBagItem(function(info)
        local id = info.itemID
        local sn = cache[id]
        if sn == nil then sn = itemSpell(id) or false; cache[id] = sn end -- nil for uncached items: just not counted
        if sn and names[sn] then
            local n = info.stackCount or 1
            local low = false
            if forLevel then
                local minLevel = minCache[id]
                if minLevel == nil then
                    minLevel = select(5, itemInfo(info.hyperlink or id)) or false
                    minCache[id] = minLevel
                end
                -- not a number (item not cached by the client): benefit of the doubt, it counts
                low = type(minLevel) == "number" and minLevel < tier
            end
            if low then tooLow = tooLow + n else total = total + n end
        end
    end)
    local detail = total .. " / " .. want
    if tooLow > 0 then detail = detail .. " \194\183 " .. tooLow .. " too low-level" end
    return { state = total < want and "missed" or "ok", detail = detail }
end

local function foodCheck(settings) return consumableCheck(settings, 433, opt(settings, "minFood"), "food") end
local function waterCheck(settings)
    local max = safe(UnitPowerMax, "player", 0)
    if not (type(max) == "number" and max > 0) then return { state = "na", detail = "" } end
    return consumableCheck(settings, 430, opt(settings, "minWater"), "water")
end

------------------------------------------------------------------------
-- ammo
------------------------------------------------------------------------
local function ammoCheck(settings)
    local rangedID = safe(GetInventoryItemID, "player", INVSLOT_RANGED or 18)
    if not rangedID then return { state = "na", detail = "" } end
    local _, _, _, _, _, class, sub = itemInstant(rangedID)
    if class == nil then return { state = "unknown", detail = "Ranged weapon not loaded yet." } end
    local kind = class == 2 and ns.AmmoFor[sub]
    if not kind then return { state = "na", detail = "" } end -- wand, thrown, etc.

    local total = 0
    forEachBagItem(function(info) -- all bags, including quivers and ammo pouches
        local _, _, _, _, _, c, s = itemInstant(info.itemID)
        if c == ns.AMMO_CLASS and s == kind.sub then total = total + (info.stackCount or 1) end
    end)
    local want = opt(settings, "minAmmo")
    local detail = total .. " / " .. want
    if total > 0 and not safe(GetInventoryItemID, "player", INVSLOT_AMMO or 0) then
        detail = detail .. " \194\183 none equipped"
    end
    return { state = total < want and "missed" or "ok", detail = detail, label = kind.label }
end

------------------------------------------------------------------------
-- repair
------------------------------------------------------------------------
local function repairCheck(settings)
    local lowest
    for slot = 1, 19 do
        local cur, max = safe(GetInventoryItemDurability, slot)
        if type(cur) == "number" and type(max) == "number" and max > 0 then
            local pct = cur / max * 100
            if not lowest or pct < lowest then lowest = pct end
        end
    end
    if not lowest then return { state = "ok", detail = "Nothing to repair" } end
    local want = opt(settings, "repairPct")
    -- floor, so 69.9% never reads as "70%" next to a "want 70%" miss
    local shown = math.floor(lowest + 0.0001)
    return {
        state = lowest < want and "missed" or "ok",
        detail = "Lowest item " .. shown .. "%" .. (lowest < want and (" (want " .. want .. "%)") or ""),
    }
end

------------------------------------------------------------------------
-- reagents
------------------------------------------------------------------------
local function reagentsCheck(settings)
    local class = select(2, safe(UnitClass, "player"))
    local entries = class and ns.Reagents[class]
    if not entries then return { state = "na", detail = "" } end
    local known = ns.Trainer.Known()
    local overrides = settings and settings.reagentMin or {}

    local parts, missed = {}, false
    for _, e in ipairs(entries) do
        local required = false
        for _, id in ipairs(e.spells) do
            local n = spellName(id)
            if n and known[n] then required = true; break end
        end
        if required then
            local have = 0
            for _, id in ipairs(e.items) do have = have + (tonumber(itemCount(id)) or 0) end
            local min = tonumber(overrides[e.key]) or e.min
            local name = itemInfo(e.items[1])
            if type(name) ~= "string" then name = e.label end
            parts[#parts + 1] = name .. " " .. have .. "/" .. min
            if have < min then missed = true end
        end
    end
    if #parts == 0 then return { state = "na", detail = "" } end
    return { state = missed and "missed" or "ok", detail = table.concat(parts, " \194\183 ") }
end

------------------------------------------------------------------------
-- train (the scan itself lives in Trainer.lua)
------------------------------------------------------------------------
local function trainCheck(settings)
    local T = ns.Trainer
    if not T.HasCache() then
        return { state = "unknown", detail = "Visit your class trainer once so I can learn its list." }
    end
    local list, cost, nextLevel = T.Trainable()
    if #list == 0 then
        return { state = "ok", detail = "Nothing new to train" .. (nextLevel and (" (next at level " .. nextLevel .. ")") or "") }
    end
    local names = {}
    for i = 1, math.min(2, #list) do
        local e = list[i]
        names[i] = e.name .. ((e.rank and e.rank ~= "") and (" (" .. e.rank .. ")") or "")
    end
    if #list > 2 then names[#names + 1] = "+" .. (#list - 2) .. " more" end
    local detail = #list .. " ready: " .. table.concat(names, ", ")
    if cost > 0 then detail = detail .. " \194\183 costs " .. ns.Money(cost) end
    return { state = "missed", detail = detail }
end

------------------------------------------------------------------------
-- registry
------------------------------------------------------------------------
local runners = {
    bags = bagsCheck, train = trainCheck, food = foodCheck, water = waterCheck,
    ammo = ammoCheck, repair = repairCheck, reagents = reagentsCheck,
}
ns.Checks = {}
for i, c in ipairs(ns.CheckOrder) do
    ns.Checks[i] = { id = c.id, label = c.label, run = runners[c.id] }
end

-- Ordered results of every enabled check: { id, label, state, detail }.
function ns.RunChecks()
    local settings = ns.Settings()
    local out = {}
    for _, c in ipairs(ns.Checks) do
        local enabled = settings.enabled
        if not (type(enabled) == "table" and enabled[c.id] == false) then
            local ok, r = pcall(c.run, settings)
            if not ok or type(r) ~= "table" then r = { state = "unknown", detail = "Could not check." } end
            out[#out + 1] = { id = c.id, label = r.label or c.label, state = r.state, detail = r.detail or "" }
        end
    end
    return out
end
