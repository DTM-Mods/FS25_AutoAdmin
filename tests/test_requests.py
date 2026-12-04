"""Requests from the admin screen (docs/specs/requests.md, REQ)."""
from harness import TEXTS_EN, check, server, test

# Sue: super admin (first password login), Al: admin (later password login), Bob: member, all online.
SETUP = ("sue, sueConn = joinUser('Sue', 'uid-sue'); passwordLogin(sue);"
         " al, alConn = joinUser('Al', 'uid-al'); passwordLogin(al);"
         " bob, bobConn = joinUser('Bob', 'uid-bob'); A = AutoAdmin.ACTION; BROADCASTS = {}")


def game_with_players():
    game = server()
    game.run(SETUP)
    return game


@test
def who_may_do_what():
    game = game_with_players()
    game.run("host, hostConn = connectUser('Host', 'uid-host', true)")
    check(game.ev("(AutoAdmin:getAccess(hostConn))") == 2, "REQ-001 the host may change things")
    check(game.ev("(AutoAdmin:getAccess(sueConn))") == 2, "REQ-001 a super admin may change things")
    game.run("g_currentMission.userManager:removeMasterUser(sue)")
    check(game.ev("(AutoAdmin:getAccess(sueConn))") == 2,
          "REQ-001 a super admin may change things even without admin rights right now")
    check(game.ev("(AutoAdmin:getAccess(alConn))") == 1, "REQ-001 an admin with admin rights may only look")
    game.run("g_currentMission.userManager:removeMasterUser(al)")
    check(game.ev("(AutoAdmin:getAccess(alConn))") == 0, "REQ-001 an admin without admin rights right now may do nothing")
    check(game.ev("(AutoAdmin:getAccess(bobConn))") == 0, "REQ-001 a member may do nothing")
    game.run("bob.isMasterUser = true")
    check(game.ev("(AutoAdmin:getAccess(bobConn))") == 1, "REQ-001 a member with admin rights right now may look")
    check(game.ev("(AutoAdmin:getAccess(Connection.new()))") == 0, "REQ-001 a connection without a player: nothing")


@test
def players_who_may_do_nothing():
    game = game_with_players()
    game.run("FILES = {}; before = entryFor('Al').role")
    for action, entry, value in (("OPEN", "0", 0), ("SET_ROLE", "entryFor('Al').id", 0),
                                 ("FORGET", "entryFor('Al').id", 0), ("SET_REMEMBER", "0", 0)):
        game.run(f"d = request(bobConn, A.{action}, {entry}, {value}); n = lastOf(bobConn, AutoAdminNoticeEvent)")
        check(game.ev("d") is None and game.ev("#bobConn.sent") == 1,
              f"REQ-002 {action}: a player who may do nothing gets no list, only one notice")
        check(game.ev("n.key") == "aa_error_notAdmin" and game.ev("n.isWarning") is True,
              f"REQ-002 {action}: the warning")
    check(TEXTS_EN["aa_error_notAdmin"] == "Only admins can open the admin screen.", "REQ-002 the warning's text")
    check(game.ev("entryFor('Al').role == before") and game.ev("AutoAdmin.settings.rememberPasswordLogins") is True
          and game.ev("countKeys(FILES)") == 0 and game.ev("AutoAdmin.subscribers[bobConn]") is None,
          "REQ-002 nothing changes, nothing saved, no subscription")


@test
def players_who_may_only_look():
    game = game_with_players()
    game.run("FILES = {}")
    for action, entry, value in (("SET_ROLE", "entryFor('Bob').id", 1), ("FORGET", "entryFor('Bob').id", 0),
                                 ("SET_REMEMBER", "0", 0)):
        game.run(f"d = request(alConn, A.{action}, {entry}, {value})")
        check(game.ev("d.data.message") == "aa_error_superOnly" and game.ev("d.data.canManage") is False
              and game.ev("#d.data.entries") == 3, f"REQ-003 {action}: the list with the message")
    check(TEXTS_EN["aa_error_superOnly"] == "Only super admins can change roles.", "REQ-003 the message's text")
    check(game.ev("entryFor('Bob').role") == 0 and game.ev("entryFor('Bob') ~= nil")
          and game.ev("AutoAdmin.settings.rememberPasswordLogins") is True and game.ev("countKeys(FILES)") == 0,
          "REQ-003 nothing changes, nothing saved")


@test
def opening_and_closing():
    game = game_with_players()
    game.run("d = request(alConn, A.OPEN)")
    check(game.ev("AutoAdmin.subscribers[alConn]") is True, "REQ-010 opening subscribes")
    check(game.ev("d.data.message") == "" and game.ev("d.data.canManage") is False
          and game.ev("d.data.rememberPasswordLogins") is True and game.ev("#d.data.entries") == 3,
          "REQ-010 the list without a message, may not change things, remember on")
    game.run("AutoAdmin.settings.rememberPasswordLogins = false; d = request(sueConn, A.OPEN)")
    check(game.ev("d.data.canManage") is True and game.ev("d.data.rememberPasswordLogins") is False,
          "REQ-010 a super admin may change things; the setting is sent as it is")
    game.run("request(alConn, A.CLOSE)")
    check(game.ev("AutoAdmin.subscribers[alConn]") is None and game.ev("#alConn.sent") == 0,
          "REQ-011 closing ends the subscription, no answer")
    game.run("AutoAdmin.subscribers[bobConn] = true; request(bobConn, A.CLOSE)")
    check(game.ev("AutoAdmin.subscribers[bobConn]") is None and game.ev("#bobConn.sent") == 0,
          "REQ-011 closing works for anybody, without the warning")


@test
def the_setting():
    game = game_with_players()
    game.run("LOG = {}; d = request(sueConn, A.SET_REMEMBER, 0, 0)")
    check(game.ev("AutoAdmin.settings.rememberPasswordLogins") is False and game.ev("d.data.message") ==
          "aa_result_rememberOff", "REQ-020 value 0 turns it off")
    check(game.logged("[AutoAdmin] Sue turned remember password logins off") is not None, "REQ-020 the log (off)")
    game.run("LOG = {}; d = request(sueConn, A.SET_REMEMBER, 0, 1)")
    check(game.ev("AutoAdmin.settings.rememberPasswordLogins") is True and game.ev("d.data.message") ==
          "aa_result_rememberOn", "REQ-020 value 1 turns it on")
    check(game.logged("[AutoAdmin] Sue turned remember password logins on") is not None, "REQ-020 the log (on)")
    game.run("d = request(sueConn, A.SET_REMEMBER, 0, 2)")
    check(game.ev("AutoAdmin.settings.rememberPasswordLogins") is False and game.ev("d.data.message") ==
          "aa_result_rememberOff", "REQ-020 any other value turns it off")
    check(TEXTS_EN["aa_result_rememberOn"] == "Password logins are remembered again."
          and TEXTS_EN["aa_result_rememberOff"] == "Password logins are no longer remembered.", "REQ-020 the texts")


@test
def gone_players_and_super_admins_are_refused():
    game = game_with_players()
    game.run("FILES = {}; d = request(sueConn, A.SET_ROLE, 999, 1)")
    check(game.ev("d.data.message") == "aa_error_gone" and game.ev("countKeys(FILES)") == 0,
          "REQ-021 a player no longer on the list: the message, nothing saved")
    check(TEXTS_EN["aa_error_gone"] == "That player is no longer on the list.", "REQ-021 the gone text")
    game.run("d = request(sueConn, A.FORGET, 999, 0)")
    check(game.ev("d.data.message") == "aa_error_gone", "REQ-021 removing a player no longer on the list")
    game.run("request(sueConn, A.SET_ROLE, entryFor('Al').id, 2); FILES = {}; BROADCASTS = {}")
    for action, value in (("SET_ROLE", 0), ("SET_ROLE", 1), ("FORGET", 0)):
        game.run(f"d = request(sueConn, A.{action}, entryFor('Al').id, {value})")
        check(game.ev("d.data.message") == "aa_error_superFixed", f"REQ-021 {action} {value} on a super admin refused")
    check(game.ev("entryFor('Al') ~= nil and entryFor('Al').role") == 2 and game.ev("al.isMasterUser")
          and game.ev("countKeys(FILES)") == 0 and game.ev("#BROADCASTS") == 0,
          "REQ-021 the super admin stays, nothing saved")
    check(TEXTS_EN["aa_error_superFixed"] == "Super admins can't be changed in the game.", "REQ-021 the text")


@test
def the_new_role_is_held_to_the_three_roles():
    game = game_with_players()
    game.run("AutoAdmin.subscribers[alConn] = true; FILES = {}; alConn.sent = {}; before = entryFor('Bob').changed;"
             " CLOCK_DATE = '2031-01-01 00:00'; d = request(sueConn, A.SET_ROLE, entryFor('Bob').id, 0)")
    check(game.ev("d.data.message") == "" and game.ev("countKeys(FILES)") == 0
          and game.ev("entryFor('Bob').changed == before") and game.ev("#alConn.sent") == 0,
          "REQ-022 the role the player has already: the list without a message, nothing changes or is saved")
    game.run("d = request(sueConn, A.SET_ROLE, entryFor('Bob').id, 9)")
    check(game.ev("entryFor('Bob').role") == 2, "REQ-022 a value above 2 is held to super admin")
    game.run("AutoAdmin:onRequest(sueConn, A.SET_ROLE, entryFor('Al').id, -3)")
    check(game.ev("entryFor('Al').role") == 0, "REQ-022 a value below 0 is held to member")


@test
def promotions():
    game = game_with_players()
    game.run("LOG = {}; CLOCK_DATE = '2026-12-01 18:30'; entryFor('Bob').locked = true; masters ="
             " #g_currentMission.userManager.masterUsers; d = request(sueConn, A.SET_ROLE, entryFor('Bob').id, 1)")
    e = game.ev("entryFor('Bob')")
    check((e.role, e.changed, e.changedBy, e.changedByName, e.locked) == (1, "2026-12-01 18:30", 3, "Sue", False),
          "REQ-023 the role, role given now, given by the asking player's nickname, the lock lifted")
    check(game.ev("bob.isMasterUser") and game.ev("#g_currentMission.userManager.masterUsers == masters + 1"),
          "REQ-023 an online target without rights gets them right away")
    n = game.ev("lastOf(bobConn, AutoAdminNoticeEvent)")
    check(n.key == "aa_notice_promoted" and n.arg == "Sue" and n.isWarning is False, "REQ-023 the target is told")
    check(game.ev("d.data.message") == "aa_result_admin|Bob", "REQ-023 the answer")
    check(game.logged("[AutoAdmin] Sue made Bob admin") is not None, "REQ-023 the log")
    game.run("LOG = {}; masters = #g_currentMission.userManager.masterUsers; bobConn.sent = {};"
             " d = request(sueConn, A.SET_ROLE, entryFor('Bob').id, 2)")
    check(game.ev("entryFor('Bob').role") == 2 and game.ev("#g_currentMission.userManager.masterUsers == masters"),
          "REQ-023 a target who has rights already gets no second grant")
    n = game.ev("lastOf(bobConn, AutoAdminNoticeEvent)")
    check(n.key == "aa_notice_promotedSuper" and n.arg == "Sue", "REQ-023 promoted to super admin: told")
    check(game.ev("d.data.message") == "aa_result_super|Bob", "REQ-023 the super admin answer")
    check(game.logged("[AutoAdmin] Sue made Bob superAdmin") is not None, "REQ-023 the super admin log")
    check(TEXTS_EN["aa_notice_promoted"] == "%s made you an admin."
          and TEXTS_EN["aa_notice_promotedSuper"] == "%s made you a super admin."
          and TEXTS_EN["aa_result_admin"] == "%s is now an admin."
          and TEXTS_EN["aa_result_super"] == "%s is now a super admin.", "REQ-023 the texts")
    # an offline target: role set, nobody to grant or tell
    game.run("cy, cyConn = joinUser('Cy', 'uid-cy'); leaveUser(cy); cyConn.sent = {}; masters ="
             " #g_currentMission.userManager.masterUsers; d = request(sueConn, A.SET_ROLE, entryFor('Cy').id, 1)")
    check(game.ev("entryFor('Cy').role") == 1 and game.ev("#cyConn.sent") == 0
          and game.ev("#g_currentMission.userManager.masterUsers == masters"),
          "REQ-023 an offline target: the role only, no grant, no notice")
    # asked by the host without a nickname
    game.run("host, hostConn = connectUser(nil, 'uid-host', true); dan = joinUser('Dan', 'uid-dan');"
             " d = request(hostConn, A.SET_ROLE, entryFor('Dan').id, 1)")
    check(game.ev("entryFor('Dan').changedByName") == "?" and game.ev("lastOf(dan.connection, AutoAdminNoticeEvent).arg")
          == "?", "REQ-023 the asking player without a nickname is ?")


@test
def promotion_when_the_game_cant_give_rights():
    game = game_with_players()
    game.run("UserManager.addMasterUserByConnection = nil; UserManager.addMasterUser = nil;"
             " g_currentMission.userManager.addMasterUserByConnection = nil;"
             " g_currentMission.userManager.addMasterUser = nil; LOG = {}; bobConn.sent = {};"
             " d = request(sueConn, A.SET_ROLE, entryFor('Bob').id, 1)")
    check(game.ev("entryFor('Bob').role") == 1 and game.ev("d.data.message") == "aa_result_admin|Bob"
          and game.logged("[AutoAdmin] Sue made Bob admin") is not None,
          "REQ-029 the role is set and the answer and log are as in REQ-023")
    check(game.ev("bob.isMasterUser") is False
          and game.logged("[AutoAdmin] can't make Bob admin: the game has no addMasterUser") is not None,
          "REQ-029 the target gets no rights, and the log says so")
    check(game.ev("lastOf(bobConn, AutoAdminNoticeEvent)") is None, "REQ-029 the target gets no 'made you an admin' notice")


@test
def demotions():
    game = game_with_players()
    game.run("LOG = {}; CLOCK_DATE = '2026-12-02 07:00'; d = request(sueConn, A.SET_ROLE, entryFor('Al').id, 0)")
    e = game.ev("entryFor('Al')")
    check((e.role, e.changed, e.changedBy, e.changedByName, e.locked) == (0, "2026-12-02 07:00", 3, "Sue", True),
          "REQ-024 the role, role given, given by, locked out")
    check(game.ev("al.isMasterUser") is False and game.ev("#BROADCASTS") == 1
          and game.ev("BROADCASTS[1].userId == al:getId()"), "REQ-024 an online target loses the rights right away")
    n = game.ev("lastOf(alConn, AutoAdminNoticeEvent)")
    check(n.key == "aa_notice_demoted" and n.arg == "Sue" and n.isWarning is True, "REQ-024 the warning")
    check(TEXTS_EN["aa_notice_demoted"] == "%s made you a member: your admin rights were removed."
          and TEXTS_EN["aa_result_member"] == "%s is now a member.", "REQ-024 the texts")
    check(game.ev("d.data.message") == "aa_result_member|Al", "REQ-024 the answer")
    check(game.logged("[AutoAdmin] Sue made Al member") is not None, "REQ-024 the log")
    # an online admin without rights right now, and an offline one: no revoke, no notice
    game.run("request(sueConn, A.SET_ROLE, entryFor('Bob').id, 1); g_currentMission.userManager:removeMasterUser(bob);"
             " BROADCASTS = {}; bobConn.sent = {}; request(sueConn, A.SET_ROLE, entryFor('Bob').id, 0)")
    check(game.ev("entryFor('Bob').role") == 0 and game.ev("#BROADCASTS") == 0 and game.ev("#bobConn.sent") == 0,
          "REQ-024 a target without rights: no revoke, no notice")
    game.run("cy, cyConn = joinUser('Cy', 'uid-cy'); request(sueConn, A.SET_ROLE, entryFor('Cy').id, 1); leaveUser(cy);"
             " BROADCASTS = {}; cyConn.sent = {}; request(sueConn, A.SET_ROLE, entryFor('Cy').id, 0)")
    check(game.ev("entryFor('Cy').role") == 0 and game.ev("entryFor('Cy').locked") is True
          and game.ev("#BROADCASTS") == 0 and game.ev("#cyConn.sent") == 0,
          "REQ-024 an offline target: role and lock only")


@test
def removing_from_the_list():
    game = game_with_players()
    game.run("d = request(sueConn, A.FORGET, entryFor('Bob').id, 0)")
    check(game.ev("d.data.message") == "aa_error_forget" and game.ev("entryFor('Bob') ~= nil"),
          "REQ-025 an online member stays")
    game.run("leaveUser(al); d = request(sueConn, A.FORGET, entryFor('Al').id, 0)")
    check(game.ev("d.data.message") == "aa_error_forget" and game.ev("entryFor('Al') ~= nil"),
          "REQ-025 an offline admin stays")
    check(TEXTS_EN["aa_error_forget"] == "Only members who are offline can be removed from the list.",
          "REQ-025 the refusal text")
    game.run("LOG = {}; bobId = entryFor('Bob').id; leaveUser(bob); d = request(sueConn, A.FORGET, bobId, 0)")
    check(game.ev("entryFor('Bob')") is None and game.ev("AutoAdmin.byUniqueId['uid-bob']") is None
          and game.ev("#AutoAdmin.players") == 2, "REQ-025 an offline member is removed from the list")
    check(not any(v == "uid-bob" for v in dict(game.ev("savedFile()").items()).values()),
          "REQ-025 and from the file")
    check(game.ev("d.data.message") == "aa_result_forgotten|Bob"
          and TEXTS_EN["aa_result_forgotten"] == "%s was removed from the list.", "REQ-025 the answer")
    check(game.logged("[AutoAdmin] Sue removed Bob from the list") is not None, "REQ-025 the log")
    game.run("CLOCK_DATE = '2027-01-01 00:00'; bob2 = joinUser('Bob', 'uid-bob')")
    e = game.ev("entryFor('Bob')")
    check(e.role == 0 and e.id != game.ev("bobId") and e.firstSeen == "2027-01-01 00:00",
          "REQ-025 joining again: back as a new member")


@test
def after_every_change():
    game = game_with_players()
    game.run("request(alConn, A.OPEN); request(sueConn, A.OPEN); FILES = {}; alConn.sent = {};"
             " d = request(sueConn, A.SET_ROLE, entryFor('Bob').id, 1)")
    check(game.ev("countKeys(FILES)") > 0, "REQ-026 the list is saved")
    check(game.ev("#sentOf(sueConn, AutoAdminDataEvent)") == 1 and game.ev("d.data.message") == "aa_result_admin|Bob",
          "REQ-026 the asking player gets the new list with the message, once")
    other = game.ev("lastOf(alConn, AutoAdminDataEvent)")
    check(other is not None and other.data.message == "" and game.ev("#sentOf(alConn, AutoAdminDataEvent)") == 1,
          "REQ-026 every other open admin screen gets it without a message")
    check(game.ev("(function() for _, e in ipairs(lastOf(alConn, AutoAdminDataEvent).data.entries) do"
                  " if e.name == 'Bob' then return e.role end end end)()") == 1,
          "REQ-026 the other screen's list has the change")


@test
def unknown_actions():
    game = game_with_players()
    game.run("request(alConn, A.OPEN); FILES = {}; alConn.sent = {}; before = entryFor('Bob').role;"
             " d = request(sueConn, 6, entryFor('Bob').id, 1)")
    check(game.ev("entryFor('Bob').role == before") and game.ev("entryFor('Bob') ~= nil")
          and game.ev("AutoAdmin.settings.rememberPasswordLogins") is True,
          "REQ-028 an unknown action changes nothing")
    check(game.ev("countKeys(FILES)") == 0, "REQ-028 an unknown action saves nothing")
    check(game.ev("d.data.message") == "" and game.ev("#d.data.entries") == 3,
          "REQ-028 the player who asked gets the list without a message")
    check(game.ev("#sentOf(alConn, AutoAdminDataEvent)") == 0, "REQ-028 no other admin screen gets it")
    game.run("FILES = {}; d = request(sueConn, 0, 0, 0)")
    check(game.ev("countKeys(FILES)") == 0 and game.ev("d.data.message") == "",
          "REQ-028 an unknown action without a player: the list, nothing saved")


@test
def the_list_it_sends():
    game = game_with_players()
    game.run("cy = joinUser('Cy', 'uid-cy'); leaveUser(cy); entryFor('Al').restored = 4;"
             " entryFor('Cy').locked = true; d = request(sueConn, A.OPEN)")
    rows = {game.ev(f"d.data.entries[{i}].name"): game.ev(f"d.data.entries[{i}]") for i in range(1, 5)}
    for name in ("Sue", "Al", "Bob", "Cy"):
        e, r = game.ev(f"entryFor('{name}')"), rows[name]
        for f in ("id", "name", "role", "firstSeen", "lastSeen", "changed", "changedBy", "changedByName", "locked",
                  "restored"):
            check(r[f] == e[f], f"REQ-030 {name}: {f} is sent as on the list ({r[f]!r} / {e[f]!r})")
    check(rows["Sue"].isYou is True and not any(rows[n].isYou for n in ("Al", "Bob", "Cy")),
          "REQ-030 only the asking player is you")
    check(rows["Al"].online is True and rows["Al"].isAdminNow is True, "REQ-030 online with admin rights")
    check(rows["Bob"].online is True and rows["Bob"].isAdminNow is False, "REQ-030 online without admin rights")
    check(rows["Cy"].online is False and rows["Cy"].isAdminNow is False, "REQ-030 offline")
    check(rows["Al"].restored == 4 and rows["Cy"].locked is True and rows["Al"].changedByName == "",
          "REQ-030 restored count, lock, given by name")
    check(not any(game.ev(f"AutoAdmin:buildList(nil)[{i}].isYou") for i in range(1, 5)),
          "REQ-030 a list for nobody has no you")


@test
def the_list_is_sorted():
    game = server()
    game.run("zed = joinUser('zed', 'u1'); leaveUser(zed); entryFor('zed').role = 2;"
             " alice = joinUser('alice', 'u2'); leaveUser(alice); entryFor('alice').role = 1;"
             " Bob = joinUser('Bob', 'u3'); entryFor('Bob').role = 1;"
             " Dave = joinUser('Dave', 'u4'); leaveUser(Dave);"
             " carl = joinUser('carl', 'u5'); anna = joinUser('anna', 'u6'); leaveUser(anna);"
             " Eve = joinUser('Eve', 'u7')")
    names = [game.ev(f"AutoAdmin:buildList(nil)[{i}].name") for i in range(1, 8)]
    check(names == ["zed", "Bob", "alice", "carl", "Eve", "anna", "Dave"],
          f"REQ-031 super admins, admins, members; online first; then by name ignoring case: {names}")


@test
def open_screens_follow_changes():
    game = game_with_players()
    game.run("request(alConn, A.OPEN); vic, vicConn = joinUser('Vic', 'uid-vic'); vic.isMasterUser = true;"
             " request(vicConn, A.OPEN); leaveUser(vic); alConn.sent = {}; vicConn.sent = {};"
             " cy = joinUser('Cy', 'uid-cy')")
    check(game.ev("#sentOf(alConn, AutoAdminDataEvent)") == 1 and game.ev("lastOf(alConn, AutoAdminDataEvent).data."
                                                                          "message") == "",
          "REQ-040 a join: every subscribed player still on the server gets the new list")
    check(game.ev("AutoAdmin.subscribers[vicConn]") is None and game.ev("#vicConn.sent") == 0,
          "REQ-040 the subscription of a player who left is dropped, nothing sent")
    game.run("alConn.sent = {}; passwordLogin(cy)")
    check(game.ev("#sentOf(alConn, AutoAdminDataEvent)") == 1, "REQ-040 a remembered password login updates screens")


@test
def demoted_viewers_lose_the_list():
    game = game_with_players()
    game.run("request(alConn, A.OPEN); alConn.sent = {}; request(sueConn, A.SET_ROLE, entryFor('Al').id, 0)")
    check(game.ev("#sentOf(alConn, AutoAdminDataEvent)") == 0, "REQ-041 a demoted viewer gets no list anymore")
    check(game.ev("AutoAdmin.subscribers[alConn]") is None, "REQ-041 and their subscription ends")
