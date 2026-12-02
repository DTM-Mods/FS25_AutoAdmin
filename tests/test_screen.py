"""The admin screen (docs/specs/screen.md, SCR). The screen is built from the real gui/AutoAdminDialog.xml (each
element a recording stand-in, tests/harness.py) and driven by AutoAdminDialog.lua as the game would."""
import ast
import re
import struct
import xml.etree.ElementTree as ET

from harness import ROOT, TEXTS_EN, check, new_game, test

PRELUDE = """
function E(id, name, role, online, extra)
    local e = {id = id, name = name, role = role, online = online, isAdminNow = false, isYou = false,
        firstSeen = '2026-11-01 10:00', lastSeen = '2026-11-18 20:00', changed = '', changedBy = 0,
        changedByName = '', locked = false, restored = 0}
    for k, v in pairs(extra or {}) do e[k] = v end
    return e
end
function DATA(canManage, remember, message, entries)
    return {canManage = canManage, rememberPasswordLogins = remember, message = message or '', entries = entries or {}}
end
function lastRequest() return SERVER_CONNECTION.sent[#SERVER_CONNECTION.sent] end
function rgba(t) return string.format('%.3f %.3f %.3f %.3f', t[1], t[2], t[3], t[4]) end
function cell(i, name) return D.playerList.cells[i]:getAttribute(name) end
"""

# the screen's colors (screen.md), as rgba() prints them
GOLD, GREEN, MEMBER = "0.851 0.643 0.255 1.000", "0.435 0.749 0.541 1.000", "0.659 0.671 0.639 1.000"
ONLINE, OFFLINE = "0.373 0.816 0.478 1.000", "0.345 0.357 0.337 1.000"
NIGHT, WHITE, OFF = "0.078 0.200 0.149 1.000", "0.957 0.945 0.910 1.000", "0.290 0.298 0.282 1.000"
SHEET = "mod/gui/autoAdmin_ui.dds"

# Sue super admin (you, online, admin now), Al admin (online), Bob member (offline, locked), Cy member (online)
FOUR = ("{E(1, 'Sue', 2, true, {isYou = true, isAdminNow = true, changedBy = 2}),"
        " E(2, 'Al', 1, true, {isAdminNow = true, changedBy = 1, changed = '2026-11-10 09:15', restored = 3}),"
        " E(3, 'Bob', 0, false, {locked = true, changedBy = 3, changedByName = 'Sue', lastSeen = ''}),"
        " E(4, 'Cy', 0, true, {changedBy = 4})}")


def screen(dedicated=False):
    game = new_game()
    game.run(PRELUDE + ("g_dedicatedServer = {};" if dedicated else "") +
             " newMission(false); AutoAdmin:loadMap('map.xml'); Mission00.loadMission00Finished(g_currentMission);"
             " D = AutoAdminDialog.instance")
    return game


def opened(can_manage=True, remember=True, entries=FOUR, message="''"):
    game = screen()
    game.run("AutoAdminDialog.show(); SERVER_CONNECTION.sent = {};"
             f" AutoAdmin.onData(DATA({'true' if can_manage else 'false'}, {'true' if remember else 'false'},"
             f" {message}, {entries}))")
    return game


def select(game, index):
    game.run(f"D.playerList:setSelectedIndex({index})")


@test
def the_screen_is_loaded():
    game = screen()
    check(game.ev("#g_gui.loaded") == 1 and game.ev("g_gui.loaded[1].path") == "mod/gui/AutoAdminDialog.xml"
          and game.ev("g_gui.loaded[1].name") == "AutoAdminDialog" and game.ev("AutoAdminDialog.instance ~= nil"),
          "SCR-001 loaded from gui/AutoAdminDialog.xml as the dialog AutoAdminDialog at the end of mission loading")
    check(game.ev("GAME_CALLS.loaded") == 1, "PKG-010 the game's own loadMission00Finished still runs")
    ded = screen(dedicated=True)
    check(ded.ev("#g_gui.loaded") == 0 and ded.ev("AutoAdminDialog.instance") is None,
          "SCR-001 a dedicated server loads no screen")
    ded.run("g_currentMission.isMasterUser = true; AutoAdmin.onOpenKey(); AutoAdminDialog.show()")
    check(ded.ev("#g_gui.shown") == 0, "SCR-001 without the screen loaded the key opens nothing")


@test
def opening_and_closing():
    game = opened()
    game.run("D.statusText:setText('old'); g_gui:closeDialog(D)")
    check(game.ev("lastRequest().action") == 2 and game.ev("AutoAdminDialog.isOpen()") is False,
          "SCR-002 closing tells the server (close)")
    game.run("SERVER_CONNECTION.sent = {}; AutoAdminDialog.show()")
    check(game.ev("#D.entries") == 0 and game.ev("#D.playerList.cells") == 0 and game.ev("D.data") is None,
          "SCR-002 opening clears the list")
    check(game.ev("D.statusText.text") == "", "SCR-002 opening clears the status line")
    check([game.ev(f"D.{s}.text") for s in ("statSuper", "statAdmin", "statMember")] == ["-", "-", "-"],
          "SCR-002 - for every count")
    check(game.ev("D.subtitleText.text") == "Loading from the server..." and game.ev("D.loadingText.visible") is True
          and game.ev("D.emptyText.visible") is False, "SCR-002 loading as subtitle and in the list")
    check(game.ev("D.detailBox.visible") is False and game.ev("D.detailEmpty.visible") is False,
          "SCR-002 no details")
    check(game.ev("FocusManager.focused == D.playerList"), "SCR-002 the focus is on the player list")
    req = game.ev("SERVER_CONNECTION.sent[1]")
    check(game.ev("#SERVER_CONNECTION.sent") == 1 and req.action == 1, "SCR-002 opening asks the server (open)")
    check(TEXTS_EN["aa_loading"] == "Loading from the server...", "SCR-002 the loading text")


@test
def a_list_for_a_closed_screen():
    game = screen()
    game.run("X = DATA(true, true, 'aa_result_admin|Bob', " + FOUR + "); AutoAdmin.onData(X)")
    check(game.ev("AutoAdmin.clientData == X") and game.ev("D.data") is None and game.ev("#D.entries") == 0
          and game.ev("D.playerList.reloads") is None, "SCR-003 kept by the client, not shown")


@test
def the_header():
    game = opened(entries="{E(1, 'S', 2, false), E(2, 'A', 1, true), E(3, 'B', 1, false), E(4, 'M', 0, true),"
                          " E(5, 'N', 0, false), E(6, 'O', 0, false)}")
    check([game.ev(f"D.{s}.text") for s in ("statSuper", "statAdmin", "statMember")] == ["1", "2", "3"],
          "SCR-010 the counts of super admins, admins and members")
    check(game.ev("D.subtitleText.text") == "2 online now  ·  6 players on the list", "SCR-010 the subtitle")
    check(game.ev("D.loadingText.visible") is False and game.ev("D.emptyText.visible") is False,
          "SCR-011 the loading note is hidden once a list arrived; not empty")
    empty = opened(entries="{}")
    check(empty.ev("D.emptyText.visible") is True and empty.ev("D.loadingText.visible") is False
          and TEXTS_EN["aa_empty"] == "Nobody on the list yet. Every player who joins the server shows up here.",
          "SCR-011 an empty list shows the empty note")
    check([empty.ev(f"D.{s}.text") for s in ("statSuper", "statAdmin", "statMember")] == ["0", "0", "0"]
          and empty.ev("D.subtitleText.text") == "0 online now  ·  0 players on the list",
          "SCR-010 an empty list counts 0")


@test
def the_rows():
    game = opened()
    check(game.ev("#D.playerList.cells") == 4, "SCR-020 one row per player")
    for i, (icon, color, online, badge) in enumerate([("crown", GOLD, True, "Super admin"),
                                                      ("shield", GREEN, True, "Admin"),
                                                      ("user", MEMBER, False, "Member"),
                                                      ("user", MEMBER, True, "Member")], start=1):
        check(game.ev(f"cell({i}, 'avatarTile').aaIcon") == "tile"
              and game.ev(f"cell({i}, 'avatarTile').imageFilename") == SHEET, f"SCR-020 row {i}: the tile")
        check(game.ev(f"cell({i}, 'avatarIcon').aaIcon") == icon
              and game.ev(f"rgba(cell({i}, 'avatarIcon').imageColor)") == color,
              f"SCR-020 row {i}: the role's icon in the role's color")
        check(game.ev(f"cell({i}, 'onlineDot').aaIcon") == "circle"
              and game.ev(f"rgba(cell({i}, 'onlineDot').imageColor)") == (ONLINE if online else OFFLINE),
              f"SCR-020 row {i}: the online / offline dot")
        check(game.ev(f"cell({i}, 'badge').text") == badge
              and game.ev(f"rgba(cell({i}, 'badge').textColor)") == color, f"SCR-020 row {i}: the badge text")
        check(game.ev(f"cell({i}, 'badgeBg').aaIcon") == "solid"
              and game.ev(f"rgba(cell({i}, 'badgeBg').imageColor)") == color[:-5] + "0.160",
              f"SCR-020 row {i}: the badge on the role's color at 16 %")
    check(game.ev("cell(2, 'name').text") == "Al", "SCR-020 the name")
    check(game.ev("cell(1, 'lastDate').text") == "2026-11-18" and game.ev("cell(1, 'lastTime').text") == "20:00",
          "SCR-020 last joined: date and time on two lines")
    check(game.ev("cell(3, 'lastDate').text") == "-" and game.ev("cell(3, 'lastTime').text") == "",
          "SCR-020 never joined: - and nothing")
    game.run("AutoAdmin.onData(DATA(true, true, '', {E(1, 'Odd', 0, true, {lastSeen = '2026-11-18'})}))")
    check(game.ev("cell(1, 'lastDate').text") == "2026-11-18" and game.ev("cell(1, 'lastTime').text") == "",
          "SCR-020 a value without a space stays whole on the first line")


@test
def the_status_line():
    game = opened()
    check(game.ev("cell(1, 'sub').text") == "You  ·  Online, admin now", "SCR-021 you, online with admin rights")
    check(game.ev("cell(4, 'sub').text") == "Online", "SCR-021 online")
    check(game.ev("cell(3, 'sub').text") == "Offline  ·  Locked out", "SCR-021 offline, locked out")


@test
def selection():
    game = opened()
    check(game.ev("D.selectedId") == 1 and game.ev("D.detailName.text") == "Sue", "SCR-022 the first row is selected")
    select(game, 3)
    check(game.ev("D.selectedId") == 3 and game.ev("D.detailName.text") == "Bob",
          "SCR-022 selecting a row shows that player's details")
    game.run("AutoAdmin.onData(DATA(true, true, '', {E(9, 'Zed', 2, true), E(1, 'Sue', 2, true),"
             " E(2, 'Al', 1, true), E(3, 'Bob', 0, false)}))")
    check(game.ev("D.selectedId") == 3 and game.ev("D.playerList.selectedIndex") == 4
          and game.ev("D.detailName.text") == "Bob", "SCR-022 a new list keeps the same player selected (by id)")
    game.run("AutoAdmin.onData(DATA(true, true, '', {E(9, 'Zed', 2, true), E(2, 'Al', 1, true)}))")
    check(game.ev("D.selectedId") == 9 and game.ev("D.playerList.selectedIndex") == 1
          and game.ev("D.detailName.text") == "Zed", "SCR-022 the selected player is gone: the first row")


@test
def the_details():
    game = opened()
    select(game, 2)
    check(game.ev("D.detailAvatarIcon.aaIcon") == "shield" and game.ev("rgba(D.detailAvatarIcon.imageColor)") == GREEN
          and game.ev("rgba(D.detailAccent.imageColor)") == GREEN, "SCR-030 the role's icon and color")
    check(game.ev("D.detailName.text") == "Al" and game.ev("D.detailRole.text") == "Admin"
          and game.ev("rgba(D.detailRole.textColor)") == GREEN, "SCR-030 the name, the role in its color")
    vals = [game.ev(f"D.{v}.text") for v in ("valStatus", "valFirstSeen", "valLastSeen", "valChanged", "valChangedBy",
                                              "valRestored")]
    check(vals == ["Online, admin now", "2026-11-01 10:00", "2026-11-18 20:00", "2026-11-10 09:15", "Admin password",
                   "3"], f"SCR-030 status, first seen, last joined, role given, given by, restored: {vals}")
    game.run("AutoAdmin.onData(DATA(true, true, '', {E(5, 'New', 0, true, {firstSeen = '', lastSeen = ''})}))")
    vals = [game.ev(f"D.{v}.text") for v in ("valFirstSeen", "valLastSeen", "valChanged", "valRestored")]
    check(vals == ["-", "-", "-", "0"], f"SCR-030 empty dates show -: {vals}")
    check(game.ev("D.detailAvatarIcon.aaIcon") == "user" and game.ev("rgba(D.detailRole.textColor)") == MEMBER,
          "SCR-030 a member's icon and color")
    check(game.ev("D.detailBox.visible") is True and game.ev("D.detailEmpty.visible") is False,
          "SCR-033 a selected player: the details show")


@test
def given_by():
    game = opened(entries="{E(1, 'a', 0, true, {changedBy = 1}), E(2, 'b', 0, true, {changedBy = 2}),"
                          " E(3, 'c', 0, true, {changedBy = 3, changedByName = 'Sue'}),"
                          " E(4, 'd', 0, true, {changedBy = 3}), E(5, 'e', 0, true, {changedBy = 4}),"
                          " E(6, 'f', 0, true, {changedBy = 0}), E(7, 'g', 0, true, {changedBy = 5})}")
    got = []
    for i in range(1, 8):
        select(game, i)
        got.append(game.ev("D.valChangedBy.text"))
    check(got == ["Admin password", "First admin login", "Sue", "-", "Server file", "-", "-"],
          f"SCR-031 given by: {got}")


@test
def the_note_under_the_details():
    game = opened()
    select(game, 1)
    check(game.ev("D.detailNote.text") == "Super admins can't be demoted in the game. To remove one, stop the server "
                                          "and edit modSettings/FS25_AutoAdmin/admins.xml.", "SCR-032 a super admin")
    select(game, 3)
    check(game.ev("D.detailNote.text") == "Locked out: a super admin demoted this player, so the admin password "
                                          "won't make them admin.", "SCR-032 a locked-out player")
    select(game, 2)
    check(game.ev("D.detailNote.text") == "", "SCR-032 an admin: no note")
    select(game, 4)
    check(game.ev("D.detailNote.text") == "", "SCR-032 a member: no note")


@test
def no_selected_player():
    game = opened()
    game.run("D:setSelected(nil)")
    check(game.ev("D.detailBox.visible") is False and game.ev("D.detailEmpty.visible") is True
          and TEXTS_EN["aa_selectPlayer"] == "Select a player in the list.",
          "SCR-033 no selected player in a loaded list: select a player")
    empty = opened(entries="{}")
    check(empty.ev("D.detailBox.visible") is False and empty.ev("D.detailEmpty.visible") is False,
          "SCR-033 an empty list: neither")


@test
def the_setting_pill():
    game = opened(remember=True)
    check(game.ev("D.rememberPillText.text") == "On" and game.ev("rgba(D.rememberPill.imageColor)") == GREEN
          and game.ev("rgba(D.rememberPillText.textColor)") == NIGHT, "SCR-040 on: On in green with dark text")
    game = opened(remember=False)
    check(game.ev("D.rememberPillText.text") == "Off" and game.ev("rgba(D.rememberPill.imageColor)") == OFF
          and game.ev("rgba(D.rememberPillText.textColor)") == WHITE, "SCR-040 off: Off in dark gray with white text")
    game = screen()
    game.run("AutoAdminDialog.show()")
    check(game.ev("D.rememberPillText.text") == "Off" and game.ev("rgba(D.rememberPill.imageColor)") == OFF,
          "SCR-040 before the list arrives: Off")


@test
def clicking_the_setting():
    game = opened(can_manage=True, remember=True)
    check(game.ev("D.rememberButton.disabled") is False, "SCR-041 a player who may change things can click it")
    game.run("D:onClickRemember()")
    req = game.ev("lastRequest()")
    check(game.ev("#SERVER_CONNECTION.sent") == 1 and (req.action, req.entryId, req.value) == (5, 0, 0)
          and game.ev("YESNO") is None, "SCR-041 on: a click sends off right away, without a question")
    check(game.ev("D.statusText.text") == "Sending to the server...", "SCR-041 the status line says sending")
    game = opened(can_manage=True, remember=False)
    game.run("D:onClickRemember()")
    check(game.ev("lastRequest().value") == 1, "SCR-041 off: a click sends on")
    game = opened(can_manage=False)
    check(game.ev("D.rememberButton.disabled") is True, "SCR-041 a player who may only look can't click it")
    game.run("D:onClickRemember()")
    check(game.ev("#SERVER_CONNECTION.sent") == 0 and game.ev("D.statusText.text") == "",
          "SCR-041 a click by a player who may only look sends nothing")
    game = screen()
    game.run("AutoAdminDialog.show(); SERVER_CONNECTION.sent = {}; D:onClickRemember()")
    check(game.ev("D.rememberButton.disabled") is True and game.ev("#SERVER_CONNECTION.sent") == 0,
          "SCR-041 before the list arrives: no click")


@test
def the_permission_note():
    game = opened(can_manage=True)
    check(game.ev("D.permissionNote.text") == "You are a super admin: you can change every role except other super "
                                              "admins'. Super admins can only be removed in admins.xml on the server.",
          "SCR-042 a player who may change things")
    game = opened(can_manage=False)
    check(game.ev("D.permissionNote.text") == "Only super admins can change roles.", "SCR-042 one who may only look")
    game = screen()
    game.run("D.permissionNote:setText('x'); AutoAdminDialog.show()")
    check(game.ev("D.permissionNote.text") == "", "SCR-042 empty before the list arrives")


def buttons(game):
    out = {}
    for b in ("primary", "super", "forget"):
        out[b] = (game.ev(f"D.{b}Button.visible"), game.ev(f"D.{b}Button.disabled"), game.ev(f"D.{b}Separator.visible"))
    return out


SHOWN, HIDDEN = (True, False, True), (False, True, False)


@test
def the_button_bar():
    game = opened(can_manage=True)
    select(game, 2)  # an admin
    check(buttons(game) == {"primary": SHOWN, "super": SHOWN, "forget": HIDDEN}
          and game.ev("D.primaryButton.text") == "Make member" and game.ev("D.superButton.text") == "Make super admin",
          f"SCR-050 an admin: Make member, Make super admin: {buttons(game)}")
    select(game, 3)  # an offline member
    check(buttons(game) == {"primary": SHOWN, "super": SHOWN, "forget": SHOWN}
          and game.ev("D.primaryButton.text") == "Make admin" and game.ev("D.forgetButton.text") == "Remove from list",
          "SCR-050 an offline member: Make admin, Make super admin, Remove from list")
    select(game, 4)  # an online member
    check(buttons(game) == {"primary": SHOWN, "super": SHOWN, "forget": HIDDEN}, "SCR-050 an online member: no remove")
    layouts = game.ev("D.buttonBox.layoutCount")
    select(game, 1)  # a super admin
    check(buttons(game) == {"primary": HIDDEN, "super": HIDDEN, "forget": HIDDEN},
          "SCR-050 a super admin: every button hidden and disabled, with its separator")
    check(game.ev("D.buttonBox.layoutCount") > layouts, "SCR-050 the bar is laid out again")
    view = opened(can_manage=False)
    select(view, 2)
    check(buttons(view) == {"primary": HIDDEN, "super": HIDDEN, "forget": HIDDEN},
          "SCR-050 a player who may only look: no buttons")
    game.run("D:setSelected(nil)")
    check(buttons(game) == {"primary": HIDDEN, "super": HIDDEN, "forget": HIDDEN}, "SCR-050 nobody selected: no buttons")


@test
def each_button_asks_first():
    cases = [(2, "onClickPrimary", "Make Al a member? They lose their admin rights right away, and the admin password "
                                   "won't make them admin again.", (3, 2, 0)),
             (3, "onClickPrimary", "Make Bob an admin? They get admin rights now and every time they join.", (3, 3, 1)),
             (4, "onClickSuper", "Make Cy a super admin? This can't be undone in the game: super admins can only be "
                                 "removed in the server's file.", (3, 4, 2)),
             (3, "onClickForget", "Remove Bob from the list? They show up again as a member the next time they join.",
              (4, 3, 0))]
    for index, click, text, request in cases:
        game = opened()
        select(game, index)
        game.run(f"D:{click}()")
        check(game.ev("YESNO.text") == text and game.ev("YESNO.title") == "Server roles"
              and game.ev("#SERVER_CONNECTION.sent") == 0, f"SCR-051 {click} on row {index} asks: {text}")
        game.run("answerYesNo(true)")
        req = game.ev("lastRequest()")
        check(game.ev("#SERVER_CONNECTION.sent") == 1 and (req.action, req.entryId, req.value) == request,
              f"SCR-052 yes sends {request}")
        check(game.ev("D.statusText.text") == "Sending to the server...", "SCR-052 yes: sending")
        game.run(f"D.statusText:setText('before'); SERVER_CONNECTION.sent = {{}}; D:{click}(); answerYesNo(false)")
        check(game.ev("#SERVER_CONNECTION.sent") == 0 and game.ev("D.statusText.text") == "before",
              "SCR-052 no sends nothing")


@test
def buttons_that_do_nothing():
    def nothing(game, clicks, what):
        for click in clicks:
            game.run(f"YESNO = nil; SERVER_CONNECTION.sent = {{}}; D:{click}()")
            check(game.ev("YESNO") is None and game.ev("#SERVER_CONNECTION.sent") == 0,
                  f"SCR-053 {click}: nothing {what}")

    every = ("onClickPrimary", "onClickSuper", "onClickForget")
    game = opened()
    game.run("D:setSelected(nil)")
    nothing(game, every, "without a selected player")
    game = screen()
    game.run("AutoAdminDialog.show(); D.entries = {E(3, 'Bob', 0, false)}; D.selectedId = 3")
    nothing(game, every, "before the list arrives")
    game = opened(can_manage=False)
    select(game, 3)
    nothing(game, every, "for a player who may only look")
    game = opened()
    select(game, 1)
    nothing(game, every, "for a super admin")
    select(game, 2)
    nothing(game, ("onClickForget",), "remove for an admin")
    select(game, 4)
    nothing(game, ("onClickForget",), "remove for an online member")


@test
def the_status_line_shows_answers():
    game = opened(message="'aa_result_admin|Bob'")
    check(game.ev("D.statusText.text") == "Bob is now an admin.", "SCR-054 a message shows in the status line")
    game.run("AutoAdmin.onData(DATA(true, true, '', " + FOUR + "))")
    check(game.ev("D.statusText.text") == "Bob is now an admin.", "SCR-054 a list without a message leaves it")
    game.run("AutoAdmin.onData(DATA(true, true, 'aa_error_gone', " + FOUR + "))")
    check(game.ev("D.statusText.text") == "That player is no longer on the list.", "SCR-054 a message without a name")


@test
def back_closes():
    game = opened()
    game.run("D:onClickBack()")
    check(game.ev("AutoAdminDialog.isOpen()") is False and game.ev("D.guiIsOpen") is False
          and game.ev("lastRequest().action") == 2, "SCR-055 Back closes the screen")


def make_textures_cells():
    tree = ast.parse((ROOT / "tools" / "make_textures.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "CELLS":
            return ast.literal_eval(node.value)
    return None


@test
def the_image_sheet():
    game = screen()
    check((game.ev("AutoAdminGui.SIZE"), game.ev("AutoAdminGui.CELL"), game.ev("AutoAdminGui.INSET")) == (512, 64, 2)
          and game.ev("AutoAdminGui.FILENAME") == "gui/autoAdmin_ui.dds", "SCR-060 512 px sheet, 64 px cells, 2 px inset")
    cells = [game.ev(f"AutoAdminGui.CELLS[{i}]") for i in range(1, game.ev("#AutoAdminGui.CELLS") + 1)]
    check(cells == make_textures_cells(), "SCR-060 the cell order is the one tools/make_textures.py draws")
    head = (ROOT / "gui" / "autoAdmin_ui.dds").read_bytes()[:20]
    check(head[:4] == b"DDS " and struct.unpack("<II", head[12:20]) == (512, 512), "SCR-060 PKG-005 the sheet is 512 x 512")
    game.run("B = buildElement({tag = 'Bitmap'}); AutoAdminGui.setIcon(B, 'chevron')")
    check([game.ev(f"B.uvs[{i}]") for i in range(1, 7)] == [7 * 64 + 2, 1 * 64 + 2, 60, 60, 512, 512]
          and game.ev("B.imageFilename") == SHEET, "SCR-060 cell 16 (chevron): row 2, column 8, inset 2 px")
    game.run("AutoAdminGui.setIcon(B, 'crown')")
    check([game.ev(f"B.uvs[{i}]") for i in range(1, 5)] == [2, 130, 60, 60], "SCR-060 cell 17 (crown): row 3")
    game.run("AutoAdminGui.setIcon(B, 'crown')")
    check(game.ev("B.imageFilenameCalls") == 2, "SCR-060 setting the cell it shows doesn't load the image again")
    game.run("AutoAdminGui.setIcon(B, 'nope')")
    check(game.ev("B.aaIcon") == "crown" and game.ev("B.imageFilenameCalls") == 2,
          "SCR-060 an unknown cell leaves the element as it is")
    game.run("AutoAdminGui.setIcon(nil, 'crown'); AutoAdminGui.setIcon({}, 'crown')")


@test
def every_own_bitmap_gets_a_cell():
    game = opened()
    game.run("MISSING = {}; WRONG = {}; local function check(e)"
             " if e.tag == 'Bitmap' and e.profile ~= nil and e.profile:sub(1, 2) == 'aa' then"
             "  if e.imageFilename ~= 'mod/gui/autoAdmin_ui.dds' then table.insert(MISSING, e.profile .. ':' .. tostring(e.name or e.id)) end"
             "  local c = (e.name or ''):match('^aaImg_(%a+)'); if c ~= nil and e.aaIcon ~= c then table.insert(WRONG, e.name) end"
             " end end;"
             " D.rootElement:walk(check); for _, c in ipairs(D.playerList.cells) do c:walk(check) end;"
             " COUNT = 0; D.rootElement:walk(function(e) if e.tag == 'Bitmap' and e.profile:sub(1, 2) == 'aa' then"
             " COUNT = COUNT + 1 end end)")
    check(game.ev("#MISSING") == 0, f"SCR-061 every aa Bitmap shows the sheet: {game.ev('table.concat(MISSING, \", \")')}")
    check(game.ev("#WRONG") == 0, "SCR-061 aaImg_<cell> elements show that cell")
    root = ET.parse(ROOT / "gui" / "AutoAdminDialog.xml").getroot()
    in_rows = {id(e) for e in root.find(".//ListItem").iter()}
    own = [e for e in root.iter("Bitmap") if (e.get("profile") or "").startswith("aa") and id(e) not in in_rows]
    check(game.ev("COUNT") == len(own) and len(own) > 20 and game.ev("#D.playerList.cells") == 4,
          "SCR-061 the walk saw every aa Bitmap of the screen, and the rows")
    check(game.ev("D.detailAvatarIcon.aaIcon") is not None and game.ev("D.rememberPill.aaIcon") == "solid",
          "SCR-061 the details' icon and the pill get theirs from the script")
    fresh = screen()
    check(fresh.ev("D.detailAvatarIcon.aaIcon") == "user" and fresh.ev("D.rememberPill.aaIcon") == "solid"
          and fresh.ev("D.rootElement:findByName('aaImg_crown').aaIcon") == "crown",
          "SCR-061 set when the screen is set up")


@test
def the_colors():
    game = screen()
    want = {"gold": GOLD, "straw": "0.914 0.780 0.478 1.000", "night": NIGHT, "green": GREEN, "online": ONLINE,
            "offline": OFFLINE, "member": MEMBER, "tile": "0.157 0.169 0.149 1.000", "white": WHITE,
            "dim": "0.600 0.612 0.588 1.000", "red": "0.902 0.412 0.333 1.000", "off": OFF}
    got = {k: game.ev(f"rgba({{AutoAdminGui.getColor('{k}')}})") for k in want}
    check(got == want and game.ev("countKeys(AutoAdminGui.COLOR)") == len(want), f"SCR-062 the colors: {got}")
    check(game.ev("rgba({AutoAdminGui.getColor('nope')})") == WHITE, "SCR-062 an unknown color is white")
    check(game.ev("rgba({AutoAdminGui.getColor('gold', 0.5)})") == GOLD[:-5] + "0.500", "SCR-062 alpha can be given")
    check([game.ev(f"AutoAdminGui.ROLE_COLOR[{r}]") for r in (0, 1, 2)] == ["member", "green", "gold"]
          and [game.ev(f"AutoAdminGui.ROLE_ICON[{r}]") for r in (0, 1, 2)] == ["user", "shield", "crown"],
          "SCR-020 the role colors and icons")


def profiles():
    root = ET.parse(ROOT / "gui" / "AutoAdminDialog.xml").getroot()
    return root, {p.get("name"): p for p in root.iter("Profile")}


def value(profile, tag):
    node = profile.find(tag)
    return None if node is None else node.get("value")


@test
def the_scrollbar_lines_up():
    root, prof = profiles()
    box, lst = prof["aaListSliderBox"], prof["aaList"]
    check(box.get("with") == "anchorTopRight" and lst.get("with") == "anchorTopLeft",
          "SCR-063 the bar is anchored to the card's top right, from a profile")
    check(value(box, "position") == "-8px -84px" and value(lst, "position") == "12px -84px",
          "SCR-063 bar and list start 84 px below the card's top; the bar 8 px in from the right edge")
    check(value(box, "size") == "10px 506px" and value(lst, "size") == "730px 506px",
          "SCR-063 the bar is as high as the list (506 px)")
    slider_box = next(e for e in root.iter("ThreePartBitmap") if e.get("profile") == "aaListSliderBox")
    check(slider_box.find("Slider").get("dataElementId") == "playerList", "SCR-063 the bar scrolls the player list")


@test
def xml_and_script_match():
    root, _ = profiles()
    src = (ROOT / "scripts" / "gui" / "AutoAdminDialog.lua").read_text(encoding="utf-8")
    game = screen()
    used = {n for n in re.findall(r"self\.(\w+)", src) if game.ev(f"type(AutoAdminDialog['{n}'])") != "function"}
    own = set(re.findall(r"self\.(\w+)\s*=[^=]", src))
    ids = {e.get("id") for e in root.iter() if e.get("id")}
    missing = sorted(used - own - ids)
    check(not missing and len(used - own) >= 30, f"SCR-064 every element the script uses is in the XML: {missing}")
    row_names = set(re.findall(r'cell:getAttribute\("(\w+)"\)', src))
    item = root.find(".//ListItem")
    names = {e.get("name") for e in item.iter() if e.get("name")}
    check(row_names and row_names <= names, f"SCR-064 every row element the script uses: {sorted(row_names - names)}")
    clicks = {e.get("onClick") for e in root.iter() if e.get("onClick")} | {root.get("onOpen"), root.get("onClose")}
    bad = [c for c in clicks if game.ev(f"type(AutoAdminDialog['{c}'])") != "function"]
    check(not bad and len(clicks) >= 7, f"SCR-064 every button calls a function the screen has: {bad}")
    keys = set(re.findall(r"\$l10n_(\w+)", (ROOT / "gui" / "AutoAdminDialog.xml").read_text(encoding="utf-8")))
    check(keys and keys <= set(TEXTS_EN), f"SCR-064 every text the XML names is in modDesc: {sorted(keys - set(TEXTS_EN))}")
