"""Logic tests for DidyaDoo on real Lua 5.1 (lupa) with a mocked WoW API.

Loads the real .toc-listed Lua files in order. Run from the repo root:
    "C:\\Users\\<you>\\AppData\\Local\\Programs\\Python\\Python310\\python.exe" -I tools\\test_didyadoo.py
"""
import os
import sys
import traceback

from lupa import lua51

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PRELUDE = r"""
-- Mock frames: only the methods the addon uses exist, so a wrong call fails the test.
local function newFrame(ftype, name, parent, tmpl)
  local f = { _type = ftype, _name = name, _parent = parent, _tmpl = tmpl, _points = {}, _shown = true,
              _events = {}, _scripts = {}, text = "", checked = false }
  function f:SetPoint(p, rel, rp, x, y) self._points[#self._points + 1] = { p, rel, rp, x, y } end
  function f:ClearAllPoints() self._points = {} end
  function f:GetPoint() local p = self._points[1]; if not p then return nil end; return p[1], p[2], p[3], p[4], p[5] end
  function f:SetFrameStrata(s) self.strata = s end
  function f:SetFrameLevel(l) self.level = l end
  function f:RegisterForClicks(...) self.clicks = { ... } end
  function f:SetHighlightTexture(t) self.highlight = t end
  function f:LockHighlight() self.locked = true end
  function f:UnlockHighlight() self.locked = false end
  function f:SetTexCoord(...) self.coords = { ... } end
  function f:GetWidth() return self.width or 0 end
  function f:GetCenter() return 500, 400 end
  function f:GetEffectiveScale() return 1 end
  function f:Show() self._shown = true end
  function f:Hide() self._shown = false end
  function f:SetShown(s) self._shown = s and true or false end
  function f:IsShown() return self._shown end
  function f:SetSize(w, h) self.width, self.height = w, h end
  function f:SetWidth(w) self.width = w end
  function f:SetHeight(h) self.height = h end
  function f:GetStringHeight() return 12 * (1 + math.floor(#tostring(self.text) / 60)) end
  function f:SetScript(n, fn) self._scripts[n] = fn end
  function f:RegisterEvent(e) self._events[e] = true end
  function f:UnregisterEvent(e) self._events[e] = nil end
  function f:SetMovable() end
  function f:EnableMouse() end
  function f:SetClampedToScreen() end
  function f:RegisterForDrag() end
  function f:StartMoving() self._moving = true end
  function f:StopMovingOrSizing() self._moving = false end
  function f:SetBackdrop() end
  function f:SetText(t) self.text = t end
  function f:GetText() return self.text end
  function f:SetWordWrap() end
  function f:SetJustifyH() end
  function f:SetTextColor() end
  function f:SetTexture(t) self.texture = t end
  function f:SetChecked(c) self.checked = c end
  function f:GetChecked() return self.checked end
  function f:SetAutoFocus() end
  function f:SetMaxLetters() end
  function f:ClearFocus() end
  function f:CreateFontString(n, layer, tmpl2) local t = newFrame("FontString", n, self, tmpl2); T.frames[#T.frames + 1] = t; return t end
  function f:CreateTexture(n, layer) local t = newFrame("Texture", n, self); T.frames[#T.frames + 1] = t; return t end
  return f
end

local ITEMS = {
  [100] = { name = "Grey Fang", quality = 0, price = 5 },
  [101] = { name = "Grey Worthless", quality = 0, price = 0, noValue = true },
  [102] = { name = "Grey Zero", quality = 0, price = 0 },
  [200] = { name = "Bread", quality = 1, price = 1, spell = "Food", minLevel = 20 },
  [201] = { name = "Spring Water", quality = 1, price = 1, spell = "Drink", minLevel = 20 },
  [210] = { name = "Water L1", quality = 1, price = 1, spell = "Drink", minLevel = 1 },
  [211] = { name = "Water L5", quality = 1, price = 1, spell = "Drink", minLevel = 5 },
  [212] = { name = "Water L25", quality = 1, price = 1, spell = "Drink", minLevel = 25 },
  [213] = { name = "Water L35", quality = 1, price = 1, spell = "Drink", minLevel = 35 },
  [214] = { name = "Water L55", quality = 1, price = 1, spell = "Drink", minLevel = 55 },
  [215] = { name = "Water Uncached", quality = 1, price = 1, spell = "Drink", uncached = true },
  [216] = { name = "Bread L1", quality = 1, price = 1, spell = "Food", minLevel = 1 },
  [217] = { name = "Bread L45", quality = 1, price = 1, spell = "Food", minLevel = 45 },
  [202] = { name = "Healing Potion", quality = 1, price = 9, spell = "Healing Potion" },
  [203] = { name = "Conjured Feast", quality = 1, price = 1, spell = "Refreshment", minLevel = 20 },
  [300] = { name = "Rough Arrow", quality = 1, price = 1, class = 6, sub = 2, minLevel = 10 },
  [301] = { name = "Rough Bullet", quality = 1, price = 1, class = 6, sub = 3, minLevel = 10 },
  [302] = { name = "Starter Arrow", quality = 1, price = 1, class = 6, sub = 2, minLevel = 0 },
  [303] = { name = "Sharp Arrow", quality = 1, price = 1, class = 6, sub = 2, minLevel = 10 },
  [304] = { name = "Razor Arrow", quality = 1, price = 1, class = 6, sub = 2, minLevel = 25 },
  [305] = { name = "Jagged Arrow", quality = 1, price = 1, class = 6, sub = 2, minLevel = 40 },
  [306] = { name = "Solid Shot", quality = 1, price = 1, class = 6, sub = 3, minLevel = 25 },
  [307] = { name = "Heavy Shot", quality = 1, price = 1, class = 6, sub = 3, minLevel = 10 },
  [308] = { name = "Accurate Slug", quality = 1, price = 1, class = 6, sub = 3, minLevel = 40 },
  [218] = { name = "Water L0", quality = 1, price = 1, spell = "Drink", minLevel = 0 },
  [400] = { name = "Short Bow", quality = 1, price = 1, class = 2, sub = 2 },
  [401] = { name = "Rifle", quality = 1, price = 1, class = 2, sub = 3 },
  [402] = { name = "Wand", quality = 1, price = 1, class = 2, sub = 19 },
  [403] = { name = "Crossbow", quality = 1, price = 1, class = 2, sub = 18 },
  [5350] = { name = "Conjured Water", quality = 1, price = 0, spell = "Drink", minLevel = 1 },
  [2288] = { name = "Conjured Fresh Water", quality = 1, price = 0, spell = "Drink", minLevel = 5 },
  [3772] = { name = "Conjured Spring Water", quality = 1, price = 0, spell = "Drink", minLevel = 25 },
  [8077] = { name = "Conjured Mineral Water", quality = 1, price = 0, spell = "Drink", minLevel = 35 },
  [8078] = { name = "Conjured Sparkling Water", quality = 1, price = 0, spell = "Drink", minLevel = 45 },
  [1487] = { name = "Conjured Pumpernickel", quality = 1, price = 0, spell = "Food", minLevel = 25 },
  [17020] = { name = "Arcane Powder", quality = 1, price = 1 },
}
local function idOf(x) if type(x) == "number" then return x end; return tonumber(tostring(x):match("%d+")) end

function fresh()
  T = { chat = {}, timers = {}, frames = {}, now = 1000, sounds = 0, resting = false, dead = false,
        class = "MAGE", level = 20, mana = 100, equip = {}, dur = {}, book = {}, spellNames = { [433] = "Food", [430] = "Drink" },
        bags = {}, ns = {}, setCalls = {} }
  for _, n in ipairs({ "DidyaDooPopup", "DidyaDooFrame", "DidyaDooDB", "DidyaDooCharDB" }) do _G[n] = nil end
  CreateFrame = function(ftype, name, parent, tmpl)
    local f = newFrame(ftype, name, parent, tmpl)
    T.frames[#T.frames + 1] = f
    if ftype == "GameTooltip" then
      T.tipCreated = name
      function f:SetOwner() end
      function f:SetTrainerService(i) self._svc = i end
      function f:GetSpell() local sv = T.visible()[self._svc]; return sv and sv.name, sv and sv.spellID end
    end
    if name then _G[name] = f end -- like the real client: a named frame is a global
    return f
  end
  DEFAULT_CHAT_FRAME = { AddMessage = function(_, m) T.chat[#T.chat + 1] = m end }
  SlashCmdList = {}
  UIParent = newFrame("Frame", "UIParent")
  Minimap = newFrame("Frame", "Minimap"); Minimap.width = 140
  T.cursor = { 500, 400 }
  GetCursorPosition = function() return T.cursor[1], T.cursor[2] end
  T.tip = { lines = {}, shown = false }
  GameTooltip = {
    SetOwner = function(_, o, anchor) T.tip.owner, T.tip.anchor = o, anchor; T.tip.lines = {} end,
    SetText = function(_, t) T.tip.title = t end,
    AddLine = function(_, t, r, g, b, wrap) T.tip.lines[#T.tip.lines + 1] = { t, r, g, b, wrap } end,
    Show = function() T.tip.shown = true end,
    Hide = function() T.tip.shown = false end,
  }
  GetMinimapShape = nil
  UISpecialFrames = {}
  C_Timer = {
    After = function(d, fn) T.timers[#T.timers + 1] = { at = T.now + d, fn = fn } end,
    NewTicker = function(d, fn) T.timers[#T.timers + 1] = { at = T.now + d, fn = fn, every = d, ticker = true } end,
  }
  T.pos, T.zone, T.sub = { x = 0, y = 0, inst = 0 }, "Zone", ""
  UnitPosition = function() local p = T.pos; if not p then return nil end; return p.y, p.x, 0, p.inst end
  T.bestMap, T.mapInfo = nil, {}
  C_Map = {
    GetBestMapForUnit = function() return T.bestMap end,
    GetMapInfo = function(id) return T.mapInfo[id] end,
  }
  GetZoneText = function() return T.zone end
  GetSubZoneText = function() return T.sub end
  T.at = function(x, y) if not T.pos then return end; T.pos = { x = x, y = y or 0, inst = (T.pos and T.pos.inst) or 0 } end
  GetTime = function() return T.now end
  time = os.time
  PlaySound = function() T.sounds = T.sounds + 1 end
  SOUNDKIT = { RAID_WARNING = 8959 }
  NUM_BAG_SLOTS = 4
  INVSLOT_AMMO, INVSLOT_RANGED = 0, 18
  IsResting = function() return T.resting end
  UnitIsDeadOrGhost = function() return T.dead end
  UnitClass = function() return T.class:sub(1, 1) .. T.class:sub(2):lower(), T.class, 1 end
  UnitLevel = function() return T.level end
  UnitPowerMax = function(_, kind) return kind == 0 and T.mana or 0 end
  GetInventoryItemID = function(_, slot) return T.equip[slot] end
  GetInventoryItemDurability = function(slot) local d = T.dur[slot]; if d then return d[1], d[2] end end
  Enum = { SpellBookSpellBank = { Player = 0 } }
  GetCoinTextureString, GetMoneyString = nil, nil
  C_Spell = { GetSpellName = function(id) return T.spellNames[id] end }
  -- bags
  local function sizeOf(b) return T.bags[b] and T.bags[b].size or 0 end
  C_Container = {
    GetContainerNumSlots = sizeOf,
    GetContainerNumFreeSlots = function(b)
      local bag = T.bags[b]; if not bag then return 0, 0 end
      local used = 0; for _ in pairs(bag.items) do used = used + 1 end
      return bag.size - used, bag.family or 0
    end,
    GetContainerItemInfo = function(b, s)
      local it = T.bags[b] and T.bags[b].items[s]; if not it then return nil end
      local d = ITEMS[it.id] or {}
      return { itemID = it.id, stackCount = it.count, quality = d.quality or 1, hasNoValue = d.noValue or false, hyperlink = "item:" .. it.id }
    end,
  }
  C_Item = {
    GetItemInfo = function(x)
      local id = idOf(x); local d = ITEMS[id]; if not d or d.uncached then return nil end
      return d.name, "item:" .. id, d.quality, 1, d.minLevel or 1, "t", "s", 20, "", 1, d.price
    end,
    GetItemInfoInstant = function(x)
      local id = idOf(x); local d = ITEMS[id]; if not d then return nil end
      return id, "t", "s", "", 1, d.class or 0, d.sub or 0
    end,
    GetItemSpell = function(x) local d = ITEMS[idOf(x)]; if d and d.spell then return d.spell, 1 end end,
    GetItemCount = function(x)
      local id, n = idOf(x), 0
      for _, bag in pairs(T.bags) do for _, it in pairs(bag.items) do if it.id == id then n = n + it.count end end end
      return n
    end,
  }
  T.bag = function(b, size, family) T.bags[b] = { size = size, family = family or 0, items = {} } end
  T.put = function(b, s, id, count) T.bags[b].items[s] = { id = id, count = count or 1 } end
  -- spellbook (modern API); T.useLegacyBook switches to the old one
  T.useModernBook = function()
    C_SpellBook = {
      GetNumSpellBookSkillLines = function() return 1 end,
      GetSpellBookSkillLineInfo = function() return { itemIndexOffset = 0, numSpellBookItems = #T.book } end,
      GetSpellBookItemName = function(i) local e = T.book[i]; if e then return e[1], e[2] end end,
    }
  end
  T.useLegacyBook = function()
    C_SpellBook = nil
    BOOKTYPE_SPELL = "spell"
    GetNumSpellTabs = function() return 1 end
    GetSpellTabInfo = function() return "General", "", 0, #T.book end
    GetSpellBookItemName = function(i) local e = T.book[i]; if e then return e[1], e[2] end end
  end
  T.useModernBook()
  -- trainer
  T.trainer = { services = {}, filters = { available = true, unavailable = true, used = false }, empty = false, tradeskill = false, syncFire = false }
  T.knownIDs, T.playerIDs, T.reads = {}, {}, 0
  IsSpellKnown = function(id) return T.knownIDs[id] or false end
  IsPlayerSpell = function(id) return T.playerIDs[id] or false end
  local function visible()
    local out = { { name = "Spells", category = "header" } }
    for _, s in ipairs(T.trainer.services) do if T.trainer.filters[s.category] then out[#out + 1] = s end end
    return out
  end
  T.visible = visible
  T.fill = function(n) -- n extra 'used' lines (a class trainer lists every rank)
    for i = 1, n do T.trainer.services[#T.trainer.services + 1] = { name = "Filler" .. i, rank = "", category = "used", level = 1, cost = 0 } end
  end
  IsTradeskillTrainer = function() return T.trainer.tradeskill end
  GetNumTrainerServices = function() if T.trainer.empty then return 0 end; T.reads = T.reads + 1; return #visible() end
  T.trainerLayout = "classic" -- "forever": name, status, icon (no rank slot); "classic": name, rank, status
  GetTrainerServiceInfo = function(i)
    local s = visible()[i]
    if T.trainerLayout == "forever" then return s.name, s.category, 135893 end
    if T.trainerLayout == "odd" then return s.name, 12345, 67890 end
    return s.name, s.rank or "", s.category
  end
  GetTrainerServiceLevelReq = function(i) return visible()[i].level or 0 end
  GetTrainerServiceCost = function(i) return visible()[i].cost or 0 end
  GetTrainerServiceTypeFilter = function(t) return T.trainer.filters[t] end
  SetTrainerServiceTypeFilter = function(t, on)
    if type(on) ~= "boolean" then error("Missing on/off parameter") end -- the Forever client requires it
    T.setCalls[#T.setCalls + 1] = t .. "=" .. tostring(on)
    T.trainer.filters[t] = on
    if T.trainer.syncFire then T.fire("TRAINER_UPDATE") end
  end
  -- Settings panel stubs
  Settings = {
    RegisterCanvasLayoutCategory = function(canvas, name) T.canvas = canvas; T.catName = name; return { GetID = function() return 7 end } end,
    RegisterAddOnCategory = function(c) T.category = c end,
    OpenToCategory = function(id) T.opened = id end,
  }
  T.fire = function(ev, ...)
    local list = {}
    for _, f in ipairs(T.frames) do list[#list + 1] = f end
    for _, f in ipairs(list) do
      if f._events[ev] and f._scripts.OnEvent then f._scripts.OnEvent(f, ev, ...) end
    end
  end
  T.advance = function(dt)
    local target = T.now + dt
    while true do
      local bi, best
      for i, t in ipairs(T.timers) do if t.at <= target and (not best or t.at < best.at) then best, bi = t, i end end
      if not best then break end
      table.remove(T.timers, bi)
      if best.at > T.now then T.now = best.at end
      if best.every then T.timers[#T.timers + 1] = { at = best.at + best.every, fn = best.fn, every = best.every, ticker = true } end
      best.fn()
    end
    T.now = target
  end
  T.slash = function(m) SlashCmdList["DIDYADOO"](m) end
  T.popupShown = function() return DidyaDooPopup ~= nil and DidyaDooPopup:IsShown() end
  T.popupText = function() return DidyaDooPopup and DidyaDooPopup.text.text end
  T.stock = function() -- enough food and water for a mage
    T.bag(0, 16); T.put(0, 1, 200, 25); T.put(0, 2, 201, 25)
  end
  T.load = function(files)
    for _, fname in ipairs(files) do
      local fh = assert(io.open(ROOTDIR .. "/" .. fname, "rb")); local src = fh:read("*a"); fh:close()
      local f = assert(loadstring(src, "@" .. fname))
      f("DidyaDoo", T.ns)
    end
  end
  T.boot = function()
    local files = {}; for i = 1, #FILES do files[i] = FILES[i] end
    T.load(files)
    T.fire("ADDON_LOADED", "DidyaDoo")
    T.fire("PLAYER_LOGIN")
    T.fire("PLAYER_ENTERING_WORLD")
  end
  T.settings = function() return DidyaDooCharDB.settings end
  T.run = function() local out = {}; for _, r in ipairs(T.ns.RunChecks()) do out[r.id] = r end; return out end
  -- leave town after using a merchant: wait `stay` seconds, then change zone, wait for the timer
  T.leave = function(stay)
    T.zone, T.sub = "Town", "Village"; T.at(0, 0); T.fire("MERCHANT_SHOW")
    if stay then T.advance(stay) end
    T.zone, T.sub = "Wilds", ""
    T.fire("ZONE_CHANGED_NEW_AREA")
    T.advance(1.6)
  end
  -- a town visit through a service (merchant etc.) in sub "Village"
  T.shop = function(ev) T.zone, T.sub = "Town", "Village"; T.at(0, 0); T.fire(ev or "MERCHANT_SHOW") end
  T.oneshots = function() local n = 0; for _, t in ipairs(T.timers) do if not t.ticker then n = n + 1 end end; return n end
  T.debugOn = function() DidyaDooDB.debug = true; T.chat = {} end
  T.chatHas = function(s) for _, m in ipairs(T.chat) do if m:find(s, 1, true) then return true end end; return false end
  T.framesWhere = function(pred) local o = {}; for _, f in ipairs(T.frames) do if pred(f) then o[#o + 1] = f end end; return o end
end
"""

CASES = []


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco


def toc_files():
    out = []
    with open(os.path.join(ROOT, "DidyaDoo.toc"), encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and line.endswith(".lua"):
                out.append(line)
    return out


def new_lua():
    lua = lua51.LuaRuntime(unpack_returned_tuples=True)
    lua.globals().ROOTDIR = ROOT.replace("\\", "/")
    files = lua.table()
    for i, f in enumerate(toc_files(), 1):
        files[i] = f
    lua.globals().FILES = files
    lua.execute(PRELUDE)
    return lua


def boot(setup=""):
    """Fresh addon. `setup` is Lua run after the mocks exist and before the addon loads."""
    lua = new_lua()
    lua.execute("fresh()")
    if setup:
        lua.execute(setup)
    lua.execute("T.boot()")
    return lua


def ev(lua, code):
    return lua.eval(code)


def eq(got, want, what=""):
    assert got == want, "%s: got %r, want %r" % (what, got, want)


def lst(t):
    return [t[i] for i in range(1, len(t) + 1)]


# ---------------------------------------------------------------- leaving town

@case("01 login/reload never starts a visit and never warns; resting has no effect")
def _():
    lua = boot("T.stock(); T.resting = true")
    lua.execute("T.advance(5)")
    eq(ev(lua, "T.popupShown()"), False, "after login")
    lua.execute("T.fire('PLAYER_ENTERING_WORLD'); T.fire('PLAYER_ENTERING_WORLD'); T.advance(5)")  # reload / zone
    eq(ev(lua, "T.popupShown()"), False, "after reload")
    eq(ev(lua, "T.oneshots()"), 0, "no timer scheduled")
    # rested, then not rested, then a long walk and a zone change with no service used: nothing
    lua = boot("T.bag(0, 16); T.resting = true; T.zone, T.sub = 'Town', 'The Inn'")
    lua.execute("T.advance(40); T.resting = false; T.fire('PLAYER_UPDATE_RESTING'); T.sub = 'Road'; T.at(500, 0); T.advance(10)")
    lua.execute("T.zone = 'Wilds'; T.fire('ZONE_CHANGED_NEW_AREA'); T.at(900, 0); T.advance(10)")
    eq(ev(lua, "T.popupShown()"), False, "no service used")
    eq(ev(lua, "T.oneshots()"), 0, "no timer")


@case("02a leaving town with something missed shows the popup after 1.5 s")
def _():
    lua = boot("T.bag(0, 16)")  # no food: missed
    lua.execute("T.shop(); T.zone = 'Wilds'; T.fire('ZONE_CHANGED_NEW_AREA')")
    lua.execute("T.advance(1.0)")
    eq(ev(lua, "T.popupShown()"), False, "before the delay")
    lua.execute("T.advance(0.6)")
    eq(ev(lua, "T.popupShown()"), True, "after the delay")
    text = ev(lua, "T.popupText()")
    assert text.startswith("You forgot: ") and "Food" in text and "Water" in text, text
    eq(ev(lua, "T.sounds"), 1, "sound")
    eq(ev(lua, "DidyaDooPopup._points[1][1]"), "TOP")
    eq(ev(lua, "DidyaDooPopup.strata"), "HIGH")


@case("02b all good: no popup; with popupWhenAllGood: All set")
def _():
    lua = boot("T.stock()")
    lua.execute("T.leave()")
    eq(ev(lua, "T.popupShown()"), False, "all ok")
    lua = boot("T.stock()")
    lua.execute("DidyaDooDB.popupWhenAllGood = true; T.leave()")
    eq(ev(lua, "T.popupShown()"), True, "shown")
    eq(ev(lua, "T.popupText()"), "All set. Have a good trip!")


@case("02c popup lists at most 3 labels then +N more; auto-hides; sound off")
def _():
    lua = boot("T.bag(0, 3); T.put(0,1,100,2); T.put(0,2,200,1); T.dur[1] = {10, 100}")
    lua.execute("DidyaDooDB.sound = false; T.leave()")
    eq(ev(lua, "T.sounds"), 0, "sound off")
    eq(ev(lua, "T.popupText()"), "You forgot: Bags, Food, Water, +1 more")
    lua.execute("T.advance(18)")  # 1.6 s already elapsed in leave()
    eq(ev(lua, "T.popupShown()"), True, "still up before 20 s")
    lua.execute("T.advance(2)")
    eq(ev(lua, "T.popupShown()"), False, "hidden after 20 s")


@case("02d popupSeconds = 0 stays until closed; Got it hides; Show me opens the window")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("DidyaDooDB.popupSeconds = 0; T.leave(); T.advance(500)")
    eq(ev(lua, "T.popupShown()"), True, "stays")
    lua.execute("DidyaDooPopup.show._scripts.OnClick()")
    eq(ev(lua, "T.popupShown()"), False, "hidden by Show me")
    eq(ev(lua, "DidyaDooFrame:IsShown()"), True, "window open")
    lua = boot("T.bag(0, 16)")
    lua.execute("T.leave(); DidyaDooPopup.got._scripts.OnClick()")
    eq(ev(lua, "T.popupShown()"), False, "Got it")


@case("03a flicker: back in the town's subzone before the timer -> no popup, visit kept")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.sub = 'Lowlands'; T.at(150, 0); T.advance(2.1)")  # tick: pending
    lua.execute("T.sub = 'Village'; T.at(5, 0); T.advance(2)")
    eq(ev(lua, "T.popupShown()"), False)
    eq(ev(lua, "T.oneshots()"), 0, "timer done")
    lua.execute("T.sub = 'Lowlands'; T.at(300, 0); T.advance(6)")
    eq(ev(lua, "T.popupShown()"), True, "visit was kept")


@case("03b cooldown: second leave within 60 s is silent, later one shows")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.leave()")
    eq(ev(lua, "T.popupShown()"), True, "first")
    lua.execute("DidyaDooPopup:Hide(); T.leave(31)")  # rested long enough, but the popup was 33 s ago
    eq(ev(lua, "T.popupShown()"), False, "second within 60s")
    lua.execute("T.advance(100); T.leave(31)")
    eq(ev(lua, "T.popupShown()"), True, "third after cooldown")


@case("04 dead or ghost: no popup")
def _():
    lua = boot("T.bag(0, 16); T.dead = true")
    lua.execute("T.leave()")
    eq(ev(lua, "T.popupShown()"), False)


def walk_out(lua, sub="Lowlands", dist=150):
    lua.execute("T.sub = %r; T.at(%d, 0); T.advance(4)" % (sub, dist))


@case("04b small town, never rested: merchant, then 120 yd into another subzone -> popup")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.advance(10)")
    eq(ev(lua, "T.popupShown()"), False, "standing at the merchant")
    lua.execute("T.sub = 'Lowlands'; T.at(120, 0); T.advance(1.9)")  # next tick fires, then 1.5 s wait
    eq(ev(lua, "T.popupShown()"), False, "still inside the confirm delay")
    lua.execute("T.advance(2)")
    eq(ev(lua, "T.popupShown()"), True, "popup after tick + delay")
    assert "Food" in ev(lua, "T.popupText()")


@case("04c a sub change within 100 yd is not leaving")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.sub = 'Inn'; T.at(10, 0); T.fire('ZONE_CHANGED'); T.advance(10)")
    eq(ev(lua, "T.popupShown()"), False, "within NEAR_YARDS")


@case("04d the town point follows the player inside the subzone")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop()")
    for i in range(1, 11):  # 500 yd in steps of 50, staying in Village
        lua.execute("T.at(%d, 0); T.advance(2)" % (50 * i))
    eq(ev(lua, "T.popupShown()"), False, "walked 500 yd inside Village")
    lua.execute("T.sub = 'Lowlands'; T.at(550, 0); T.advance(6)")
    eq(ev(lua, "T.popupShown()"), False, "only 50 yd from the last Village point")
    lua.execute("T.at(620, 0); T.advance(6)")  # 120 yd from (500, 0)
    eq(ev(lua, "T.popupShown()"), True, "120 yd from the last Village point")


@case("04e unnamed subzone: 150 yd nothing, 250 yd popup")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.sub = ''; T.at(0, 0); T.fire('MERCHANT_SHOW'); T.at(150, 0); T.advance(8)")
    eq(ev(lua, "T.popupShown()"), False, "150 yd")
    lua.execute("T.at(250, 0); T.advance(6)")
    eq(ev(lua, "T.popupShown()"), True, "250 yd")


@case("04f zone change popup needs no distance")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.zone = 'Elsewhere'; T.fire('ZONE_CHANGED_NEW_AREA'); T.advance(1.6)")
    eq(ev(lua, "T.popupShown()"), True)
    # an instance change alone counts as a zone change too
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.pos.inst = 1; T.advance(4)")
    eq(ev(lua, "T.popupShown()"), True, "instance changed")


@case("04g city by map ID: walking across subzones is quiet, a zone change warns")
def _():
    lua = boot("T.bag(0, 16); T.bestMap = 1453")
    lua.execute("T.shop(); T.zone, T.sub = 'Stormwind City', 'Trade District'; T.fire('MERCHANT_SHOW')")
    for i, sub in enumerate(["Old Town", "Mage Quarter", "Park", "Cathedral"], 1):
        lua.execute("T.sub = %r; T.at(%d, 0); T.fire('ZONE_CHANGED'); T.advance(6)" % (sub, 500 * i))
    eq(ev(lua, "T.popupShown()"), False, "500+ yd across subzones in a city")
    lua.execute("T.zone = 'Elwynn Forest'; T.fire('ZONE_CHANGED_NEW_AREA'); T.advance(2)")
    eq(ev(lua, "T.popupShown()"), True, "left the city")


@case("04g2 city by name (continent map) and by parent map; C_Map nil is not a city")
def _():
    names = "T.bestMap = 1415; T.mapInfo = { [1415] = { name = 'Eastern Kingdoms' }, [1453] = { name = 'Stormwind City' } }; "
    lua = boot("T.bag(0, 16); " + names)
    lua.execute("T.zone, T.sub = 'Stormwind City', 'Keep'; T.fire('MERCHANT_SHOW'); T.sub = 'Docks'; T.at(900, 0); T.advance(8)")
    eq(ev(lua, "T.popupShown()"), False, "city found by zone name")
    lua.execute("T.zone = 'Westfall'; T.advance(4)")
    eq(ev(lua, "T.popupShown()"), True)
    # parent chain: child map 9999 -> 9998 -> 1455
    lua = boot("T.bag(0, 16); T.bestMap = 9999; T.mapInfo = { [9999] = { name = 'Ward', parentMapID = 9998 }, [9998] = { name = 'Ward Hall', parentMapID = 1455 } }")
    lua.execute("T.shop(); T.sub = 'Elsewhere'; T.at(900, 0); T.advance(8)")
    eq(ev(lua, "T.popupShown()"), False, "city found through its parent")
    # not a city: normal subzone rules
    lua = boot("T.bag(0, 16); T.bestMap = 9999; T.mapInfo = { [9999] = { name = 'Hamlet', parentMapID = 1415 }, [1415] = { name = 'Eastern Kingdoms' } }")
    lua.execute("T.shop(); T.sub = 'Elsewhere'; T.at(900, 0); T.advance(8)")
    eq(ev(lua, "T.popupShown()"), True, "not in the list")
    lua = boot("T.bag(0, 16); C_Map = nil")
    lua.execute("T.shop(); T.sub = 'Elsewhere'; T.at(900, 0); T.advance(8)")
    eq(ev(lua, "T.popupShown()"), True, "C_Map nil: normal rules")


@case("04h flicker by subzone: far out of the sub, then back within the delay -> no popup, visit kept")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.sub = 'Lowlands'; T.at(150, 0); T.advance(2.1)")  # tick: pending
    eq(ev(lua, "T.popupShown()"), False)
    lua.execute("T.sub = 'Village'; T.at(20, 0); T.advance(1.0)")
    eq(ev(lua, "T.popupShown()"), False, "back in the subzone")
    lua.execute("T.zone = 'Wilds'; T.advance(4)")
    eq(ev(lua, "T.popupShown()"), True, "visit survived the flicker")


@case("04i PLAYER_ENTERING_WORLD clears a visit and never starts one")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.fire('PLAYER_ENTERING_WORLD'); T.sub = 'Lowlands'; T.at(900, 0); T.advance(10)")
    eq(ev(lua, "T.popupShown()"), False, "visit cleared by the loading screen")
    lua = boot("T.bag(0, 16); T.resting = true; T.sub = 'The Inn'")
    lua.execute("T.advance(10); T.resting = false; T.zone = 'Wilds'; T.advance(4)")
    eq(ev(lua, "T.popupShown()"), False, "login in town starts nothing")


@case("04j cooldown: a second popup within 60 s is quiet, later ones warn; no anti-nag for short visits")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.zone = 'Wilds'; T.advance(4)")
    eq(ev(lua, "T.popupShown()"), True, "first popup")
    lua.execute("DidyaDooPopup:Hide(); T.advance(10); T.shop(); T.zone = 'Wilds'; T.advance(4)")
    eq(ev(lua, "T.popupShown()"), False, "cooldown")
    lua.execute("T.advance(100); T.shop(); T.advance(3); T.zone = 'Wilds'; T.advance(4)")
    eq(ev(lua, "T.popupShown()"), True, "after the cooldown, even after a 3 s visit")


@case("04k dead/ghost drops the visit; no popup later after reviving far away")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.debugOn = nil; DidyaDooDB.debug = true; T.chat = {}; T.shop(); T.dead = true; T.sub = 'Lowlands'; T.at(500, 0); T.advance(6)")
    eq(ev(lua, "T.popupShown()"), False, "dead")
    eq(ev(lua, "T.chatHas('Town visit dropped: dead.')"), True)
    lua.execute("T.dead = false; T.at(2000, 0); T.advance(10)")
    eq(ev(lua, "T.popupShown()"), False, "revived far away")
    # dead while the confirm timer runs
    lua = boot("T.bag(0, 16)")
    lua.execute("T.shop(); T.sub = 'Lowlands'; T.at(500, 0); T.advance(2.1); T.dead = true; T.advance(3)")
    eq(ev(lua, "T.popupShown()"), False, "died during the delay")


@case("04l position unknown: sub change alone counts; unnamed sub never fires")
def _():
    lua = boot("T.bag(0, 16); T.pos = nil")
    lua.execute("T.shop(); T.advance(4); T.sub = 'Lowlands'; T.advance(4)")
    eq(ev(lua, "T.popupShown()"), True, "sub change with no position")
    lua = boot("T.bag(0, 16); T.pos = nil")
    lua.execute("T.shop(); T.sub = ''; T.fire('MERCHANT_SHOW'); T.advance(60)")
    eq(ev(lua, "T.popupShown()"), False, "nothing to compare")


@case("04m C_Map fallback gives a world position when UnitPosition is nil")
def _():
    setup = """T.bag(0, 16); T.pos = nil; T.wp = { 0, 0 }
      C_Map = {
        GetBestMapForUnit = function() return 1 end,
        GetPlayerMapPosition = function() return {} end,
        GetWorldPosFromMapPos = function() return 3, { GetXY = function() return T.wp[1], T.wp[2] end } end,
      }"""
    lua = boot(setup)
    lua.execute("T.shop(); T.sub = 'Lowlands'; T.wp = { 60, 60 }; T.advance(6)")  # about 85 yd
    eq(ev(lua, "T.popupShown()"), False, "within NEAR_YARDS")
    lua.execute("T.wp = { 150, 0 }; T.advance(6)")
    eq(ev(lua, "T.popupShown()"), True, "past NEAR_YARDS")
    lua = boot(setup)
    lua.execute("T.shop(); T.sub = ''; T.fire('MERCHANT_SHOW'); T.wp = { 150, 0 }; T.advance(6)")
    eq(ev(lua, "T.popupShown()"), False, "unnamed sub 150 yd")
    lua.execute("T.wp = { 250, 0 }; T.advance(6)")
    eq(ev(lua, "T.popupShown()"), True, "unnamed sub 250 yd")
    # a throwing C_Map must not break anything
    lua = boot("T.bag(0, 16); T.pos = nil; C_Map = { GetBestMapForUnit = function() error('boom') end }")
    lua.execute("T.shop(); T.sub = 'Lowlands'; T.advance(6)")
    eq(ev(lua, "T.popupShown()"), True, "unknown position: sub change counts")


@case("04n /didya debug toggles, prints state, debug lines only when on; help lists it; default off")
def _():
    lua = boot("T.stock()")
    eq(ev(lua, "DidyaDooDB.debug"), False, "default")
    lua.execute("T.shop(); T.sub = 'Lowlands'; T.at(150, 0); T.advance(6)")  # silent: debug off
    eq(lst(ev(lua, "T.chat")), [], "no debug output when off")
    lua = boot("T.stock()")
    lua.execute("T.chat = {}; T.slash('debug')")
    eq(ev(lua, "DidyaDooDB.debug"), True)
    eq(lst(ev(lua, "T.chat")), ["|cff33ff99Didya Doo|r: Debug on.",
                                "|cff33ff99Didya Doo|r: Not in town."])
    lua.execute("T.chat = {}; T.shop(); T.at(30, 40); T.slash('debug'); T.slash('debug'); T.slash('debug')")
    eq(ev(lua, "DidyaDooDB.debug"), False, "toggled off again")
    chat = lst(ev(lua, "T.chat"))
    eq(chat[-1], "|cff33ff99Didya Doo|r: Debug off.")
    assert any(c.endswith("In town: Town - Village (50 yd from town point)") for c in chat), chat
    lua.execute("T.pos = nil; T.chat = {}; T.slash('debug')")
    chat = lst(ev(lua, "T.chat"))
    assert chat[1].endswith("In town: Town - Village"), chat  # no yd part when position unknown
    # debug lines
    lua = boot("T.stock(); T.dur[1] = {10, 100}")
    lua.execute("T.slash('debug'); T.chat = {}; T.shop(); T.sub = 'Lowlands'; T.at(150, 0); T.advance(6)")
    for part in ("In town: Town - Village (merchant)", "Left town: left Village, 150 yd away."):
        eq(ev(lua, "T.chatHas(%r)" % part), True, part)
    lua = boot("T.stock()")
    lua.execute("T.slash('debug'); T.chat = {}; T.shop(); T.sub = 'Lowlands'; T.at(150, 0); T.advance(6)")
    eq(ev(lua, "T.chatHas('Nothing missed.')"), True)
    lua = boot("T.bag(0, 16)")
    lua.execute("T.slash('debug'); T.chat = {}; T.shop(); T.zone = 'Wilds'; T.advance(4); T.shop(); T.zone = 'Wilds'; T.advance(4)")
    eq(ev(lua, "T.chatHas('No popup: shown')"), True, "cooldown reason")
    # city visit: debug lines and state line
    lua = boot("T.bag(0, 16); T.bestMap = 1453")
    lua.execute("T.slash('debug'); T.chat = {}; T.zone, T.sub = 'Stormwind City', ''; T.fire('MERCHANT_SHOW')")
    eq(ev(lua, "T.chatHas('In town: Stormwind City (merchant, city)')"), True)
    lua.execute("T.chat = {}; T.slash('debug'); T.slash('debug')")
    eq(ev(lua, "T.chatHas('In town: Stormwind City (city)')"), True, "state line for a city")
    lua.execute("T.chat = {}; T.zone = 'Elwynn Forest'; T.fire('ZONE_CHANGED_NEW_AREA'); T.advance(2)")
    eq(ev(lua, "T.chatHas('Left town: left Stormwind City.')"), True)
    lua = boot("T.bag(0, 16)")
    lua.execute("T.slash('debug'); T.chat = {}; T.shop(); T.dead = true; T.zone = 'Wilds'; T.fire('ZONE_CHANGED_NEW_AREA')")
    eq(ev(lua, "T.chatHas('Town visit dropped: dead.')"), True)
    lua.execute("T.slash('help')")
    eq(ev(lua, "T.chatHas('/didya debug - show what the leaving-town check sees')"), True)


@case("04o service events start a visit; /didya check is unchanged")
def _():
    for e in ("MERCHANT_SHOW", "TRAINER_SHOW", "TAXIMAP_OPENED", "MAIL_SHOW", "BANKFRAME_OPENED", "AUCTION_HOUSE_SHOW"):
        lua = boot("T.bag(0, 16)")
        lua.execute("T.shop(%r); T.zone = 'Wilds'; T.advance(4)" % e)
        eq(ev(lua, "T.popupShown()"), True, e)
    lua = boot("T.stock()")
    lua.execute("T.slash('check')")
    eq(ev(lua, "T.popupShown()"), True, "check always shows")
    eq(ev(lua, "T.popupText()"), "All set. Have a good trip!")


# ---------------------------------------------------------------- checks

@case("05a bags: free slots ignore non-general bags")
def _():
    lua = boot("T.bag(0, 8); T.bag(1, 6); T.bag(2, 10, 1)\n"
               "for s = 1, 6 do T.put(0, s, 202, 1) end\n"
               "for s = 1, 5 do T.put(1, s, 202, 1) end")
    r = ev(lua, "T.run().bags")
    eq(r.state, "missed")
    eq(r.detail, "3 free slots (want 4)")  # 2 + 1; the 10 empty quiver slots do not count
    lua.execute("T.settings().minFreeSlots = 3")
    eq(ev(lua, "T.run().bags.state"), "ok")


@case("05b bags: junk = quality 0, has value, sell price > 0")
def _():
    lua = boot("T.bag(0, 16); T.put(0,1,100,3); T.put(0,2,101,1); T.put(0,3,102,1); T.put(0,4,100,2)")
    r = ev(lua, "T.run().bags")
    eq(r.state, "missed")
    eq(r.detail, "12 free slots \u00b7 5 junk items worth 25c")
    lua.execute("T.settings().warnJunk = false")
    r = ev(lua, "T.run().bags")
    eq(r.state, "ok")
    eq(r.detail, "12 free slots")
    lua = boot("T.bag(0, 16); T.put(0,1,101,1); T.put(0,2,102,1)")
    r = ev(lua, "T.run().bags")
    eq((r.state, r.detail), ("ok", "14 free slots, no junk"))
    lua = boot("T.bag(0, 16); T.put(0,1,100,200)")  # 200 * 5c = 1000c = 10s
    eq(ev(lua, "T.run().bags.detail"), "15 free slots \u00b7 200 junk items worth 10s")


@case("06a food and water count by item spell name (stacks add, Refreshment counts)")
def _():
    lua = boot("T.bag(0, 16); T.put(0,1,200,15); T.put(0,2,200,10); T.put(0,3,201,5); T.put(0,4,202,50)")
    r = ev(lua, "T.run()")
    eq((r["food"].state, r["food"].detail), ("ok", "25 / 20"))
    eq((r["water"].state, r["water"].detail), ("missed", "5 / 20"))
    lua.execute("T.spellNames[43180] = 'Refreshment'; T.put(0, 5, 203, 15)")
    r = ev(lua, "T.run()")
    eq(r["water"].detail, "20 / 20")
    eq(r["water"].state, "ok")
    eq(r["food"].detail, "40 / 20")
    lua.execute("T.settings().minFood = 50")
    eq(ev(lua, "T.run().food.state"), "missed")


MID = " · "


@case("06c level 36: only min level 35..36 counts, the rest shows as too low-level or too high-level")
def _():
    lua = boot("T.level = 36; T.bag(0, 16); T.put(0,1,210,10); T.put(0,2,212,7); T.put(0,3,213,8); T.put(0,4,214,6)")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("missed", "8 / 20" + MID + "17 too low-level" + MID + "6 too high-level"))
    lua.execute("T.put(0,5,213,12)")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("ok", "20 / 20" + MID + "17 too low-level" + MID + "6 too high-level"))


@case("06d an uncached item (no GetItemInfo) counts")
def _():
    lua = boot("T.level = 36; T.bag(0, 16); T.put(0,1,215,25)")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("ok", "25 / 20"))


@case("06e forLevel off: everything counts, no suffix")
def _():
    lua = boot("T.level = 36; T.bag(0, 16); T.put(0,1,210,10); T.put(0,2,212,7); T.put(0,3,213,8)")
    eq(ev(lua, "T.settings().forLevel"), True)
    lua.execute("T.settings().forLevel = false")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("ok", "25 / 20"))


@case("06f tiers: level 10 is tier 5, level 3 is tier 1")
def _():
    lua = boot("T.level = 10; T.bag(0, 16); T.put(0,1,210,4); T.put(0,2,211,6)")
    eq(ev(lua, "T.run().water.detail"), "6 / 20" + MID + "4 too low-level")
    lua = boot("T.level = 3; T.bag(0, 16); T.put(0,1,210,4)")
    eq(ev(lua, "T.run().water.detail"), "4 / 20")


@case("06g food follows the same level rule")
def _():
    lua = boot("T.level = 50; T.bag(0, 16); T.put(0,1,216,30); T.put(0,2,217,12)")
    r = ev(lua, "T.run().food")
    eq((r.state, r.detail), ("missed", "12 / 20" + MID + "30 too low-level"))


@case("06i level 30: a min 35 drink is too high-level and not counted")
def _():
    lua = boot("T.level = 30; T.bag(0, 16); T.put(0,1,212,10); T.put(0,2,213,8)")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("missed", "10 / 20" + MID + "8 too high-level"))


@case("06j level 2: a min 0 drink counts (tier 0)")
def _():
    lua = boot("T.level = 2; T.bag(0, 16); T.put(0,1,218,5)")
    eq(ev(lua, "T.run().water.detail"), "5 / 20")


@case("06k level unknown: everything counts")
def _():
    lua = boot("T.level = nil; T.bag(0, 16); T.put(0,1,210,10); T.put(0,2,214,6); T.put(0,3,300,5)")
    eq(ev(lua, "T.run().water.detail"), "16 / 20")
    lua = boot("T.level = nil; T.class = 'HUNTER'; T.equip[18] = 400; T.bag(0, 16); T.put(0,1,300,5); T.put(0,2,305,7)")
    eq(ev(lua, "T.run().ammo.detail"), "12 / 1000 \u00b7 none equipped")


@case("06l level 38: conjured level 25 water counts, a vendor level 25 drink is still too low-level")
def _():
    lua = boot("T.level = 38; T.bag(0, 16); T.put(0,1,3772,20); T.put(0,2,212,7)")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("ok", "20 / 20" + MID + "7 too low-level"))


@case("06m level 38: conjured level 5 water counts")
def _():
    lua = boot("T.level = 38; T.bag(0, 16); T.put(0,1,2288,20)")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("ok", "20 / 20"))


@case("06n level 60: conjured level 1 and level 45 water count")
def _():
    lua = boot("T.level = 60; T.bag(0, 16); T.put(0,1,5350,9); T.put(0,2,8078,11)")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("ok", "20 / 20"))


@case("06o level 38: Conjured Pumpernickel counts as food")
def _():
    lua = boot("T.level = 38; T.bag(0, 16); T.put(0,1,1487,20)")
    r = ev(lua, "T.run().food")
    eq((r.state, r.detail), ("ok", "20 / 20"))


@case("06p level 30: conjured level 35 water is too high-level")
def _():
    lua = boot("T.level = 30; T.bag(0, 16); T.put(0,1,8077,20)")
    r = ev(lua, "T.run().water")
    eq((r.state, r.detail), ("missed", "0 / 20" + MID + "20 too high-level"))


@case("06q forLevel off: conjured water and food count at any level")
def _():
    lua = boot("T.level = 3; T.bag(0, 16); T.put(0,1,2288,10); T.put(0,2,8078,10); T.put(0,3,1487,20)")
    lua.execute("T.settings().forLevel = false")
    eq(ev(lua, "T.run().water.detail"), "20 / 20")
    eq(ev(lua, "T.run().food.detail"), "20 / 20")


@case("06h a fresh character defaults forLevel to true")
def _():
    lua = boot("")
    eq(ev(lua, "T.settings().forLevel"), True)


@case("06b water is na without mana; food unknown when spell names are missing")
def _():
    lua = boot("T.bag(0, 16); T.class = 'WARRIOR'; T.mana = 0")
    eq(ev(lua, "T.run().water.state"), "na")
    lua = boot("T.bag(0, 16); T.spellNames = {}")
    eq(ev(lua, "T.run().food.state"), "unknown")


@case("07a ammo: bow counts arrows incl. quiver, ignores bullets")
def _():
    lua = boot("T.class = 'HUNTER'; T.equip[18] = 400; T.bag(0, 16); T.bag(1, 6, 1); T.put(0,1,300,140); T.put(1,1,300,200); T.put(0,2,301,500)\n"
               "T.equip[0] = 300")
    r = ev(lua, "T.run().ammo")
    eq((r.state, r.label, r.detail), ("missed", "Arrows", "340 / 1000"))
    lua.execute("T.settings().minAmmo = 300")
    eq(ev(lua, "T.run().ammo.state"), "ok")
    lua = boot("T.equip[18] = 403; T.bag(0, 16); T.put(0,1,300,5)")  # crossbow
    eq(ev(lua, "T.run().ammo.label"), "Arrows")


@case("07b ammo: gun counts bullets; none equipped note; wand/no ranged -> na")
def _():
    lua = boot("T.class = 'HUNTER'; T.equip[18] = 401; T.bag(0, 16); T.put(0,1,301,500); T.put(0,2,300,900)")
    r = ev(lua, "T.run().ammo")
    eq((r.label, r.detail), ("Bullets", "500 / 1000 \u00b7 none equipped"))
    lua = boot("T.equip[18] = 402; T.bag(0, 16)")
    eq(ev(lua, "T.run().ammo.state"), "na")
    lua = boot("T.bag(0, 16)")
    eq(ev(lua, "T.run().ammo.state"), "na")
    lua = boot("T.class = 'HUNTER'; T.equip[18] = 400; T.bag(0, 16)")  # bow, no ammo anywhere: no note
    eq(ev(lua, "T.run().ammo.detail"), "0 / 1000")


@case("07d ammo level 30, bow: min 25 counts, 10 too low-level, 40 too high-level, then none equipped")
def _():
    lua = boot("T.level = 30; T.class = 'HUNTER'; T.equip[18] = 400; T.bag(0, 16); T.put(0,1,304,100); T.put(0,2,303,50); T.put(0,3,305,20)")
    r = ev(lua, "T.run().ammo")
    eq((r.state, r.detail), ("missed", "100 / 1000" + MID + "50 too low-level" + MID + "20 too high-level" + MID + "none equipped"))
    lua.execute("T.settings().minAmmo = 100; T.equip[0] = 304")
    r = ev(lua, "T.run().ammo")
    eq((r.state, r.detail), ("ok", "100 / 100" + MID + "50 too low-level" + MID + "20 too high-level"))


@case("07e ammo level 30, gun: bullets follow the same rule")
def _():
    lua = boot("T.level = 30; T.class = 'HUNTER'; T.equip[18] = 401; T.equip[0] = 306; T.bag(0, 16); T.put(0,1,306,60); T.put(0,2,307,40); T.put(0,3,308,10)")
    r = ev(lua, "T.run().ammo")
    eq((r.label, r.state, r.detail), ("Bullets", "missed", "60 / 1000" + MID + "40 too low-level" + MID + "10 too high-level"))


@case("07f ammo level 5: a min level 0 arrow counts (tier 0); level 10 makes it too low-level")
def _():
    lua = boot("T.level = 5; T.class = 'HUNTER'; T.equip[18] = 400; T.equip[0] = 302; T.bag(0, 16); T.put(0,1,302,30)")
    eq(ev(lua, "T.run().ammo.detail"), "30 / 1000")
    lua.execute("T.level = 10")
    eq(ev(lua, "T.run().ammo.detail"), "0 / 1000" + MID + "30 too low-level")


@case("07g ammo with forLevel off: everything counts, no level suffix")
def _():
    lua = boot("T.level = 30; T.class = 'HUNTER'; T.equip[18] = 400; T.equip[0] = 304; T.bag(0, 16); T.put(0,1,304,100); T.put(0,2,303,50); T.put(0,3,305,20)")
    lua.execute("T.settings().forLevel = false")
    eq(ev(lua, "T.run().ammo.detail"), "170 / 1000")


@case("07c minAmmo default: 1000 hunter, 200 others, explicit value wins and is the only thing saved")
def _():
    lua = boot("T.class = 'WARRIOR'; T.mana = 0; T.equip[18] = 401; T.bag(0, 16); T.put(0,1,301,150)")
    eq(ev(lua, "T.run().ammo.detail"), "150 / 200 \u00b7 none equipped")
    eq(ev(lua, "T.settings().minAmmo"), None, "not saved by default")
    eq(ev(lua, "T.ns.DefaultMinAmmo()"), 200)
    lua.execute("T.settings().minAmmo = 100")
    eq(ev(lua, "T.run().ammo.state"), "ok")
    lua = boot("T.class = 'HUNTER'; T.equip[18] = 401; T.bag(0, 16); T.put(0,1,301,150)")
    eq(ev(lua, "T.ns.DefaultMinAmmo()"), 1000)
    eq(ev(lua, "T.run().ammo.detail"), "150 / 1000 \u00b7 none equipped")
    lua.execute("T.canvas._scripts.OnShow(T.canvas)")
    boxes = lst(ev(lua, BOXES))
    eq(ev(lua, "T.frames[1] ~= nil"), True)
    eq(boxes[4].text, "1000", "options box shows the class default")
    lua.globals().BOX = boxes[4]
    lua.execute("BOX:SetText('300'); BOX._scripts.OnEnterPressed(BOX)")
    eq(ev(lua, "T.settings().minAmmo"), 300)


@case("08 repair threshold and nothing to repair")
def _():
    lua = boot("T.bag(0, 16); T.dur[1] = {90, 100}; T.dur[5] = {42, 100}; T.dur[7] = {100, 100}")
    r = ev(lua, "T.run().repair")
    eq((r.state, r.detail), ("missed", "Lowest item 42% (want 70%)"))
    lua.execute("T.settings().repairPct = 40")
    r = ev(lua, "T.run().repair")
    eq((r.state, r.detail), ("ok", "Lowest item 42%"))
    lua = boot("T.bag(0, 16)")
    r = ev(lua, "T.run().repair")
    eq((r.state, r.detail), ("ok", "Nothing to repair"))
    lua = boot("T.dur[3] = {699, 1000}")
    eq(ev(lua, "T.run().repair.detail"), "Lowest item 69% (want 70%)")


MAGE_SETUP = ("T.bag(0, 16); T.spellNames[23028] = 'Arcane Brilliance'; T.spellNames[3561] = 'Teleport: Stormwind'; "
              "T.book = { {'Frostbolt', 'Rank 3'}, {'Arcane Brilliance', 'Rank 1'} }")


@case("09a reagents: required only when a listed spell is known; names and counts")
def _():
    lua = boot(MAGE_SETUP + "; T.put(0, 1, 17020, 4)")
    r = ev(lua, "T.run().reagents")
    eq((r.state, r.detail), ("missed", "Arcane Powder 4/20"))  # teleport not known: not listed
    lua.execute("T.put(0, 2, 17020, 16)")
    eq(ev(lua, "T.run().reagents.state"), "ok")
    lua = boot("T.bag(0, 16); T.book = { {'Frostbolt', 'Rank 3'} }")  # knows no reagent spell
    eq(ev(lua, "T.run().reagents.state"), "na")


@case("09b reagents: per-character override, legacy spellbook, warrior na")
def _():
    lua = boot(MAGE_SETUP + "; T.put(0, 1, 17020, 4)")
    lua.execute("T.settings().reagentMin.arcanePowder = 3")
    eq(ev(lua, "T.run().reagents.state"), "ok")
    lua = boot("T.useLegacyBook(); " + MAGE_SETUP + "; T.put(0, 1, 17020, 4)")
    eq(ev(lua, "T.run().reagents.state"), "missed")
    lua = boot("T.bag(0, 16); T.class = 'WARRIOR'")
    eq(ev(lua, "T.run().reagents.state"), "na")


@case("09c disabled checks are not returned")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.settings().enabled.food = false")
    eq(ev(lua, "T.run().food"), None)
    eq(ev(lua, "T.run().bags ~= nil"), True)
    eq(ev(lua, "#T.ns.RunChecks()"), 6)


# ---------------------------------------------------------------- trainer

SERVICES = """T.trainer.services = {
  { name = 'Frostbolt', rank = 'Rank 2', category = 'available', level = 8, cost = 100, spellID = 116 },
  { name = 'Frostbolt', rank = 'Rank 3', category = 'unavailable', level = 14, cost = 500, spellID = 205 },
  { name = 'Fire Blast', rank = 'Rank 1', category = 'used', level = 6, cost = 0, spellID = 2136 },
  { name = 'Blizzard', rank = 'Rank 1', category = 'unavailable', level = 20, cost = 1200 },
  { name = 'Polymorph', rank = 'Rank 2', category = 'unavailable', level = 30, cost = 3000 },
}; T.fill(20)"""
BOOK = "T.book = { {'Fire Blast', 'Rank 1'}, {'Filler1', ''} }"
CLASS = SERVICES + "; " + BOOK


@case("10a trainer scan: explicit true on, restore only what changed, whole list read, spell IDs")
def _():
    lua = boot("T.bag(0, 16); T.trainer.filters = { available = true, unavailable = false, used = false }; " + CLASS)
    lua.execute("T.fire('TRAINER_SHOW')")
    eq(lst(ev(lua, "T.setCalls")), ["unavailable=true", "used=true", "unavailable=false", "used=false"])
    eq(ev(lua, "T.trainer.filters.available"), True, "available untouched")
    eq(ev(lua, "T.trainer.filters.used"), False)
    spells = ev(lua, "DidyaDooCharDB.trainer.spells")
    for k in ["Blizzard|Rank 1", "Fire Blast|Rank 1", "Frostbolt|Rank 2", "Frostbolt|Rank 3", "Polymorph|Rank 2", "Filler20|"]:
        assert spells[k] is not None, k
    eq(len(list(spells.keys())), 25)
    e = spells["Frostbolt|Rank 3"]
    eq((e.name, e.rank, e.rankNum, e.level, e.cost, e.status, e.spellID),
       ("Frostbolt", "Rank 3", 3, 14, 500, "unavailable", 205))
    eq(spells["Blizzard|Rank 1"].spellID, None, "missing spell ID is fine")
    assert ev(lua, "DidyaDooCharDB.trainer.scannedAt") > 0
    eq(ev(lua, "DidyaDooCharDB.trainer.scanLevel"), 20)
    eq(ev(lua, "T.tipCreated"), "DidyaDooScanTip")
    # all three already on: nothing is switched
    lua = boot("T.trainer.filters = { available = true, unavailable = true, used = true }; " + CLASS)
    lua.execute("T.fire('TRAINER_SHOW')")
    eq(ev(lua, "#T.setCalls"), 0, "no filter calls")


@case("10b empty list on TRAINER_SHOW, filled on TRAINER_UPDATE")
def _():
    lua = boot(CLASS + "; T.trainer.empty = true")
    lua.execute("T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer"), None, "nothing stored from an empty list")
    lua.execute("T.trainer.empty = false; T.fire('TRAINER_UPDATE')")
    assert ev(lua, "DidyaDooCharDB.trainer") is not None


@case("10c profession trainer is ignored")
def _():
    lua = boot(CLASS + "; T.trainer.tradeskill = true")
    lua.execute("T.fire('TRAINER_SHOW'); T.fire('TRAINER_UPDATE')")
    eq(ev(lua, "DidyaDooCharDB.trainer"), None)
    eq(ev(lua, "#T.setCalls"), 0)


@case("10d once per visit: later updates do not rescan, a new TRAINER_SHOW does; sync echo guarded")
def _():
    lua = boot(CLASS + "; T.trainer.syncFire = true")
    lua.execute("T.fire('TRAINER_SHOW')")  # the filter calls fire TRAINER_UPDATE from inside the scan
    eq(ev(lua, "#T.setCalls"), 2, "one scan: 'unavailable' is on already, so only 'used' on then off")
    reads = ev(lua, "T.reads")
    lua.execute("T.fire('TRAINER_UPDATE'); T.fire('TRAINER_UPDATE')")
    eq(ev(lua, "#T.setCalls"), 2, "same visit: no rescan")
    eq(ev(lua, "T.reads"), reads, "no list reads either")
    lua.execute("T.fire('TRAINER_CLOSED'); T.fire('TRAINER_UPDATE')")
    eq(ev(lua, "#T.setCalls"), 4, "after close the next update reads again")
    lua.execute("T.fire('TRAINER_UPDATE'); T.fire('TRAINER_SHOW')")
    eq(ev(lua, "#T.setCalls"), 6, "a new TRAINER_SHOW reads again")


@case("10e scan replaces the whole spell map; rankless entries are numbered by level")
def _():
    lua = boot("""T.trainer.services = {
      { name = 'Swipe', rank = '', category = 'available', level = 24, cost = 1 },
      { name = 'Swipe', rank = '', category = 'unavailable', level = 12, cost = 1 },
      { name = 'Claw', rank = '', category = 'used', level = 1, cost = 1 } }; T.fill(20)
      T.book = { {'Claw', ''}, {'Filler1', ''} }""")
    lua.execute("T.fire('TRAINER_SHOW')")
    spells = ev(lua, "DidyaDooCharDB.trainer.spells")
    for k in ("Claw|", "Swipe|Rank 1", "Swipe|Rank 2"):
        assert spells[k] is not None, k
    eq(spells["Swipe|Rank 2"].level, 24)
    lua.execute("T.trainer.services = { { name = 'Claw', rank = '', category = 'used', level = 1, cost = 1 }, "
                "{ name = 'Bite', rank = '', category = 'available', level = 1, cost = 1 } }; T.fill(20); "
                "T.fire('TRAINER_CLOSED'); T.fire('TRAINER_SHOW')")
    spells = ev(lua, "DidyaDooCharDB.trainer.spells")
    assert spells["Bite|"] is not None and spells["Swipe|Rank 1"] is None


@case("10f weapon-master-like (short) and pet-trainer-like (no spellbook overlap) lists leave the cache alone")
def _():
    lua = boot(CLASS)
    lua.execute("T.fire('TRAINER_SHOW')")
    lua.execute("DidyaDooCharDB.trainer.marker = true; T.fire('TRAINER_CLOSED')")
    lua.execute("T.trainer.services = {}; T.fill(14); T.trainer.services[1] = { name='Fire Blast', rank='', category='used' }; "
                "T.trainer.services[2] = { name='Filler1', rank='', category='used' }; T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer.marker"), True, "15 lines: ignored")
    lua.execute("T.fire('TRAINER_CLOSED'); T.trainer.services = {}; T.fill(30); T.fire('TRAINER_SHOW')")  # Filler1 matches: 1 only
    eq(ev(lua, "DidyaDooCharDB.trainer.marker"), True, "only one name in the spellbook: ignored")
    lua.execute("T.fire('TRAINER_CLOSED'); T.trainer.services = {}; T.fill(30); T.book = { {'Pet Bite', ''} }; "
                "T.fire('SPELLS_CHANGED'); T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer.marker"), True, "no overlap: ignored")
    lua.execute("T.fire('TRAINER_CLOSED'); T.book = { {'Filler1', ''}, {'Filler2', ''} }; T.fire('SPELLS_CHANGED'); T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer.marker"), None, "two matches: accepted, cache replaced")
    # a fresh character with a rejected scan still has no cache
    lua = boot("T.trainer.services = {}; T.fill(5)")
    lua.execute("T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer"), None)


@case("10g learned via IsSpellKnown / IsPlayerSpell; spell ID beats name and rank")
def _():
    lua = boot("T.bag(0, 16); T.level = 30; " + CLASS)
    lua.execute("T.fire('TRAINER_SHOW')")
    # level 30: Frostbolt r2 (116), Frostbolt r3 (205) blocked? r3 unavailable at level 14 <= 20 (scan level) -> name blocked
    lua.execute("DidyaDooCharDB.trainer.blocked = {}")  # isolate the learned logic from the blocked rule
    names = lambda: [x for x in lst(ev(lua, "(function() local l = T.ns.Trainer.Trainable(); local o = {} "
                                            "for i, e in ipairs(l) do o[i] = e.name .. ':' .. e.rank end return o end)()"))]
    got = names()
    for want in ("Frostbolt:Rank 2", "Frostbolt:Rank 3", "Blizzard:Rank 1", "Polymorph:Rank 2"):
        assert want in got, (want, got)
    lua.execute("T.knownIDs[116] = true")
    assert "Frostbolt:Rank 2" not in names()
    lua.execute("T.playerIDs[205] = true")
    assert "Frostbolt:Rank 3" not in names()
    # a spell ID that is not known stays trainable even if the spellbook has the name at a high rank
    lua.execute("T.book = { {'Blizzard', 'Rank 9'} }; T.fire('SPELLS_CHANGED')")
    assert "Blizzard:Rank 1" not in names(), "no spellID: falls back to the spellbook name and rank"
    lua.execute("DidyaDooCharDB.trainer.spells['Blizzard|Rank 1'].spellID = 10")
    lua.execute("T.book = { {'Blizzard', 'Rank 9'} }")
    assert "Blizzard:Rank 1" in names(), "spell ID unknown beats a name match"
    lua.execute("T.knownIDs[10] = true")
    assert "Blizzard:Rank 1" not in names()


@case("10h blocked names: unavailable although level is met; never trainable, never 'next at level'")
def _():
    lua = boot("""T.bag(0, 16); T.level = 30
      T.trainer.services = {
        { name = 'Pyroblast', rank = '', category = 'unavailable', level = 20, cost = 100 },
        { name = 'Pyroblast', rank = '', category = 'unavailable', level = 36, cost = 900 },
        { name = 'Frostbolt', rank = '', category = 'available', level = 8, cost = 10 },
        { name = 'Flamestrike', rank = '', category = 'unavailable', level = 40, cost = 10 } }; T.fill(20)
      T.book = { {'Filler1', ''}, {'Filler2', ''} }""")
    lua.execute("T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer.blocked.Pyroblast"), True)
    eq(ev(lua, "DidyaDooCharDB.trainer.blocked.Flamestrike"), None, "level too low is not 'blocked'")
    eq(ev(lua, "DidyaDooCharDB.trainer.blocked.Frostbolt"), None)
    r = ev(lua, "T.run().train")
    eq(r.state, "missed")
    eq(r.detail, "1 ready: Frostbolt · costs 10c")
    lua.execute("T.level = 36; T.fire('TRAINER_CLOSED'); T.fire('TRAINER_SHOW')")  # new scan recomputes
    r = ev(lua, "T.run().train")
    assert "Pyroblast" not in r.detail, r.detail
    lua = boot("T.bag(0, 16); T.level = 60")
    cache(lua, [("Pyroblast", "Rank 1", 1, 20, 1, "unavailable"), ("Pyroblast", "Rank 2", 2, 36, 1, "unavailable")])
    lua.execute("DidyaDooCharDB.trainer.blocked = { Pyroblast = true }")
    r = ev(lua, "T.run().train")
    eq((r.state, r.detail), ("ok", "Nothing new to train"))
    lua.execute("T.level = 10")  # a higher rank of a blocked name is not reported as 'next' either
    eq(ev(lua, "T.run().train.detail"), "Nothing new to train")


@case("10i blocked name still reports an 'available' rank; superseded Bear Form counts as learned")
def _():
    lua = boot("T.bag(0, 16); T.level = 30")
    # ranks trained in order: r3 is offered, r4 is held back by r3 although its level is met
    cache(lua, [("Frostbolt", "Rank 3", 3, 14, 50, "available"), ("Frostbolt", "Rank 4", 4, 20, 90, "unavailable"),
                ("Frostbolt", "Rank 5", 5, 26, 150, "unavailable")])
    lua.execute("DidyaDooCharDB.trainer.blocked = { Frostbolt = true }")
    r = ev(lua, "T.run().train")
    eq(r.state, "missed")
    assert r.detail.startswith("1 ready: Frostbolt (Rank 3)"), r.detail
    # Bear Form is dropped from the spellbook once Dire Bear Form is learned
    lua = boot("T.bag(0, 16); T.level = 40")
    cache(lua, [("Bear Form", "", 0, 10, 10, "available")])
    lua.execute("DidyaDooCharDB.trainer.spells['Bear Form|'].spellID = 5487")
    eq(ev(lua, "T.run().train.state"), "missed")
    lua.execute("T.knownIDs[9634] = true")
    eq(ev(lua, "T.run().train.state"), "ok")


FOREVER = "T.trainerLayout = 'forever'; "


@case("10a2 trainer scan on the Forever layout (name, status, icon): status and rank read correctly")
def _():
    lua = boot("T.bag(0, 16); T.trainer.filters = { available = true, unavailable = false, used = false }; " + FOREVER + CLASS)
    lua.execute("T.fire('TRAINER_SHOW')")
    eq(lst(ev(lua, "T.setCalls")), ["unavailable=true", "used=true", "unavailable=false", "used=false"])
    eq(ev(lua, "DidyaDooCharDB.trainer.format"), 2)
    spells = ev(lua, "DidyaDooCharDB.trainer.spells")
    eq(len(list(spells.keys())), 25)
    e = spells["Frostbolt|Rank 1"]
    eq((e.name, e.rank, e.rankNum, e.level, e.cost, e.status, e.spellID), ("Frostbolt", "Rank 1", 1, 8, 100, "available", 116))
    eq(spells["Frostbolt|Rank 2"].status, "unavailable")
    eq(spells["Fire Blast|"].status, "used", "status is not the icon number")
    eq(spells["Blizzard|"].spellID, None)
    eq(ev(lua, "DidyaDooCharDB.trainer.blocked.Frostbolt"), True)  # unavailable at level 14 <= 20: held back
    # Forever-style data on the Forever layout: header lines are skipped
    lua = boot("T.bag(0, 16); " + FOREVER + CLASS)
    lua.execute("T.trainer.filters.header = true; table.insert(T.trainer.services, 1, { name = 'Header Line', category = 'header' }); "
                "T.fire('TRAINER_SHOW')")
    spells = ev(lua, "DidyaDooCharDB.trainer.spells")
    eq(spells["Header Line|"], None, "header skipped")
    eq(len(list(spells.keys())), 25)


@case("10a3 Classic layout: header lines are skipped too")
def _():
    lua = boot("T.bag(0, 16); " + CLASS)
    lua.execute("T.trainer.filters.header = true; table.insert(T.trainer.services, 1, { name = 'Header Line', rank = '', category = 'header' }); "
                "T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer.spells['Header Line|']"), None)


DEVO = """T.class = 'PALADIN'; T.level = 36; T.bag(0, 16)
  T.trainer.services = {
    { name = 'Devotion Aura', category = 'used', level = 0, cost = 10, spellID = 465 },
    { name = 'Devotion Aura', category = 'used', level = 0, cost = 300, spellID = 10290 },
    { name = 'Devotion Aura', category = 'used', level = 0, cost = 3100, spellID = 643 },
    { name = 'Devotion Aura', category = 'used', level = 0, cost = 9000, spellID = 10291 },
    { name = 'Devotion Aura', category = 'unavailable', level = 40, cost = 15000, spellID = 1032 },
    { name = 'Devotion Aura', category = 'unavailable', level = 50, cost = 23000, spellID = 10292 },
    { name = 'Devotion Aura', category = 'unavailable', level = 60, cost = 29000, spellID = 10293 },
  }; T.fill(20)
  T.book = { {'Devotion Aura', ''}, {'Filler1', ''} }
  T.knownIDs[10291] = true; T.playerIDs[10291] = true
"""


@case("10j Forever paladin shape: learned level-0 lines are not trainable, rank labels follow cost")
def _():
    lua = boot(FOREVER + DEVO)
    lua.execute("T.fire('TRAINER_SHOW')")
    spells = ev(lua, "DidyaDooCharDB.trainer.spells")
    for sid, rank in ((465, 1), (10290, 2), (643, 3), (10291, 4), (1032, 5), (10292, 6), (10293, 7)):
        found = [spells[k] for k in spells.keys() if spells[k].spellID == sid]
        eq(found[0].rank, "Rank %d" % rank, "spell %d" % sid)
    r = ev(lua, "T.run().train")
    eq((r.state, r.detail), ("ok", "Nothing new to train (next at level 40)"))
    # the same data stored in a shuffled order labels the same way
    lua.execute("T.trainer.services = { T.trainer.services[4], T.trainer.services[2], T.trainer.services[7], T.trainer.services[1],"
                " T.trainer.services[3], T.trainer.services[6], T.trainer.services[5] }; T.fill(20); T.fire('TRAINER_CLOSED'); T.fire('TRAINER_SHOW')")
    spells = ev(lua, "DidyaDooCharDB.trainer.spells")
    eq([spells[k].rank for k in spells.keys() if spells[k].spellID == 643][0], "Rank 3")


@case("10k lower rank whose ID tests false while a higher rank is 'used': not trainable; also when only 'available'")
def _():
    lua = boot("T.bag(0, 16); T.level = 30")
    cache(lua, [("Flash", "Rank 1", 1, 0, 10, "available"), ("Flash", "Rank 2", 2, 0, 20, "used"),
                ("Flash", "Rank 3", 3, 20, 30, "unavailable")])
    eq(ev(lua, "T.run().train.state"), "missed")  # rank 3 is below player level 30 and not learned
    lua.execute("T.level = 10")
    eq(ev(lua, "T.run().train.detail"), "Nothing new to train (next at level 20)")
    # two ranks 'available' at scan time, then only the higher ID becomes known
    lua = boot("T.bag(0, 16); T.level = 30")
    cache(lua, [("Bolt", "Rank 1", 1, 8, 10, "available"), ("Bolt", "Rank 2", 2, 14, 20, "available")])
    lua.execute("DidyaDooCharDB.trainer.spells['Bolt|Rank 1'].spellID = 100; DidyaDooCharDB.trainer.spells['Bolt|Rank 2'].spellID = 200")
    eq(ev(lua, "T.run().train.state"), "missed", "before training")
    lua.execute("T.knownIDs[200] = true")
    eq(ev(lua, "T.run().train.detail"), "Nothing new to train", "only rank 2 known: rank 1 counts as learned")


@case("10l blocked works on the Forever layout")
def _():
    lua = boot(FOREVER + """T.bag(0, 16); T.level = 30
      T.trainer.services = {
        { name = 'Pyroblast', category = 'unavailable', level = 20, cost = 100 },
        { name = 'Frostbolt', category = 'available', level = 8, cost = 10 },
        { name = 'Flamestrike', category = 'unavailable', level = 40, cost = 10 } }; T.fill(20)
      T.book = { {'Filler1', ''}, {'Filler2', ''} }""")
    lua.execute("T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer.blocked.Pyroblast"), True)
    eq(ev(lua, "DidyaDooCharDB.trainer.blocked.Flamestrike"), None)
    eq(ev(lua, "T.run().train.detail"), "1 ready: Frostbolt \u00b7 costs 10c")


@case("10m a stale cache without format 2 is ignored (unknown) and the next scan replaces it")
def _():
    lua = boot("T.bag(0, 16); T.level = 30; " + CLASS)
    lua.execute("DidyaDooCharDB.trainer = { scannedAt = 1, scanLevel = 1, blocked = {}, spells = { ['Old|Rank 1'] = "
                "{ name = 'Old', rank = 'Rank 1', rankNum = 1, level = 0, cost = 5, status = 135893 } } }")
    r = ev(lua, "T.run().train")
    eq((r.state, r.detail), ("unknown", "Visit your class trainer once so I can learn its list."))
    lua.execute("T.fire('TRAINER_SHOW')")
    eq(ev(lua, "DidyaDooCharDB.trainer.format"), 2)
    eq(ev(lua, "DidyaDooCharDB.trainer.spells['Old|Rank 1']"), None)
    assert ev(lua, "T.run().train.state") != "unknown"


@case("10n a line whose returns match neither layout is stored with status nil and does not crash")
def _():
    lua = boot("T.bag(0, 16); T.level = 30; T.trainerLayout = 'odd'; " + CLASS)
    lua.execute("T.fire('TRAINER_SHOW')")
    spells = ev(lua, "DidyaDooCharDB.trainer.spells")
    e = spells["Fire Blast|"]
    eq(e.status, None)
    eq(e.rank, "")
    ev(lua, "T.run().train")


def cache(lua, lines):
    """lines: list of (name, rank, rankNum, level, cost, status)"""
    code = "DidyaDooCharDB.trainer = { format = 2, scannedAt = 1, scanLevel = 1, blocked = {}, spells = {} }\n"
    for n, r, rn, lv, c, st in lines:
        code += ("DidyaDooCharDB.trainer.spells['%s|%s'] = { name='%s', rank='%s', rankNum=%d, level=%d, cost=%d, status='%s' }\n"
                 % (n, r, n, r, rn, lv, c, st))
    lua.execute(code)


@case("11a trainable: unknown without cache; level gating; next level; cost")
def _():
    lua = boot("T.bag(0, 16); T.level = 10")
    r = ev(lua, "T.run().train")
    eq((r.state, r.detail), ("unknown", "Visit your class trainer once so I can learn its list."))
    cache(lua, [("Frostbolt", "Rank 2", 2, 8, 100, "available"), ("Frostbolt", "Rank 3", 3, 14, 500, "unavailable"),
                ("Blizzard", "Rank 1", 1, 20, 1200, "unavailable")])
    r = ev(lua, "T.run().train")
    eq(r.state, "missed")
    eq(r.detail, "1 ready: Frostbolt (Rank 2) \u00b7 costs 1s")
    lua.execute("T.level = 14")
    r = ev(lua, "T.run().train")
    eq(r.detail, "2 ready: Frostbolt (Rank 2), Frostbolt (Rank 3) \u00b7 costs 6s")
    lua.execute("T.level = 25")
    r = ev(lua, "T.run().train")
    eq(r.detail, "3 ready: Frostbolt (Rank 2), Frostbolt (Rank 3), +1 more \u00b7 costs 18s")


@case("11b trainable: used status and spellbook rank count as learned; ok shows next level")
def _():
    lua = boot("T.bag(0, 16); T.level = 12; T.book = { {'Frostbolt', 'Rank 2'} }")
    cache(lua, [("Frostbolt", "Rank 1", 1, 4, 10, "used"), ("Frostbolt", "Rank 2", 2, 8, 100, "available"),
                ("Fire Blast", "Rank 1", 1, 6, 50, "used"), ("Blizzard", "Rank 1", 1, 20, 1200, "unavailable")])
    r = ev(lua, "T.run().train")
    eq((r.state, r.detail), ("ok", "Nothing new to train (next at level 20)"))  # rank 2 known by spellbook
    lua.execute("T.book = { {'Frostbolt', 'Rank 1'} }; T.fire('SPELLS_CHANGED')")
    r = ev(lua, "T.run().train")
    eq(r.state, "missed")
    eq(r.detail, "1 ready: Frostbolt (Rank 2) \u00b7 costs 1s")
    lua.execute("T.book = { {'Frostbolt', 'Rank 5'}, {'Frostbolt', 'Rank 2'} }; T.fire('LEARNED_SPELL_IN_TAB')")
    eq(ev(lua, "T.run().train.state"), "ok")
    eq(ev(lua, "T.ns.Trainer.Known()['Frostbolt']"), 5, "highest rank wins")
    lua = boot("T.bag(0, 16); T.level = 60")
    cache(lua, [("Frostbolt", "Rank 1", 1, 4, 10, "available")])
    eq(ev(lua, "T.run().train.state"), "missed")


# ---------------------------------------------------------------- slash commands and UI

RAIDF = "Interface\\RaidFrame\\ReadyCheck-"
ROWS = ("(function() local o = {} for _, f in ipairs(T.frames) do "
        "if f._parent == DidyaDooFrame and f.icon and f._shown then o[#o+1] = f.label.text .. '|' .. f.icon.texture end end "
        "return o end)()")


@case("12a /didya toggles the window; Esc registration; rows sorted missed, unknown, ok")
def _():
    lua = boot("T.bag(0, 16); T.put(0,1,200,25)")  # food ok, water missed, train unknown, bags ok, repair ok
    lua.execute("T.slash('')")
    eq(ev(lua, "DidyaDooFrame:IsShown()"), True)
    eq(ev(lua, "UISpecialFrames[1]"), "DidyaDooFrame")
    lua.execute("T.slash('')")
    eq(ev(lua, "DidyaDooFrame:IsShown()"), False)
    lua.execute("T.slash('')")
    eq(ev(lua, "#UISpecialFrames"), 1, "added once")
    eq(lst(ev(lua, ROWS)), ["Water|" + RAIDF + "NotReady", "Train spells|" + RAIDF + "Waiting",
                            "Bags|" + RAIDF + "Ready", "Food|" + RAIDF + "Ready", "Repair|" + RAIDF + "Ready"])
    eq(ev(lua, "DidyaDooFrame.close._tmpl"), "UIPanelCloseButton")


@case("12b window refresh is debounced 0.2 s and follows bag changes; unit filter")
def _():
    lua = boot("T.bag(0, 16); T.put(0,1,200,25)")
    lua.execute("T.slash('')")

    def water_text():
        return ev(lua, "(function() for _, f in ipairs(T.frames) do if f._parent == DidyaDooFrame and f.label and "
                       "f.label.text == 'Water' and f._shown then return f.detail.text end end end)()")
    eq(water_text(), "0 / 20")
    lua.execute("T.put(0, 2, 201, 30); T.timers = {}; T.fire('BAG_UPDATE_DELAYED'); T.fire('BAG_UPDATE_DELAYED'); T.fire('PLAYER_MONEY')")
    eq(ev(lua, "#T.timers"), 1, "one pending refresh")
    eq(water_text(), "0 / 20", "not yet")
    lua.execute("T.advance(0.25)")
    eq(water_text(), "30 / 20")
    lua.execute("T.fire('UNIT_INVENTORY_CHANGED', 'target')")
    eq(ev(lua, "#T.timers"), 0, "other units ignored")
    lua.execute("T.slash(''); T.timers = {}; T.fire('BAG_UPDATE_DELAYED')")  # hidden now: ignore
    eq(ev(lua, "#T.timers"), 0, "hidden window ignores events")
    for e in ("UPDATE_INVENTORY_DURABILITY", "MERCHANT_CLOSED", "TRAINER_UPDATE", "TRAINER_CLOSED", "SPELLS_CHANGED",
              "PLAYER_LEVEL_UP", "PLAYER_MONEY", "BAG_UPDATE_DELAYED", "UNIT_INVENTORY_CHANGED"):
        assert ev(lua, "DidyaDooFrame._events.%s" % e), e


@case("12c /didya check shows the popup even when all good; help text")
def _():
    lua = boot("T.stock()")
    lua.execute("T.slash('check')")
    eq(ev(lua, "T.popupShown()"), True)
    eq(ev(lua, "T.popupText()"), "All set. Have a good trip!")
    lua.execute("DidyaDooPopup:Hide(); T.slash('CHECK')")  # ignores cooldown and case
    eq(ev(lua, "T.popupShown()"), True)
    lua.execute("T.chat = {}; T.slash('help')")
    chat = lst(ev(lua, "T.chat"))
    assert any("/didya reset" in m for m in chat)
    assert all(m.startswith("|cff33ff99Didya Doo|r:") for m in chat)


@case("12d /didya reset restores both default positions and clears saved ones")
def _():
    lua = boot("T.stock()")
    lua.execute("T.slash('check'); T.slash('')")
    lua.execute("DidyaDooPopup._scripts.OnDragStart(DidyaDooPopup)")
    lua.execute("DidyaDooPopup:ClearAllPoints(); DidyaDooPopup:SetPoint('LEFT', UIParent, 'LEFT', 30, 40); "
                "DidyaDooPopup._scripts.OnDragStop(DidyaDooPopup)")
    eq(lst(ev(lua, "DidyaDooDB.popupPos")), ["LEFT", "LEFT", 30, 40])
    lua.execute("DidyaDooFrame:ClearAllPoints(); DidyaDooFrame:SetPoint('RIGHT', UIParent, 'RIGHT', 1, 2); "
                "DidyaDooFrame._scripts.OnDragStop(DidyaDooFrame)")
    assert ev(lua, "DidyaDooDB.framePos") is not None
    lua.execute("T.slash('reset')")
    eq(ev(lua, "DidyaDooDB.popupPos"), None)
    eq(ev(lua, "DidyaDooDB.framePos"), None)
    eq(ev(lua, "DidyaDooPopup._points[1][1]"), "TOP")
    eq(ev(lua, "DidyaDooPopup._points[1][5]"), -140)
    eq(ev(lua, "DidyaDooFrame._points[1][1]"), "CENTER")
    lua.execute("DidyaDooDB.popupPos = { 'LEFT', 'LEFT', 5, 6 }; DidyaDooPopup:Hide(); T.slash('check')")
    eq(ev(lua, "DidyaDooPopup._points[1][1]"), "LEFT", "saved position used")


@case("12e window buttons: Settings opens the options category")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.slash('')")
    lua.execute("T.put(0, 1, 200, 40); DidyaDooFrame.recheck._scripts.OnClick()")
    lua.execute("DidyaDooFrame.settings._scripts.OnClick()")
    eq(ev(lua, "T.opened"), 7)
    lua.execute("T.opened = nil; T.slash('config')")
    eq(ev(lua, "T.opened"), 7)


BOXES = "(function() local o = {} for _, f in ipairs(T.frames) do if f._type == 'EditBox' then o[#o+1] = f end end return o end)()"
CHECKS = "(function() local o = {} for _, f in ipairs(T.frames) do if f._type == 'CheckButton' then o[#o+1] = f end end return o end)()"


@case("14 options: registered like HFHIB, validated numeric boxes, reagent boxes for the class")
def _():
    lua = boot(MAGE_SETUP)
    eq(ev(lua, "T.catName"), "Didya Doo")
    assert ev(lua, "T.category") is not None
    lua.execute("T.canvas._scripts.OnShow(T.canvas)")
    boxes = lst(ev(lua, BOXES))
    eq(len(boxes), 6 + 4, "6 thresholds/popup boxes + 4 mage reagents")

    def enter(i, text):
        lua.globals().BOX = boxes[i - 1]
        lua.execute("BOX:SetText(%r); BOX._scripts.OnEnterPressed(BOX)" % text)
        return ev(lua, "BOX:GetText()")

    # order: popupSeconds, minFree, minFood, minWater, minAmmo, repairPct, reagents...
    eq(enter(3, "30"), "30")
    eq(ev(lua, "T.settings().minFood"), 30)
    eq(enter(3, "abc"), "30")
    eq(enter(3, "-4"), "30")
    eq(enter(3, "2.5"), "30")
    eq(ev(lua, "T.settings().minFood"), 30)
    eq(enter(6, "150"), "70")
    eq(ev(lua, "T.settings().repairPct"), 70)
    eq(enter(6, "55"), "55")
    eq(ev(lua, "T.settings().repairPct"), 55)
    eq(enter(1, "0"), "0")
    eq(ev(lua, "DidyaDooDB.popupSeconds"), 0)
    eq(enter(7, "9"), "9")
    eq(ev(lua, "T.settings().reagentMin.arcanePowder"), 9)
    cbs = lst(ev(lua, CHECKS))
    lua.globals().CB = cbs[0]  # first checkbox: sound
    lua.execute("CB:SetChecked(false); CB._scripts.OnClick(CB)")
    eq(ev(lua, "DidyaDooDB.sound"), False)
    lua.globals().CB = cbs[3]  # popup section has 3 checkboxes (sound, all good, minimap); next is bags
    lua.execute("CB:SetChecked(false); CB._scripts.OnClick(CB)")
    eq(ev(lua, "T.settings().enabled.bags"), False)
    eq(ev(lua, "T.ns.RunChecks()[1].id ~= 'bags'"), True)


@case("15 saved variable defaults fill missing keys without overwriting")
def _():
    lua = new_lua()
    lua.execute("fresh(); DidyaDooDB = { popupSeconds = 5 }; "
                "DidyaDooCharDB = { settings = { minFood = 7, enabled = { bags = false } } }")
    lua.execute("T.boot()")
    eq(ev(lua, "DidyaDooDB.popupSeconds"), 5)
    eq(ev(lua, "DidyaDooDB.sound"), True)
    eq(ev(lua, "DidyaDooDB.popupWhenAllGood"), False)
    eq(ev(lua, "T.settings().minFood"), 7)
    eq(ev(lua, "T.settings().enabled.bags"), False)
    eq(ev(lua, "T.settings().enabled.train"), True)
    eq(ev(lua, "T.settings().minAmmo"), None)
    eq(ev(lua, "T.settings().reagentMin ~= nil"), True)


@case("16 globals audit: only the allowed globals are written, no Blizzard table replaced")
def _():
    lua = new_lua()
    lua.execute("fresh(); T.stock(); T.equip[18] = 400; T.dur[1] = {10, 100}; "
                + MAGE_SETUP.replace("T.bag(0, 16); ", ""))
    lua.execute("""
      local BEFORE = {}
      for k, v in pairs(_G) do BEFORE[k] = v end
      T.boot()
      T.slash(''); T.slash('check'); T.slash('config'); T.slash('reset'); T.slash('help')
      T.leave(); T.advance(30)
      T.trainer.services = { { name = 'Frostbolt', rank = 'Rank 2', category = 'available', level = 8, cost = 100 } }
      T.fire('TRAINER_SHOW'); T.fire('TRAINER_UPDATE'); T.fire('SPELLS_CHANGED'); T.fire('BAG_UPDATE_DELAYED'); T.advance(1)
      T.canvas._scripts.OnShow(T.canvas)
      T.NEWG, T.CHANGED = {}, {}
      for k, v in pairs(_G) do
        if BEFORE[k] == nil then T.NEWG[#T.NEWG + 1] = k elseif BEFORE[k] ~= v then T.CHANGED[#T.CHANGED + 1] = k end
      end
      table.sort(T.NEWG)
    """)
    new = sorted(lst(ev(lua, "T.NEWG")))
    allowed = sorted(["SLASH_DIDYADOO1", "SLASH_DIDYADOO2", "DidyaDooDB", "DidyaDooCharDB", "DidyaDooPopup", "DidyaDooFrame", "DidyaDooScanTip", "DidyaDooMinimapButton"])
    eq(new, allowed, "new globals")
    eq(lst(ev(lua, "T.CHANGED")), [], "replaced existing globals")
    eq(ev(lua, "SlashCmdList.DIDYADOO ~= nil"), True)
    eq(ev(lua, "#UISpecialFrames"), 1)


@case("18 /didya check ignores the cooldown and needs no visit")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.leave(0)")
    eq(ev(lua, "T.popupShown()"), True, "first popup")
    lua.execute("DidyaDooPopup:Hide(); T.advance(5); T.leave(5)")
    eq(ev(lua, "T.popupShown()"), False, "cooldown")
    lua.execute("T.slash('check')")
    eq(ev(lua, "T.popupShown()"), True, "/didya check ignores the cooldown")


@case("19 deploy.ps1 still parses: reads the .toc list, optional icon, no TalentOrder leftovers")
def _():
    with open(os.path.join(ROOT, "tools", "deploy.ps1"), encoding="utf-8") as fh:
        ps = fh.read()
    assert ps.count("{") == ps.count("}") and ps.count("(") == ps.count(")")
    assert 'DidyaDoo.toc' in ps and 'Test-Path (Join-Path $repo "Media\\icon.tga")' in ps
    assert "TalentOrder" not in ps
    with open(os.path.join(ROOT, "tools", "gen_icons.ps1"), encoding="utf-8") as fh:
        assert "TalentOrder" not in fh.read()
    with open(os.path.join(ROOT, "DidyaDoo.toc"), encoding="utf-8") as fh:
        toc = fh.read()
    if "IconTexture" in toc:  # the icon is optional, but a referenced one must exist
        assert os.path.exists(os.path.join(ROOT, "Media", "icon.tga"))


@case("17 the .toc lists the files in order, Interface 16001, every file exists")
def _():
    with open(os.path.join(ROOT, "DidyaDoo.toc"), encoding="utf-8") as fh:
        toc = fh.read()
    assert "## Interface: 16001" in toc and "## SavedVariablesPerCharacter: DidyaDooCharDB" in toc
    files = toc_files()
    eq(files, ["Data.lua", "Checks.lua", "Trainer.lua", "UI.lua", "Minimap.lua", "Options.lua", "Core.lua"])
    for f in files:
        assert os.path.exists(os.path.join(ROOT, f)), f


# ---------------------------------------------------------------- minimap button

def pt(lua):
    return [ev(lua, "DidyaDooMinimapButton._points[1][%d]" % i) for i in (1, 4, 5)]


@case("20a minimap: created at login at the default 225 degrees, button look")
def _():
    lua = boot("T.bag(0, 16)")
    eq(ev(lua, "DidyaDooMinimapButton:IsShown()"), True)
    eq(ev(lua, "DidyaDooMinimapButton._points[1][2] == Minimap"), True)
    p = pt(lua)
    eq(p[0], "CENTER")
    assert abs(p[1] - (-75 * 0.70710678)) < 1e-6 and abs(p[2] - (-75 * 0.70710678)) < 1e-6, p  # r = 140/2 + 5
    eq((ev(lua, "DidyaDooMinimapButton.width"), ev(lua, "DidyaDooMinimapButton.height"),
        ev(lua, "DidyaDooMinimapButton.strata"), ev(lua, "DidyaDooMinimapButton.level")), (31, 31, "MEDIUM", 8))
    eq(ev(lua, "DidyaDooDB.minimap.angle"), 225)
    eq(ev(lua, "DidyaDooDB.minimap.hide"), False)
    tex = lst(ev(lua, "(function() local o = {} for _, f in ipairs(T.frames) do if f._type == 'Texture' and f._parent == "
                      "DidyaDooMinimapButton then o[#o+1] = f.texture .. '|' .. f.width end end return o end)()"))
    eq(tex, ["Interface\\Minimap\\UI-Minimap-Background|20", "Interface\\AddOns\\DidyaDoo\\Media\\icon|18",
             "Interface\\Minimap\\MiniMap-TrackingBorder|53"])
    eq(ev(lua, "DidyaDooMinimapButton.highlight"), "Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")


@case("20b minimap: created hidden when saved as hidden")
def _():
    lua = boot("DidyaDooDB = { minimap = { hide = true, angle = 90 } }")
    eq(ev(lua, "DidyaDooMinimapButton:IsShown()"), False)
    p = pt(lua)
    assert abs(p[1]) < 1e-6 and abs(p[2] - 75) < 1e-6, p


@case("20c /didya minimap toggles, persists and prints; help lists it")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.chat = {}; T.slash('minimap')")
    eq(ev(lua, "DidyaDooMinimapButton:IsShown()"), False)
    eq(ev(lua, "DidyaDooDB.minimap.hide"), True)
    eq(lst(ev(lua, "T.chat")), ["|cff33ff99Didya Doo|r: Minimap button hidden. Type /didya minimap to bring it back."])
    lua.execute("T.chat = {}; T.slash('minimap')")
    eq(ev(lua, "DidyaDooMinimapButton:IsShown()"), True)
    eq(ev(lua, "DidyaDooDB.minimap.hide"), False)
    eq(lst(ev(lua, "T.chat")), ["|cff33ff99Didya Doo|r: Minimap button shown."])
    lua.execute("T.chat = {}; T.slash('help')")
    assert any("/didya minimap" in m for m in lst(ev(lua, "T.chat")))


@case("20d minimap clicks: left toggles the window, right opens options, tooltip hidden")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.tip.shown = true; DidyaDooMinimapButton._scripts.OnClick(DidyaDooMinimapButton, 'LeftButton')")
    eq(ev(lua, "DidyaDooFrame:IsShown()"), True)
    eq(ev(lua, "T.tip.shown"), False)
    lua.execute("DidyaDooMinimapButton._scripts.OnClick(DidyaDooMinimapButton, 'LeftButton')")
    eq(ev(lua, "DidyaDooFrame:IsShown()"), False)
    lua.execute("DidyaDooMinimapButton._scripts.OnClick(DidyaDooMinimapButton, 'RightButton')")
    eq(ev(lua, "T.opened"), 7)
    eq(lst(ev(lua, "DidyaDooMinimapButton.clicks")), ["LeftButtonUp", "RightButtonUp"])


@case("20e minimap drag: angle from the cursor, saved on stop, highlight locked meanwhile")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("DidyaDooMinimapButton._scripts.OnDragStart(DidyaDooMinimapButton)")
    eq(ev(lua, "DidyaDooMinimapButton.locked"), True)
    lua.execute("T.cursor = { 600, 400 }; DidyaDooMinimapButton._scripts.OnUpdate()")  # right of center
    p = pt(lua)
    assert abs(p[1] - 75) < 1e-6 and abs(p[2]) < 1e-6, p
    lua.execute("T.cursor = { 500, 480 }; DidyaDooMinimapButton._scripts.OnUpdate()")  # above
    p = pt(lua)
    assert abs(p[1]) < 1e-6 and abs(p[2] - 75) < 1e-6, p
    eq(ev(lua, "DidyaDooDB.minimap.angle"), 225, "not saved until the drag stops")
    lua.execute("DidyaDooMinimapButton._scripts.OnDragStop(DidyaDooMinimapButton)")
    assert abs(ev(lua, "DidyaDooDB.minimap.angle") - 90) < 1e-6
    eq(ev(lua, "DidyaDooMinimapButton._scripts.OnUpdate"), None)
    eq(ev(lua, "DidyaDooMinimapButton.locked"), False)
    lua.execute("DidyaDooMinimapButton._scripts.OnDragStart(DidyaDooMinimapButton); T.cursor = { 600, 400 }; "
                "DidyaDooMinimapButton._scripts.OnDragStop(DidyaDooMinimapButton)")
    eq(ev(lua, "DidyaDooDB.minimap.angle"), 0)
    lua.execute("DidyaDooMinimapButton._scripts.OnDragStart(DidyaDooMinimapButton); T.cursor = { 400, 300 }; "
                "DidyaDooMinimapButton._scripts.OnDragStop(DidyaDooMinimapButton)")
    assert abs(ev(lua, "DidyaDooDB.minimap.angle") - 225) < 1e-6  # normalized to 0-360


@case("20f square minimap: the point is pushed out to the square edge")
def _():
    lua = boot("GetMinimapShape = function() return 'SQUARE' end; DidyaDooDB = { minimap = { hide = false, angle = 225 } }")
    p = pt(lua)
    assert abs(p[1] + 75) < 1e-6 and abs(p[2] + 75) < 1e-6, p
    lua.execute("DidyaDooDB.minimap.angle = 30; T.ns.SetMinimapShown(true); DidyaDooMinimapButton._scripts.OnDragStart(DidyaDooMinimapButton); "
                "T.cursor = { 600, 458 }; DidyaDooMinimapButton._scripts.OnUpdate()")  # about 30 degrees
    p = pt(lua)
    assert abs(p[1] - 75) < 1e-6 and 0 < p[2] < 75, p


@case("20g minimap tooltip: red missed lines, All set, yellow unknowns, hints")
def _():
    lua = boot("T.bag(0, 16); T.put(0,1,200,25)")  # water missed, train unknown
    lua.execute("DidyaDooMinimapButton._scripts.OnEnter(DidyaDooMinimapButton)")
    eq(ev(lua, "T.tip.title"), "Didya Doo")
    eq(ev(lua, "T.tip.anchor"), "ANCHOR_LEFT")
    eq(ev(lua, "T.tip.shown"), True)
    lines = [(l[1], l[2], l[3], l[4], l[5]) for l in lst(ev(lua, "T.tip.lines"))]
    eq(lines[0][0], "Water: 0 / 20")
    assert lines[0][1] > 0.9 and lines[0][2] < 0.5, lines[0]  # red
    assert lines[0][4] is True
    unk = [l for l in lines if l[0].startswith("Train spells: ")]
    eq(len(unk), 1)
    assert unk[0][1] == 1 and unk[0][2] > 0.7 and unk[0][3] == 0, unk  # yellow
    assert not any(l[0] == "All set." for l in lines)
    eq([l[0] for l in lines[-4:]], [" ", "Left-click: checklist", "Right-click: settings", "Drag: move"])
    lua.execute("DidyaDooMinimapButton._scripts.OnLeave(); ")
    eq(ev(lua, "T.tip.shown"), False)
    lua = boot("T.stock()")
    lua.execute("DidyaDooMinimapButton._scripts.OnEnter(DidyaDooMinimapButton)")
    lines = [(l[1], l[2], l[3], l[4]) for l in lst(ev(lua, "T.tip.lines"))]
    eq(lines[0][0], "All set.")
    assert lines[0][2] > 0.9 and lines[0][1] < 0.5, lines[0]  # green
    assert lines[1][0].startswith("Train spells: ")  # unknown still listed


@case("20h /didya reset restores the minimap angle and keeps hide")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.slash('minimap'); DidyaDooDB.minimap.angle = 10; T.chat = {}; T.slash('reset')")
    eq(ev(lua, "DidyaDooDB.minimap.angle"), 225)
    eq(ev(lua, "DidyaDooDB.minimap.hide"), True)
    p = pt(lua)
    assert abs(p[1] + 75 * 0.70710678) < 1e-6, p
    eq(lst(ev(lua, "T.chat")), ["|cff33ff99Didya Doo|r: Window and button positions reset."])


@case("20i options checkbox calls SetMinimapShown")
def _():
    lua = boot("T.bag(0, 16)")
    lua.execute("T.calls = {}; local orig = T.ns.SetMinimapShown; T.ns.SetMinimapShown = function(v) T.calls[#T.calls+1] = v; orig(v) end")
    lua.execute("T.canvas._scripts.OnShow(T.canvas)")
    cbs = lst(ev(lua, CHECKS))
    lua.globals().CB = cbs[2]  # sound, all good, minimap
    eq(ev(lua, "CB.checked"), True, "reflects the saved state")
    lua.execute("CB:SetChecked(false); CB._scripts.OnClick(CB)")
    eq(lst(ev(lua, "T.calls")), [False])
    eq(ev(lua, "DidyaDooMinimapButton:IsShown()"), False)


def main():
    fails = 0
    for name, fn in CASES:
        try:
            fn()
            print("PASS  " + name)
        except Exception:
            fails += 1
            print("FAIL  " + name)
            traceback.print_exc()
    print("\n%d passed, %d failed" % (len(CASES) - fails, fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
