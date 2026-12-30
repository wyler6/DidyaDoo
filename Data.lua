-- Static data and small shared helpers. Loaded first; every file shares the addon table `ns`.
local addonName, ns = ...

-- Run fn under pcall and return its results, or nothing if it is missing or errors.
-- Every WoW API call goes through this so one API change cannot break the addon.
function ns.safe(fn, ...)
    if type(fn) ~= "function" then return nil end
    return (function(ok, ...) if ok then return ... end end)(pcall(fn, ...))
end

-- Order and labels of the checks. Labels may be replaced per run (ammo says Arrows or Bullets).
ns.CheckOrder = {
    { id = "bags",     label = "Bags" },
    { id = "train",    label = "Train spells" },
    { id = "food",     label = "Food" },
    { id = "water",    label = "Water" },
    { id = "ammo",     label = "Ammo" },
    { id = "repair",   label = "Repair" },
    { id = "reagents", label = "Reagents" },
}

-- Defaults. Account-wide values live in DidyaDooDB, thresholds in DidyaDooCharDB.settings
-- (per character, because a mage and a hunter want different numbers).
ns.Defaults = {
    account = { sound = true, popupSeconds = 20, popupWhenAllGood = false, minimap = { hide = false, angle = 225 }, debug = false },
    char = {
        enabled = { bags = true, train = true, food = true, water = true, ammo = true, repair = true, reagents = true },
        minFreeSlots = 4, warnJunk = true, minFood = 20, minWater = 20, forLevel = true, repairPct = 70, -- minAmmo has no default: see ns.DefaultMinAmmo
        reagentMin = {},
    },
}

-- Hunters live on ammo; everyone else carries a bow or gun only for pulling. Used wherever the
-- per-character minAmmo setting is nil, so only an explicit user value is ever saved.
function ns.DefaultMinAmmo()
    local class = select(2, ns.safe(UnitClass, "player"))
    return class == "HUNTER" and 1000 or 200
end

-- Ranged weapon item subclass -> which projectile subclass it shoots.
-- Weapon class 2: subclass 2 bow, 18 crossbow, 3 gun. Projectile class 6: subclass 2 arrow, 3 bullet.
ns.AMMO_CLASS = 6
ns.AmmoFor = {
    [2]  = { sub = 2, label = "Arrows" },
    [18] = { sub = 2, label = "Arrows" },
    [3]  = { sub = 3, label = "Bullets" },
}

-- Mage-conjured water and food (Classic Era item IDs; 3772 and 1487 confirmed on Forever).
-- They are never "too low-level", see Checks.lua.
ns.Conjured = {
    [5350]  = true, -- Conjured Water
    [2288]  = true, -- Conjured Fresh Water
    [2136]  = true, -- Conjured Purified Water
    [3772]  = true, -- Conjured Spring Water
    [8077]  = true, -- Conjured Mineral Water
    [8078]  = true, -- Conjured Sparkling Water
    [8079]  = true, -- Conjured Crystal Water
    [5349]  = true, -- Conjured Muffin
    [1113]  = true, -- Conjured Bread
    [1114]  = true, -- Conjured Rye
    [1487]  = true, -- Conjured Pumpernickel
    [8075]  = true, -- Conjured Sourdough
    [8076]  = true, -- Conjured Sweet Roll
    [22895] = true, -- Conjured Cinnamon Roll
}

-- Reagents by class token. Edit freely: each entry is only required when the player knows ANY of
-- its spells, and the count is the sum of all listed items.
-- NOTE: item and spell IDs are Classic Era values. WoW Forever may differ; fix them here if a
-- reagent shows 0 when you have plenty, or an entry never shows up.
ns.Reagents = {
    MAGE = {
        { key = "arcanePowder", label = "Arcane Powder",        items = { 17020 }, spells = { 23028 }, min = 20 }, -- Arcane Brilliance
        { key = "teleport",     label = "Rune of Teleportation", items = { 17031 }, spells = { 3561, 3562, 3563, 3565, 3566, 3567 }, min = 5 },
        { key = "portals",      label = "Rune of Portals",      items = { 17032 }, spells = { 10059, 11416, 11417, 11418, 11419, 11420 }, min = 5 },
        { key = "lightFeather", label = "Light Feather",        items = { 17056 }, spells = { 130 }, min = 10 },   -- Slow Fall
    },
    PRIEST = {
        { key = "lightFeather", label = "Light Feather", items = { 17056 }, spells = { 1706 }, min = 10 },          -- Levitate
        { key = "candles",      label = "Candles",       items = { 17028, 17029 }, spells = { 21562, 27681, 27683 }, min = 20 }, -- Fortitude/Spirit/Shadow Protection
    },
    PALADIN = {
        { key = "divinity", label = "Symbol of Divinity", items = { 17033 }, spells = { 19752 }, min = 2 },         -- Divine Intervention
        { key = "kings",    label = "Symbol of Kings",    items = { 21177 }, spells = { 25782, 25894, 25895, 25890, 25898, 25899 }, min = 40 }, -- Greater Blessings
    },
    SHAMAN = {
        { key = "ankh", label = "Ankh", items = { 17030 }, spells = { 20608 }, min = 2 },                           -- Reincarnation
    },
    DRUID = {
        { key = "rebirth", label = "Rebirth seeds",         items = { 17034, 17035, 17036, 17037, 17038 }, spells = { 20484 }, min = 2 },
        { key = "wild",    label = "Wild Berries/Thornroot", items = { 17021, 17026 }, spells = { 21849 }, min = 10 }, -- Gift of the Wild
    },
    ROGUE = {
        { key = "flash",    label = "Flash Powder",    items = { 5140 }, spells = { 1856 }, min = 10 },             -- Vanish
        { key = "blinding", label = "Blinding Powder", items = { 5530 }, spells = { 2094 }, min = 5 },              -- Blind
    },
    WARLOCK = {
        { key = "shards", label = "Soul Shards", items = { 6265 }, spells = { 698, 6201, 693 }, min = 5 },          -- Summoning/Healthstone/Soulstone
    },
}

-- Saved-variable accessors (read at call time: the tables only exist after ADDON_LOADED).
function ns.DB() return DidyaDooDB or ns.Defaults.account end
function ns.Settings()
    local c = DidyaDooCharDB
    return (c and c.settings) or ns.Defaults.char
end

function ns.Print(msg)
    local line = "|cff33ff99Didya Doo|r: " .. tostring(msg)
    if DEFAULT_CHAT_FRAME and DEFAULT_CHAT_FRAME.AddMessage then
        DEFAULT_CHAT_FRAME:AddMessage(line)
    elseif print then
        print(line)
    end
end
