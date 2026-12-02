"""A player's game (docs/specs/client.md, CLI)."""
from harness import TEXTS_EN, check, new_game, test


def client(master=False):
    """A player's game on a multiplayer server, the admin screen loaded."""
    game = new_game()
    game.run("newMission(false); AutoAdmin:loadMap('map.xml'); Mission00.loadMission00Finished(g_currentMission);"
             f" g_currentMission.isMasterUser = {'true' if master else 'false'};"
             " NOTES = {}; g_currentMission.addIngameNotification = function(self, kind, text)"
             " table.insert(NOTES, {kind = kind, text = text}) end")
    return game


@test
def notices():
    game = client()
    game.run("MODS = {}; local old = g_i18n.getText; g_i18n.getText = function(self, key, mod)"
             " table.insert(MODS, mod); return old(self, key, mod) end;"
             " AutoAdmin.onNotice('aa_notice_promoted', 'Sue', false)")
    check(game.ev("NOTES[1].text") == "Sue made you an admin." and game.ev("NOTES[1].kind") == 1,
          "CLI-001 a notice: the key's text with the name put in, as the game's OK notification")
    check(game.ev("MODS[1]") == "FS25_AutoAdmin", "CLI-001 the text comes from the mod's own texts (player's language)")
    game.run("AutoAdmin.onNotice('aa_notice_lockedOut', '', true)")
    check(game.ev("NOTES[2].text") == TEXTS_EN["aa_notice_lockedOut"] and game.ev("NOTES[2].kind") == 2,
          "CLI-001 a warning: the critical notification; no name, the text as it is")
    game.run("AutoAdmin.onNotice('aa_error_notAdmin', nil, true)")
    check(game.ev("NOTES[3].text") == TEXTS_EN["aa_error_notAdmin"], "CLI-001 a nil name is no name")
    game.run("g_currentMission.addIngameNotification = nil; AutoAdmin.onNotice('aa_notice_promoted', 'Sue', false)")
    game.run("g_currentMission = nil; AutoAdmin.onNotice('aa_notice_promoted', 'Sue', false)")
    check(game.ev("#NOTES") == 3, "CLI-001 without the game's notifications nothing is shown and there is no error")


@test
def messages_in_a_list():
    game = new_game()
    check(game.ev("AutoAdmin.formatMessage('')") == "" and game.ev("AutoAdmin.formatMessage(nil)") == "",
          "CLI-002 no message: no text")
    check(game.ev("AutoAdmin.formatMessage('aa_result_rememberOn')") == "Password logins are remembered again.",
          "CLI-002 a key: its text")
    check(game.ev("AutoAdmin.formatMessage('aa_result_admin|Bob')") == "Bob is now an admin.",
          "CLI-002 key|name: the text with the name")
    check(game.ev("AutoAdmin.formatMessage('aa_result_admin|Bo|b')") == "Bo|b is now an admin.",
          "CLI-002 the name is everything after the first |")


@test
def revoked_rights_of_another_player():
    game = client(master=True)
    game.run("um = g_currentMission.userManager; me = User.new('Me', 'uid-me', nil); other = User.new('Ot', 'uid-o', nil);"
             " table.insert(um.users, me); table.insert(um.users, other); um:addMasterUser(other);"
             " g_currentMission.playerUserId = me.id; g_inGameMenu = {onMasterUserRemoved = function() MENU = true end};"
             " AutoAdmin.onRevoke(other.id)")
    check(game.ev("other.isMasterUser") is False and game.ev("#um.masterUsers") == 0,
          "CLI-010 the player's admin rights go with the game's removeMasterUser")
    check(game.ev("g_currentMission.isMasterUser") is True and game.ev("MENU") is None,
          "CLI-010 another player's revoke leaves this player's rights and menu alone")
    game.run("um:addMasterUser(other); um.removeMasterUser = nil; UserManager.removeMasterUser = nil;"
             " AutoAdmin.onRevoke(other.id)")
    check(game.ev("other.isMasterUser") is False and game.ev("#um.masterUsers") == 1,
          "CLI-010 without removeMasterUser the admin flag goes off")
    game.run("AutoAdmin.onRevoke(999)")
    check(game.ev("g_currentMission.isMasterUser") is True, "CLI-010 an unknown player: nothing happens")


@test
def revoked_own_rights():
    game = client(master=True)
    game.run("um = g_currentMission.userManager; me = User.new('Me', 'uid-me', nil); table.insert(um.users, me);"
             " um:addMasterUser(me); g_currentMission.playerUserId = me.id;"
             " g_inGameMenu = {onMasterUserRemoved = function(self, user) MENU = user end};"
             " AutoAdminDialog.show(); SERVER_CONNECTION.sent = {}; AutoAdmin.onRevoke(me.id)")
    check(game.ev("me.isMasterUser") is False and game.ev("g_currentMission.isMasterUser") is False,
          "CLI-010 CLI-011 the player's rights go, the game is told")
    check(game.ev("MENU == me"), "CLI-011 the ESC menu's onMasterUserRemoved is told")
    check(game.ev("AutoAdminDialog.isOpen()") is False and game.ev("SERVER_CONNECTION.sent[1].action") == 2,
          "CLI-011 an open admin screen closes")
    game.run("g_currentMission.isMasterUser = true; um:addMasterUser(me);"
             " g_inGameMenu = {isMasterUser = true, updateHasMasterRights = function(self) UPDATED = self.isMasterUser end};"
             " AutoAdmin.onRevoke(me.id)")
    check(game.ev("g_inGameMenu.isMasterUser") is False and game.ev("UPDATED") is False,
          "CLI-011 without onMasterUserRemoved the menu's flag goes off and updateHasMasterRights runs")
    game.run("g_inGameMenu = nil; g_currentMission.inGameMenu = {onMasterUserRemoved = function(self, user) MENU2 = user end};"
             " g_currentMission.isMasterUser = true; um:addMasterUser(me); AutoAdmin.onRevoke(me.id)")
    check(game.ev("MENU2 == me") and game.ev("g_currentMission.isMasterUser") is False,
          "CLI-011 the mission's own menu when there is no global one")


@test
def revoked_own_rights_unknown_player_or_no_menu():
    game = client(master=True)
    game.run("g_currentMission.playerUserId = 77; MENU = nil;"
             " g_inGameMenu = {isMasterUser = true, onMasterUserRemoved = function(self, user) MENU = user end,"
             " updateHasMasterRights = function(self) UPDATED = self.isMasterUser end}; AutoAdmin.onRevoke(77)")
    check(game.ev("MENU") is None and game.ev("g_inGameMenu.isMasterUser") is False and game.ev("UPDATED") is False
          and game.ev("g_currentMission.isMasterUser") is False,
          "CLI-011 this player unknown to the user manager: the menu's flag goes off, updateHasMasterRights runs")
    game.run("g_inGameMenu = {isMasterUser = true}; g_currentMission.isMasterUser = true; AutoAdmin.onRevoke(77)")
    check(game.ev("g_inGameMenu.isMasterUser") is False and game.ev("g_currentMission.isMasterUser") is False,
          "CLI-011 a menu without updateHasMasterRights: only its flag")
    game.run("g_inGameMenu = nil; g_currentMission.inGameMenu = nil; g_currentMission.isMasterUser = true;"
             " AutoAdmin.onRevoke(77)")
    check(game.ev("g_currentMission.isMasterUser") is False, "CLI-011 without a menu only the game's flag changes")


@test
def revoke_without_a_mission():
    game = new_game()
    game.run("g_currentMission = nil; AutoAdmin.onRevoke(5); g_currentMission = {}; AutoAdmin.onRevoke(5)")
    check(game.ev("g_currentMission.isMasterUser") is None, "CLI-012 no mission or user manager: nothing, no error")


@test
def the_client_keeps_the_list():
    game = client(master=True)
    game.run("DATA = {canManage = false, rememberPasswordLogins = true, message = '', entries = {}};"
             " AutoAdmin.onData(DATA)")
    check(game.ev("AutoAdmin.clientData == DATA"), "CLI-020 the client keeps the last list")
    game.run("AutoAdminDialog.show(); D2 = {canManage = true, rememberPasswordLogins = true, message = '', entries = {}};"
             " AutoAdmin.onData(D2)")
    check(game.ev("AutoAdmin.clientData == D2 and AutoAdminDialog.instance.data == D2"),
          "CLI-020 and hands it to the admin screen")


@test
def the_key_is_registered():
    game = client()
    game.run("PlayerInputComponent.registerGlobalPlayerActionEvents({})")
    r = game.ev("g_inputBinding.registered[1]")
    check(game.ev("#g_inputBinding.registered") == 1 and r.action == "AUTOADMIN_OPEN"
          and game.ev("g_inputBinding.registered[1].target == AutoAdmin")
          and game.ev("g_inputBinding.registered[1].callback == AutoAdmin.onOpenKey"),
          "CLI-030 AUTOADMIN_OPEN is registered with the player's global action events")
    check((r.triggerUp, r.triggerDown, r.triggerAlways, r.startActive) == (False, True, False, True),
          "CLI-030 fires once on press, not on release, not while held")
    check(game.ev("g_inputBinding.hidden['event1']") is True, "CLI-030 no help text")
    check(game.ev("GAME_CALLS.input") == 1, "PKG-010 the game's own registerGlobalPlayerActionEvents still runs")


@test
def the_key_opens_the_screen():
    game = client(master=True)
    game.run("g_gui.visible = true; AutoAdmin.onOpenKey()")
    check(game.ev("#g_gui.shown") == 0 and game.ev("#NOTES") == 0, "CLI-031 nothing while a menu or dialog is open")
    game.run("g_gui.visible = false; local m = g_currentMission; g_currentMission = nil; AutoAdmin.onOpenKey();"
             " g_currentMission = m")
    check(game.ev("#g_gui.shown") == 0 and game.ev("#NOTES") == 0, "CLI-031 nothing without a mission")
    game.run("AutoAdmin.isMultiplayer = false; AutoAdmin.onOpenKey(); AutoAdmin.isMultiplayer = true")
    check(game.ev("#g_gui.shown") == 0 and game.ev("NOTES[1].text") == "Auto Admin only works on a multiplayer server."
          and game.ev("NOTES[1].kind") == 2, "CLI-031 single player: the warning")
    game.run("g_currentMission.isMasterUser = false; AutoAdmin.onOpenKey()")
    check(game.ev("#g_gui.shown") == 0 and game.ev("NOTES[2].text") == "Only admins can open the admin screen."
          and game.ev("NOTES[2].kind") == 2, "CLI-031 a client who is not admin: the warning")
    game.run("g_currentMission.isMasterUser = true; AutoAdmin.onOpenKey()")
    check(game.ev("g_gui.shown[1]") == "AutoAdminDialog", "CLI-031 an admin opens the admin screen")
    game.run("g_gui:closeDialog(AutoAdminDialog.instance); g_currentMission.isMasterUser = false;"
             " g_currentMission.isServerFlag = true; AutoAdmin.onOpenKey()")
    check(game.ev("g_gui.shown[2]") == "AutoAdminDialog" and game.ev("#NOTES") == 2,
          "CLI-031 the server's own player opens it without admin rights")
