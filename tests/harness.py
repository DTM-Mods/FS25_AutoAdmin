"""A small stand-in for Farming Simulator 25, enough to run Auto Admin's real scripts offline.

The four shipped scripts are loaded unchanged, in the modDesc.xml order, into Lua 5.1 (the lupa package) on top of
tests/stubs.lua (the game's user manager, XML files in memory, network connections) and the extra stubs below
(typed network streams, the GUI: elements built from the real gui/AutoAdminDialog.xml, dialogs, input binding).

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
Every check message starts with the IDs of the requirements in docs/specs it checks.

AUTOADMIN_ROOT (environment) points the harness at another copy of the mod (the mutation check uses it).
"""
import os
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

TESTS_DIR = pathlib.Path(__file__).resolve().parent
ROOT = pathlib.Path(os.environ.get("AUTOADMIN_ROOT") or TESTS_DIR.parent).resolve()
MODDESC = ET.parse(ROOT / "modDesc.xml").getroot()
SCRIPTS = [e.get("filename") for e in MODDESC.iter("sourceFile")]
TEXTS_EN = {e.get("name"): e.findtext("en") for e in MODDESC.find("l10n").iter("text")}
TEXTS_DE = {e.get("name"): e.findtext("de") for e in MODDESC.find("l10n").iter("text")}

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped files are never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


# ---------------------------------------------------------------------------------------------------------------
# More of the game: typed streams, the GUI, input. Runs after tests/stubs.lua, before the mod's scripts.
# ---------------------------------------------------------------------------------------------------------------

EXTRA = r"""
-- the game's own hooked functions count their calls, so tests see that they still run
GAME_CALLS = {join = 0, loaded = 0, input = 0}
function FSBaseMission.onConnectionFinishedLoading(mission, connection) GAME_CALLS.join = GAME_CALLS.join + 1 end
function Mission00.loadMission00Finished(mission) GAME_CALLS.loaded = GAME_CALLS.loaded + 1 end
function PlayerInputComponent.registerGlobalPlayerActionEvents(component) GAME_CALLS.input = GAME_CALLS.input + 1 end

function logged(text)
    for _, line in ipairs(LOG) do
        if string.find(line, text, 1, true) then return line end
    end
    return nil
end

-- network streams: one list per stream id; each value keeps its type, so reading in another order fails
STREAMS = {}
local RANGES = {uint8 = {0, 255}, uint16 = {0, 65535}, int32 = {-2147483648, 2147483647}}
local function typedWriter(kind)
    return function(id, value)
        local t = type(value)
        if kind == "bool" then
            assert(t == "boolean", "stream: " .. kind .. " written as " .. t)
        elseif kind == "string" then
            assert(t == "string", "stream: " .. kind .. " written as " .. t)
        else
            assert(t == "number" and value == math.floor(value), "stream: " .. kind .. " written as " .. tostring(value))
            assert(value >= RANGES[kind][1] and value <= RANGES[kind][2], "stream: " .. kind .. " out of range: " .. value)
        end
        STREAMS[id] = STREAMS[id] or {}
        table.insert(STREAMS[id], {kind, value})
    end
end
local function typedReader(kind)
    return function(id)
        local item = table.remove(STREAMS[id] or {}, 1)
        assert(item ~= nil, "stream: read " .. kind .. " past the end")
        assert(item[1] == kind, "stream: read " .. kind .. " but " .. item[1] .. " was written")
        return item[2]
    end
end
for _, kind in ipairs({"UInt8", "UInt16", "Int32", "String", "Bool"}) do
    _G["streamWrite" .. kind] = typedWriter(string.lower(kind))
    _G["streamRead" .. kind] = typedReader(string.lower(kind))
end
function streamKinds(id)
    local out = {}
    for _, item in ipairs(STREAMS[id] or {}) do table.insert(out, item[1]) end
    return table.concat(out, " ")
end
function streamValues(id)
    local out = {}
    for _, item in ipairs(STREAMS[id] or {}) do table.insert(out, tostring(item[2])) end
    return table.concat(out, " ")
end
SERVER_SIDE = {getIsServer = function() return true end}   -- the connection to the server, as a client sees it
CLIENT_SIDE = {getIsServer = function() return false end}  -- the connection to a client, as the server sees it

-- the client's connection to the server
SERVER_CONNECTION = {sent = {}}
function SERVER_CONNECTION:sendEvent(event) table.insert(self.sent, event) end
g_client = {getServerConnection = function() return SERVER_CONNECTION end}

-- GUI elements, built from the real XML (see harness.py, GUI_TREE)
Element = {}
Element.__index = Element
local IMAGE_TAGS = {Bitmap = true, ThreePartBitmap = true, Button = true}
local TEXT_TAGS = {Text = true, Button = true}
function buildElement(desc)
    local e = setmetatable({tag = desc.tag, profile = desc.profile, name = desc.name, id = desc.id,
        onClick = desc.onClick, elements = {}, visible = true, disabled = false, desc = desc}, Element)
    if IMAGE_TAGS[e.tag] then
        e.imageFilenameCalls = 0
        function e:setImageFilename(f) self.imageFilename = f; self.imageFilenameCalls = self.imageFilenameCalls + 1 end
        function e:setImageUVs(state, ...) self.uvs = {...} end
        function e:setImageColor(state, r, g, b, a) self.imageColor = {r, g, b, a} end
    end
    if TEXT_TAGS[e.tag] then
        function e:setTextColor(r, g, b, a) self.textColor = {r, g, b, a} end
    end
    if e.tag == "SmoothList" then
        e.cells = {}
    end
    for _, child in ipairs(desc.children or {}) do
        if e.tag == "SmoothList" and child.tag == "ListItem" then
            e.template = child   -- the game takes the row template out of the list
        else
            table.insert(e.elements, buildElement(child))
        end
    end
    return e
end
function Element:setText(t) self.text = t end
function Element:setVisible(v) self.visible = v end
function Element:getIsVisible() return self.visible end
function Element:setDisabled(d) self.disabled = d end
function Element:invalidateLayout() self.layoutCount = (self.layoutCount or 0) + 1 end
function Element:findByName(name)
    for _, child in ipairs(self.elements) do
        if child.name == name then return child end
        local found = child:findByName(name)
        if found ~= nil then return found end
    end
    return nil
end
function Element:getAttribute(name) return self:findByName(name) end
function Element:walk(fn)
    fn(self)
    for _, child in ipairs(self.elements) do child:walk(fn) end
end
function Element:setDataSource(source) self.dataSource = source end
function Element:setDelegate(delegate) self.delegate = delegate end
function Element:reloadData()
    self.cells = {}
    local n = self.dataSource:getNumberOfItemsInSection(self, 1)
    for i = 1, n do
        local cell = buildElement(self.template)
        self.dataSource:populateCellForItemInSection(self, 1, i, cell)
        self.cells[i] = cell
    end
    self.reloads = (self.reloads or 0) + 1
end
function Element:setSelectedIndex(i)
    self.selectedIndex = i
    if self.delegate ~= nil and self.delegate.onListSelectionChanged ~= nil then
        self.delegate:onListSelectionChanged(self, 1, i)
    end
end

-- MessageDialog, as far as the admin screen uses it
function MessageDialog:onGuiSetupFinished() self.setupFinished = true end
function MessageDialog:onOpen() self.baseOpened = (self.baseOpened or 0) + 1 end
function MessageDialog:onClose() self.baseClosed = (self.baseClosed or 0) + 1 end
function MessageDialog:close() g_gui:closeDialog(self) end

g_gui = {dialogs = {}, loaded = {}, visible = false, shown = {}}
function g_gui:loadGui(path, name, target)
    table.insert(self.loaded, {path = path, name = name})
    local root = buildElement(GUI_TREE(path))
    target.rootElement = root
    root:walk(function(e)
        if e.id ~= nil then target[e.id] = e end
    end)
    self.dialogs[name] = target
    target:onGuiSetupFinished()
    return target
end
function g_gui:showDialog(name)
    table.insert(self.shown, name)
    local dialog = self.dialogs[name]
    self.visible = true
    dialog.guiIsOpen = true
    dialog:onOpen()
end
function g_gui:closeDialog(dialog)
    self.visible = false
    dialog.guiIsOpen = false
    dialog:onClose()
end
function g_gui:getIsGuiVisible() return self.visible end
FocusManager = {setFocus = function(self, element) self.focused = element end}
YESNO = nil
YesNoDialog = {show = function(callback, target, text, title) YESNO = {callback = callback, target = target, text = text, title = title} end}
function answerYesNo(yes)
    local q = YESNO
    YESNO = nil
    q.callback(q.target, yes)
end
GuiUtils = {getUVs = function(rect, size) return {rect[1], rect[2], rect[3], rect[4], size[1], size[2]} end}

-- input
InputAction = {AUTOADMIN_OPEN = "AUTOADMIN_OPEN"}
g_inputBinding = {registered = {}, hidden = {}}
function g_inputBinding:registerActionEvent(action, target, callback, triggerUp, triggerDown, triggerAlways, startActive)
    table.insert(self.registered, {action = action, target = target, callback = callback, triggerUp = triggerUp,
        triggerDown = triggerDown, triggerAlways = triggerAlways, startActive = startActive})
    return true, "event" .. #self.registered
end
function g_inputBinding:setActionEventTextVisibility(id, visible) self.hidden[id] = not visible end

-- scenario helpers (server side)
function startServer(isMultiplayer)
    newMission(true)
    g_currentMission.missionDynamicInfo.isMultiplayer = isMultiplayer ~= false
    BROADCASTS = {}
    AutoAdmin:loadMap("map.xml")
    return g_currentMission.userManager
end
function connectUser(name, uid, isLocal)
    local connection = Connection.new(isLocal)
    local user = User.new(name, uid, connection)
    table.insert(g_currentMission.userManager.users, user)
    return user, connection
end
function joinUser(name, uid, isLocal)
    local user, connection = connectUser(name, uid, isLocal)
    FSBaseMission.onConnectionFinishedLoading(g_currentMission, connection)
    AutoAdmin:update(AutoAdmin.JOIN_DELAY)
    return user, connection
end
function leaveUser(user)
    local users = g_currentMission.userManager.users
    for i = #users, 1, -1 do
        if users[i] == user then table.remove(users, i) end
    end
end
function passwordLogin(user, wait)
    g_currentMission.userManager:addMasterUserByConnection(user.connection)
    if wait ~= false then AutoAdmin:update(AutoAdmin.REVOKE_DELAY) end
end
function entryFor(name)
    for _, entry in ipairs(AutoAdmin.players) do
        if entry.name == name then return entry end
    end
    return nil
end
function sentOf(connection, class)
    local out = {}
    for _, event in ipairs(connection.sent) do
        if getmetatable(event).__index == class then table.insert(out, event) end
    end
    return out
end
function lastOf(connection, class)
    local all = sentOf(connection, class)
    return all[#all]
end
function request(connection, action, entryId, value)
    connection.sent = {}
    AutoAdmin:onRequest(connection, action, entryId or 0, value or 0)
    return lastOf(connection, AutoAdminDataEvent)
end
function savedFile() return FILES[AutoAdmin:getFilename()] end
function countKeys(t) local n = 0 for _ in pairs(t or {}) do n = n + 1 end return n end
"""


def gui_tree(lua, path):
    """The GUI XML at `path` (the mod's directory is "mod/") as nested Lua tables."""
    rel = str(path)
    if rel.startswith("mod/"):
        rel = rel[len("mod/"):]
    root = ET.parse(ROOT / rel).getroot()

    def conv(node):
        children = [conv(c) for c in node if c.tag != "GUIProfiles" and isinstance(c.tag, str)]
        attrs = {"tag": node.tag}
        for k in ("profile", "name", "id", "onClick"):
            if node.get(k) is not None:
                attrs[k] = node.get(k)
        attrs["children"] = lua.table_from(children)
        return lua.table_from(attrs)

    return conv(root)


class Game:
    """One machine with the mod loaded."""

    def __init__(self, lua):
        self.lua = lua
        self.g = lua.globals()

    def run(self, code):
        return self.lua.execute(code)

    def ev(self, expr):
        return self.lua.eval(expr)

    def logged(self, text):
        return self.g.logged(text)

    def text(self, key):
        return TEXTS_EN[key]


def load_script(lua, rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    src = CONTINUE_RE.sub("do end", src)
    run = lua.eval("function(src, name) local fn, err = loadstring(src, name) if fn == nil then error(err, 0) end fn() end")
    run(src, "@" + rel)


def new_game(setup=None, typed_streams=True, scripts=None):
    """A fresh Lua state with the stubs and the mod's scripts. `setup` is Lua run after the stubs, before the mod."""
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    g.AA_TEXTS = lua.table_from(TEXTS_EN)
    load_script_path(lua, TESTS_DIR / "stubs.lua")
    if typed_streams:
        lua.execute(EXTRA)
        g.GUI_TREE = lambda path: gui_tree(lua, path)
    if setup:
        lua.execute(setup)
    for rel in (SCRIPTS if scripts is None else scripts):
        load_script(lua, rel)
    return Game(lua)


def load_script_path(lua, path):
    run = lua.eval("function(src, name) local fn, err = loadstring(src, name) if fn == nil then error(err, 0) end return fn() end")
    return run(path.read_text(encoding="utf-8"), "@" + path.name)


def server(multiplayer=True, setup=None):
    """A dedicated multiplayer server with the mod loaded and the map started."""
    game = new_game(setup=setup)
    game.run(f"startServer({'true' if multiplayer else 'false'})")
    return game
