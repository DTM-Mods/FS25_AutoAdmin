"""modDesc, texts, shipped files and hooks (docs/specs/package.md, PKG)."""
import re
import struct

from harness import MODDESC, ROOT, SCRIPTS, TEXTS_DE, TEXTS_EN, check, load_script, new_game, test

# the texts that get a name (string.format with %s, or a notice / answer with a name)
NAMED = {"aa_confirm_promote", "aa_confirm_demote", "aa_confirm_super", "aa_confirm_forget", "aa_result_admin",
         "aa_result_super", "aa_result_member", "aa_result_forgotten", "aa_notice_welcomeAdmin",
         "aa_notice_welcomeSuper", "aa_notice_firstSuper", "aa_notice_remembered", "aa_notice_promoted",
         "aa_notice_promotedSuper", "aa_notice_demoted"}


@test
def moddesc():
    check(MODDESC.get("descVersion") == "116", "PKG-001 descVersion 116")
    check(MODDESC.find("title").findtext("en") == "Auto Admin", "PKG-001 the English title")
    check(MODDESC.findtext("iconFilename") == "icon_autoAdmin.dds", "PKG-001 the icon")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer supported")
    check(SCRIPTS == ["scripts/AutoAdmin.lua", "scripts/AutoAdminEvents.lua", "scripts/gui/AutoAdminGui.lua",
                      "scripts/gui/AutoAdminDialog.lua"], f"PKG-001 the four scripts, in that order: {SCRIPTS}")


@test
def the_action():
    actions = [a.get("name") for a in MODDESC.find("actions")]
    check(actions == ["AUTOADMIN_OPEN"], f"PKG-002 one action: {actions}")
    bindings = [(b.get("device"), b.get("input")) for ab in MODDESC.find("inputBinding")
                for b in ab.iter("binding") if ab.get("action") == "AUTOADMIN_OPEN"]
    check(bindings == [("KB_MOUSE_DEFAULT", "KEY_lalt KEY_a")],
          f"PKG-002 Left Alt + A on the keyboard, nothing on a controller: {bindings}")
    check(TEXTS_EN["input_AUTOADMIN_OPEN"] == "Open the admin screen (Auto Admin)", "PKG-002 the name in the controls")


def used_keys():
    keys = set()
    for rel in SCRIPTS:
        keys |= set(re.findall(r'"(aa_[A-Za-z0-9_]+)', (ROOT / rel).read_text(encoding="utf-8")))
    keys |= set(re.findall(r"\$l10n_(\w+)", (ROOT / "gui" / "AutoAdminDialog.xml").read_text(encoding="utf-8")))
    return keys | {"input_AUTOADMIN_OPEN"}


@test
def the_texts():
    keys = used_keys()
    missing = sorted(k for k in keys if not TEXTS_EN.get(k) or not TEXTS_DE.get(k))
    check(len(keys) > 60 and not missing, f"PKG-003 every key used has an English and a German text: {missing}")
    check(NAMED <= keys, f"PKG-003 the named texts are used: {sorted(NAMED - keys)}")

    def marks(text):
        return re.findall(r"%[a-z%]", text)

    for key in TEXTS_EN:
        want = ["%s"] if key in NAMED else ["%d", "%d"] if key == "aa_subtitle" else []
        check(marks(TEXTS_EN[key]) == want, f"PKG-003 {key}: English placeholders {marks(TEXTS_EN[key])}")
        check(marks(TEXTS_DE[key]) == want, f"PKG-003 {key}: German placeholders {marks(TEXTS_DE[key])}")


@test
def the_docs_match_the_scripts():
    game = new_game()
    roles = [game.ev(f"AutoAdmin.ROLE_KEYS[{r}]") for r in (0, 1, 2)]
    check(roles == ["member", "admin", "superAdmin"] and game.ev("AutoAdmin.FILENAME") == "admins.xml",
          "PKG-004 the scripts' three roles and file")
    desc = MODDESC.find("description")
    en, de = desc.findtext("en"), desc.findtext("de")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for text, where, key, file_, names, no_password in (
            (en, "English description", "Left Alt+A", "modSettings/FS25_AutoAdmin/admins.xml",
             ("Super admin:", "Admin:", "Member:"), "No password is saved"),
            (de, "German description", "Linke Alt-Taste+A", "modSettings/FS25_AutoAdmin/admins.xml",
             ("Super-Admin:", "Admin:", "Mitglied:"), "Es wird nirgends ein Passwort gespeichert"),
            (readme, "README", "Left Alt + A", "modSettings/FS25_AutoAdmin/admins.xml",
             ("**Super admin**", "**Admin**", "**Member**"), "No password")):
        check(key in text, f"PKG-004 the {where} names the key")
        check(file_ in text, f"PKG-004 the {where} names the file")
        check(all(n in text for n in names), f"PKG-004 the {where} names the three roles")
        check(no_password in text, f"PKG-004 the {where} says no password is saved")
    check("Three roles" in en and "Drei Rollen" in de and "role=\"superAdmin\"" in readme,
          "PKG-004 three roles, and the README's file edit uses the role key the scripts read")


@test
def the_shipped_files():
    for rel in SCRIPTS + ["gui/AutoAdminDialog.xml", "gui/autoAdmin_ui.dds", "icon_autoAdmin.dds"]:
        check((ROOT / rel).is_file(), f"PKG-005 {rel} is there")
    head = (ROOT / "gui" / "autoAdmin_ui.dds").read_bytes()[:20]
    check(head[:4] == b"DDS " and struct.unpack("<II", head[12:20]) == (512, 512), "PKG-005 the GUI sheet is 512 x 512")
    lua = (ROOT / "scripts" / "gui" / "AutoAdminDialog.lua").read_text(encoding="utf-8")
    gui = (ROOT / "scripts" / "gui" / "AutoAdminGui.lua").read_text(encoding="utf-8")
    check('"gui/AutoAdminDialog.xml"' in lua and '"gui/autoAdmin_ui.dds"' in gui,
          "PKG-005 the scripts load exactly these files")


ORDER_SETUP = """
ORDER = {}
function FSBaseMission.onConnectionFinishedLoading(m, c) table.insert(ORDER, 'game join') end
function Mission00.loadMission00Finished(m) table.insert(ORDER, 'game loaded') end
function PlayerInputComponent.registerGlobalPlayerActionEvents(c) table.insert(ORDER, 'game input') end
local add = UserManager.addMasterUser
function UserManager.addMasterUser(self, user) table.insert(ORDER, 'game add') add(self, user) end
ORIGINAL = {join = FSBaseMission.onConnectionFinishedLoading, loaded = Mission00.loadMission00Finished,
    input = PlayerInputComponent.registerGlobalPlayerActionEvents, add = UserManager.addMasterUser}
"""


@test
def the_hooks():
    game = new_game(setup=ORDER_SETUP)
    check(game.ev("FSBaseMission.onConnectionFinishedLoading ~= ORIGINAL.join and Mission00.loadMission00Finished"
                  " ~= ORIGINAL.loaded and PlayerInputComponent.registerGlobalPlayerActionEvents ~= ORIGINAL.input"
                  " and UserManager.addMasterUser ~= ORIGINAL.add"), "PKG-010 the four game functions are hooked")
    check(game.ev("#MOD_LISTENERS == 1 and MOD_LISTENERS[1] == AutoAdmin"), "PKG-010 the event listener is registered")
    game.run("FSBaseMission.autoAdminJoinHandler = function() table.insert(ORDER, 'mod join') end;"
             " Mission00.autoAdminLoadedHandler = function() table.insert(ORDER, 'mod loaded') end;"
             " PlayerInputComponent.autoAdminInputHandler = function() table.insert(ORDER, 'mod input') end;"
             " UserManager.autoAdminAddedHandler = function() table.insert(ORDER, 'mod add') end;"
             " newMission(true); u = User.new('A', 'a', Connection.new());"
             " FSBaseMission.onConnectionFinishedLoading(g_currentMission, u.connection);"
             " Mission00.loadMission00Finished(g_currentMission);"
             " PlayerInputComponent.registerGlobalPlayerActionEvents({});"
             " g_currentMission.userManager:addMasterUser(u)")
    check(game.ev("table.concat(ORDER, ',')") ==
          "game join,mod join,game loaded,mod loaded,game input,mod input,game add,mod add",
          "PKG-010 the game's function runs first, then the mod's")
    check(game.ev("UserManager.autoAdminAddedHandler ~= nil"), "PKG-010 the password login handler is set")


@test
def loading_again_doesnt_hook_twice():
    game = new_game(setup=ORDER_SETUP)
    game.run("FIRST = {join = FSBaseMission.onConnectionFinishedLoading, loaded = Mission00.loadMission00Finished,"
             " input = PlayerInputComponent.registerGlobalPlayerActionEvents, add = UserManager.addMasterUser};"
             " OLD = AutoAdmin; H = {join = FSBaseMission.autoAdminJoinHandler, add = UserManager.autoAdminAddedHandler,"
             " loaded = Mission00.autoAdminLoadedHandler, input = PlayerInputComponent.autoAdminInputHandler}")
    for rel in SCRIPTS:
        load_script(game.lua, rel)
    check(game.ev("FSBaseMission.onConnectionFinishedLoading == FIRST.join and Mission00.loadMission00Finished =="
                  " FIRST.loaded and PlayerInputComponent.registerGlobalPlayerActionEvents == FIRST.input"
                  " and UserManager.addMasterUser == FIRST.add"), "PKG-011 loading again doesn't hook a second time")
    check(game.ev("AutoAdmin ~= OLD"), "PKG-011 the scripts were loaded again")
    game.run("startServer(true); ORDER = {}; u, c = connectUser('Ann', 'uid-ann');"
             " FSBaseMission.onConnectionFinishedLoading(g_currentMission, c)")
    check(game.ev("table.concat(ORDER, ',')") == "game join", "PKG-011 the game's function runs once")
    check(game.ev("#AutoAdmin.pending") == 1, "PKG-011 the join reaches the newly loaded mod")
    check(game.ev("FSBaseMission.autoAdminJoinHandler == AutoAdmin.onConnectionFinishedLoading"
                  " and FSBaseMission.autoAdminJoinHandler ~= H.join"
                  " and UserManager.autoAdminAddedHandler == AutoAdmin.onMasterUserAdded"
                  " and UserManager.autoAdminAddedHandler ~= H.add"
                  " and Mission00.autoAdminLoadedHandler ~= H.loaded"
                  " and PlayerInputComponent.autoAdminInputHandler ~= H.input"),
          "PKG-011 the hooks call the newly loaded code (the handlers are the new functions)")
    game.run("AutoAdmin:update(3000); s = joinUser('Sue', 'uid-sue'); ORDER = {};"
             " g_currentMission.userManager:addMasterUser(s)")
    check(game.ev("table.concat(ORDER, ',')") == "game add" and game.ev("entryFor('Sue').role") == 2,
          "PKG-011 one password login hook, calling the new code")


@test
def without_the_games_add_master_user():
    game = new_game(setup="UserManager.addMasterUser = nil; JOIN = FSBaseMission.onConnectionFinishedLoading")
    check(game.logged("[AutoAdmin] UserManager.addMasterUser not found: admin password logins are not remembered")
          is not None, "PKG-012 the log says password logins are not remembered")
    check(game.ev("AutoAdmin ~= nil and AutoAdminDialog ~= nil and AutoAdminDataEvent ~= nil")
          and game.ev("FSBaseMission.onConnectionFinishedLoading ~= JOIN") and game.ev("#MOD_LISTENERS") == 1,
          "PKG-012 the rest of the mod still loads and hooks")
    full = new_game()
    check(full.logged("not found") is None, "PKG-012 no such line when the game has the function")
