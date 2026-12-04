"""Roles and admin rights on the server (docs/specs/roles.md, ROLE)."""
from harness import TEXTS_EN, check, new_game, server, test


@test
def roles_and_a_new_player():
    game = server()
    check(game.ev("AutoAdmin.ROLE.MEMBER == 0 and AutoAdmin.ROLE.ADMIN == 1 and AutoAdmin.ROLE.SUPER == 2"),
          "ROLE-001 the roles are 0 member, 1 admin, 2 super admin")
    check(game.ev("AutoAdmin.ROLE_KEYS[0] == 'member' and AutoAdmin.ROLE_KEYS[1] == 'admin' "
                  "and AutoAdmin.ROLE_KEYS[2] == 'superAdmin'"), "ROLE-001 the role names in admins.xml")
    game.run("CLOCK_DATE = '2026-11-18 20:00'; u = joinUser('Ann', 'uid-ann')")
    check(game.ev("entryFor('Ann').role") == 0, "ROLE-001 ROLE-019 a new player is a member")
    check(game.ev("entryFor('Ann').locked") is False and game.ev("entryFor('Ann').restored") == 0,
          "ROLE-001 a new player is not locked out and has a restored count of 0")


@test
def only_a_multiplayer_server_keeps_the_list():
    game = server(multiplayer=False)
    game.run("FILES[AutoAdmin:getFilename()] = {['autoAdmin.players.player(0)#uniqueUserId'] = 'uid-x',"
             " ['autoAdmin.players.player(0)#role'] = 'admin'}")
    game.run("startServer(false)")
    check(game.ev("#AutoAdmin.players") == 0, "ROLE-002 single player reads no file")
    game.run("u = joinUser('Ann', 'uid-ann')")
    check(game.ev("#AutoAdmin.players") == 0 and game.ev("#AutoAdmin.pending") == 0,
          "ROLE-002 single player puts nobody on the list on join")
    game.run("passwordLogin(u)")
    check(game.ev("#AutoAdmin.players") == 0, "ROLE-002 single player ignores password logins")
    check(game.ev("countKeys(FILES)") == 1, "ROLE-002 single player writes no file")

    client = new_game()
    client.run("newMission(false); AutoAdmin:loadMap('map.xml')")
    client.run("u = joinUser('Ann', 'uid-ann'); passwordLogin(u)")
    check(client.ev("#AutoAdmin.players") == 0 and client.ev("countKeys(FILES)") == 0,
          "ROLE-002 a client keeps no list, reads and writes no file, ignores joins and password logins")


@test
def the_host_is_never_on_the_list():
    game = server()
    game.run("host, hostConn = joinUser('Host', 'uid-host', true)")
    check(game.ev("entryFor('Host')") is None, "ROLE-003 the host (local connection) is not put on the list on join")
    game.run("g_currentMission.userManager:addMasterUser(host)")
    check(game.ev("entryFor('Host')") is None, "ROLE-003 the host is not put on the list by a password login")
    game.run("nobody = User.new('NoConn', 'uid-noconn', nil); table.insert(g_currentMission.userManager.users, nobody)"
             "; g_currentMission.userManager:addMasterUser(nobody)")
    check(game.ev("entryFor('NoConn')") is None, "ROLE-003 a player without a connection is never put on the list")
    check(game.ev("countKeys(FILES)") == 0, "ROLE-003 ROLE-016 nothing saved for the host")


@test
def the_server_ready_log_line():
    game = server()
    line = game.logged("server ready")
    check(line == "[AutoAdmin] server ready, 0 players on the list (modSettings/FS25_AutoAdmin/admins.xml). Game "
                  "functions: addMasterUserByConnection=true addMasterUser=true removeMasterUser=true",
          f"ROLE-004 the log names the list, the file and the game functions found: {line}")
    game.run("u = joinUser('Ann', 'uid-ann'); LOG = {}; UserManager.addMasterUserByConnection = nil;"
             " UserManager.removeMasterUser = nil; startServer(true)")
    line = game.logged("server ready")
    check(line is not None and "1 players on the list" in line and "addMasterUserByConnection=false" in line
          and "addMasterUser=true" in line and "removeMasterUser=false" in line,
          f"ROLE-004 missing game functions are reported as false: {line}")
    single = server(multiplayer=False)
    check(single.logged("server ready") is None, "ROLE-004 no server line in single player")


@test
def join_check_waits_3000_ms():
    game = server()
    check(game.ev("AutoAdmin.JOIN_DELAY") == 3000, "ROLE-010 the join check waits 3,000 ms")
    game.run("u, c = connectUser('Ann', 'uid-ann'); FSBaseMission.onConnectionFinishedLoading(g_currentMission, c)")
    check(game.ev("GAME_CALLS.join") == 1, "PKG-010 the game's own onConnectionFinishedLoading still runs")
    game.run("AutoAdmin:update(2999)")
    check(game.ev("entryFor('Ann')") is None, "ROLE-010 not checked before 3,000 ms")
    game.run("AutoAdmin:update(1)")
    check(game.ev("entryFor('Ann')") is not None, "ROLE-010 checked at 3,000 ms")
    game.run("FSBaseMission.onConnectionFinishedLoading(g_currentMission, nil)")
    check(game.ev("#AutoAdmin.pending") == 0, "ROLE-010 a join without a connection is not scheduled")


@test
def join_puts_players_on_the_list():
    game = server()
    game.run("CLOCK_DATE = '2026-11-18 20:00'; ann = joinUser('Ann', 'uid-ann')")
    e = game.ev("entryFor('Ann')")
    check(e.uniqueUserId == "uid-ann" and e.name == "Ann" and e.firstSeen == "2026-11-18 20:00",
          "ROLE-019 a new player is listed by unique id, nickname, first seen = now")
    check(game.ev("AutoAdmin.players[1].lastSeen") == "2026-11-18 20:00", "ROLE-012 last joined = now")
    game.run("CLOCK_DATE = '2026-11-19 08:30'; leaveUser(ann); ann2 = joinUser('Annie', 'uid-ann')")
    check(game.ev("#AutoAdmin.players") == 1, "ROLE-019 the same unique id keeps its entry")
    e = game.ev("AutoAdmin.players[1]")
    check(e.name == "Annie" and e.firstSeen == "2026-11-18 20:00" and e.lastSeen == "2026-11-19 08:30",
          "ROLE-019 ROLE-012 the entry takes the current nickname, keeps first seen, last joined = now")
    game.run("leaveUser(ann2); ann3 = joinUser('', 'uid-ann')")
    check(game.ev("AutoAdmin.players[1].name") == "Annie", "ROLE-019 an empty nickname keeps the name")
    game.run("noname = joinUser(nil, 'uid-noname')")
    check(game.ev("AutoAdmin.byUniqueId['uid-noname'].name") == "?", "ROLE-019 a player without nickname is '?'")
    game.run("empty = joinUser('', 'uid-empty')")
    check(game.ev("AutoAdmin.byUniqueId['uid-empty'].name") == "?", "ROLE-019 a new player with an empty nickname is '?'")
    fmt = game.ev("(function() local f; local old = getDate; getDate = function(x) f = x; return old(x) end;"
                  " joinUser('Fmt', 'uid-fmt'); getDate = old; return f end)()")
    check(fmt == "%Y-%m-%d %H:%M", f"ROLE-019 the date format is YYYY-MM-DD HH:MM: {fmt}")


@test
def every_join_check_saves_and_updates_open_screens():
    game = server()
    game.run("admin = joinUser('Ann', 'uid-ann'); entryFor('Ann').role = 1; admin.isMasterUser = true;"
             " viewer, viewerConn = joinUser('Vic', 'uid-vic'); viewer.isMasterUser = true;"
             " AutoAdmin.subscribers[viewerConn] = true; FILES = {}; viewerConn.sent = {}")
    game.run("CLOCK_DATE = '2026-12-01 10:00'; bob = joinUser('Bob', 'uid-bob')")
    check(game.ev("savedFile() ~= nil and savedFile()['autoAdmin.players.player(2)#lastSeen']") == "2026-12-01 10:00",
          "ROLE-012 the join check saves the list")
    check(game.ev("#sentOf(viewerConn, AutoAdminDataEvent)") == 1, "ROLE-012 an open admin screen gets the new list")


@test
def admins_get_their_rights_back_on_join():
    game = server()
    game.run("FILES[AutoAdmin:getFilename()] = {"
             "['autoAdmin.players.player(0)#uniqueUserId'] = 'uid-sue', ['autoAdmin.players.player(0)#name'] = 'Sue',"
             "['autoAdmin.players.player(0)#role'] = 'superAdmin', ['autoAdmin.players.player(0)#restored'] = 4,"
             "['autoAdmin.players.player(1)#uniqueUserId'] = 'uid-al', ['autoAdmin.players.player(1)#name'] = 'Al',"
             "['autoAdmin.players.player(1)#role'] = 'admin'}; startServer(true)")
    game.run("LOG = {}; al, alConn = joinUser('Al', 'uid-al'); sue, sueConn = joinUser('Sue', 'uid-sue')")
    check(game.ev("al.isMasterUser") and game.ev("sue.isMasterUser"), "ROLE-013 admins and super admins get admin rights")
    check(game.ev("entryFor('Al').restored") == 1 and game.ev("entryFor('Sue').restored") == 5,
          "ROLE-013 the restored count goes up by 1")
    check(game.logged("[AutoAdmin] Al joined: admin, admin rights given") is not None
          and game.logged("[AutoAdmin] Sue joined: superAdmin, admin rights given") is not None,
          "ROLE-013 the log line names the player and the role")
    al = game.ev("lastOf(alConn, AutoAdminNoticeEvent)")
    sue = game.ev("lastOf(sueConn, AutoAdminNoticeEvent)")
    check(al.key == "aa_notice_welcomeAdmin" and al.arg == "Al" and al.isWarning is False,
          "ROLE-013 an admin gets the welcome back notice with their name")
    check(sue.key == "aa_notice_welcomeSuper" and sue.arg == "Sue", "ROLE-013 a super admin gets the super admin notice")
    check(TEXTS_EN["aa_notice_welcomeAdmin"] == "Welcome back, %s: your admin rights are restored."
          and TEXTS_EN["aa_notice_welcomeSuper"] == "Welcome back, %s: your super admin rights are restored.",
          "ROLE-013 the welcome back texts")
    check(game.ev("entryFor('Al').role") == 1 and game.ev("entryFor('Sue').role") == 2,
          "ROLE-021 the mod's own grant changes no role")


@test
def players_with_rights_get_no_second_grant():
    game = server()
    game.run("FILES[AutoAdmin:getFilename()] = {"
             "['autoAdmin.players.player(0)#uniqueUserId'] = 'uid-al', ['autoAdmin.players.player(0)#name'] = 'Al',"
             "['autoAdmin.players.player(0)#role'] = 'admin', ['autoAdmin.players.player(0)#restored'] = 2};"
             " startServer(true)")
    game.run("al, alConn = connectUser('Al', 'uid-al'); FSBaseMission.onConnectionFinishedLoading(g_currentMission, alConn);"
             " g_currentMission.userManager:addMasterUserByConnection(alConn); grants = #g_currentMission.userManager.masterUsers;"
             " AutoAdmin:update(3000)")
    check(game.ev("#g_currentMission.userManager.masterUsers") == game.ev("grants"), "ROLE-014 no second grant")
    check(game.ev("entryFor('Al').restored") == 2, "ROLE-014 the restored count stays")
    check(game.ev("lastOf(alConn, AutoAdminNoticeEvent)") is None, "ROLE-014 no notice")


@test
def members_get_nothing_on_join():
    game = server()
    game.run("m, mConn = joinUser('Mo', 'uid-mo')")
    check(game.ev("m.isMasterUser") is False and game.ev("#g_currentMission.userManager.masterUsers") == 0,
          "ROLE-015 a member gets no admin rights on join")
    check(game.ev("lastOf(mConn, AutoAdminNoticeEvent)") is None, "ROLE-015 a member gets no notice on join")


@test
def skipped_join_checks():
    game = server()
    game.run("gone, goneConn = connectUser('Gone', 'uid-gone');"
             " FSBaseMission.onConnectionFinishedLoading(g_currentMission, goneConn); leaveUser(gone);"
             " AutoAdmin:update(3000)")
    check(game.ev("#AutoAdmin.players") == 0 and game.ev("countKeys(FILES)") == 0,
          "ROLE-016 a player who left before the check is skipped and nothing is saved")
    game.run("anon = joinUser('Anon', '')")
    game.run("anon2 = joinUser('Anon2', nil)")
    check(game.ev("#AutoAdmin.players") == 0 and game.ev("countKeys(FILES)") == 0,
          "ROLE-016 a player without a unique user id is skipped and nothing is saved")


@test
def join_check_when_the_game_cant_give_rights():
    game = server()
    game.run("FILES[AutoAdmin:getFilename()] = {"
             "['autoAdmin.players.player(0)#uniqueUserId'] = 'uid-al', ['autoAdmin.players.player(0)#name'] = 'Al',"
             "['autoAdmin.players.player(0)#role'] = 'admin', ['autoAdmin.players.player(0)#restored'] = 2};"
             " startServer(true); UserManager.addMasterUserByConnection = nil; UserManager.addMasterUser = nil;"
             " LOG = {}; al, alConn = joinUser('Al', 'uid-al')")
    check(game.ev("al.isMasterUser") is False and game.logged("[AutoAdmin] can't make Al admin") is not None,
          "ROLE-018 ROLE-020 the game has neither function: no admin rights")
    check(game.ev("entryFor('Al').restored") == 2, "ROLE-018 ROLE-020 the restored count stays as it is")
    check(game.logged("admin rights given") is None
          and game.logged("[AutoAdmin] Al joined: admin, but the game could not give admin rights") is not None,
          "ROLE-018 the log says the game could not give admin rights, not that they were given")
    check(game.ev("lastOf(alConn, AutoAdminNoticeEvent)") is None, "ROLE-018 ROLE-020 no welcome back notice")
    check(game.ev("entryFor('Al').lastSeen") not in (None, "") and game.ev("countKeys(FILES)") > 0,
          "ROLE-018 the rest of the check still happens: last joined is set and the list saved")


@test
def how_admin_rights_are_given():
    game = server()
    game.run("u, c = joinUser('Ann', 'uid-ann'); calls = {};"
             " local um = g_currentMission.userManager;"
             " um.addMasterUserByConnection = function(self, conn) table.insert(calls, 'byConnection'); UserManager.addMasterUserByConnection(self, conn) end;"
             " AutoAdmin:grant(u)")
    check(game.ev("calls[1]") == "byConnection" and game.ev("u.isMasterUser"),
          "ROLE-020 addMasterUserByConnection is used when the player has a connection")
    game.run("v = User.new('Vic', 'uid-vic', nil); table.insert(g_currentMission.userManager.users, v); calls = {};"
             " g_currentMission.userManager.addMasterUser = function(self, user) table.insert(calls, 'addMasterUser'); UserManager.addMasterUser(self, user) end;"
             " AutoAdmin:grant(v)")
    check(game.ev("calls[1]") == "addMasterUser" and game.ev("v.isMasterUser"),
          "ROLE-020 addMasterUser is used without a connection")
    game.run("w, wc = connectUser('Wes', 'uid-wes')")
    game.run("local um = g_currentMission.userManager; um.addMasterUserByConnection = nil;"
             " UserManager.addMasterUserByConnection = nil; calls = {}; AutoAdmin:grant(w)")
    check(game.ev("calls[1]") == "addMasterUser" and game.ev("w.isMasterUser"),
          "ROLE-020 addMasterUser is used when the game has no addMasterUserByConnection")
    game.run("x = connectUser('Xan', 'uid-xan'); local um = g_currentMission.userManager; um.addMasterUser = nil;"
             " UserManager.addMasterUser = nil; LOG = {}; AutoAdmin:grant(x)")
    check(game.logged("[AutoAdmin] can't make Xan admin: the game has no addMasterUser") is not None
          and game.ev("x.isMasterUser") is False, "ROLE-020 without either function: a log line and no rights")
    check(game.ev("AutoAdmin.granting") is False, "ROLE-021 the grant flag is cleared after a grant")


@test
def own_grants_are_not_password_logins():
    game = server()
    game.run("sue = joinUser('Sue', 'uid-sue'); passwordLogin(sue); al = joinUser('Al', 'uid-al');"
             " AutoAdmin:grant(al)")
    check(game.ev("al.isMasterUser") and game.ev("entryFor('Al').role") == 0,
          "ROLE-021 the mod's own grant does not make a member admin on the list")


@test
def taking_admin_rights_away():
    game = server()
    game.run("u, c = joinUser('Ann', 'uid-ann'); passwordLogin(u); BROADCASTS = {}; AutoAdmin:revoke(u)")
    check(game.ev("u.isMasterUser") is False and game.ev("#g_currentMission.userManager.masterUsers") == 0,
          "ROLE-022 removeMasterUser takes the rights away")
    check(game.ev("#BROADCASTS") == 1 and game.ev("BROADCASTS[1].userId") == game.ev("u:getId()")
          and game.ev("getmetatable(BROADCASTS[1]).__index == AutoAdminRevokeEvent"),
          "ROLE-022 the revoke event with the user id goes to every client")
    game.run("v = joinUser('Vic', 'uid-vic'); v.isMasterUser = true; g_currentMission.userManager.removeMasterUser = nil;"
             " UserManager.removeMasterUser = nil; BROADCASTS = {}; AutoAdmin:revoke(v)")
    check(game.ev("v.isMasterUser") is False and game.ev("#BROADCASTS") == 1,
          "ROLE-022 without removeMasterUser the admin flag goes off, and the event still goes out")


@test
def password_login_of_a_new_player():
    game = server()
    game.run("sue = joinUser('Sue', 'uid-sue'); passwordLogin(sue);"
             " pat, patConn = connectUser('Pat', 'uid-pat'); passwordLogin(pat)")
    check(game.ev("entryFor('Pat') ~= nil and entryFor('Pat').role") == 1,
          "ROLE-030 a password login of a player not yet on the list puts them on it (and makes them admin)")
    check(game.ev("entryFor('Pat').uniqueUserId") == "uid-pat", "ROLE-030 listed by unique id")


@test
def first_password_login_makes_the_super_admin():
    game = server()
    game.run("ann, annConn = joinUser('Ann', 'uid-ann'); viewer, viewerConn = joinUser('Vic', 'uid-vic');"
             " viewer.isMasterUser = true; AutoAdmin.subscribers[viewerConn] = true; viewerConn.sent = {};"
             " AutoAdmin.settings.rememberPasswordLogins = false; FILES = {}; LOG = {};"
             " CLOCK_DATE = '2026-11-20 12:00'; passwordLogin(ann)")
    e = game.ev("entryFor('Ann')")
    check(e.role == 2 and e.changedBy == 2 and e.changed == "2026-11-20 12:00",
          "ROLE-031 the first password login makes a super admin, given by first admin login, even with remember off")
    check(game.logged("[AutoAdmin] Ann is the first super admin (first admin password login)") is not None,
          "ROLE-031 the log line")
    n = game.ev("lastOf(annConn, AutoAdminNoticeEvent)")
    check(n.key == "aa_notice_firstSuper" and n.arg == "Ann", "ROLE-031 the player is told")
    check(TEXTS_EN["aa_notice_firstSuper"] == "%s, you are this server's first super admin. Left Alt+A opens the admin screen.",
          "ROLE-031 the text")
    check(game.ev("savedFile()['autoAdmin.players.player(0)#role']") == "superAdmin", "ROLE-031 the list is saved")
    check(game.ev("#sentOf(viewerConn, AutoAdminDataEvent)") == 1, "ROLE-031 open admin screens get the list")


@test
def later_password_logins_make_admins():
    game = server()
    game.run("sue = joinUser('Sue', 'uid-sue'); passwordLogin(sue); bob, bobConn = joinUser('Bob', 'uid-bob');"
             " AutoAdmin.subscribers[sue.connection] = true; sue.connection.sent = {}; FILES = {}; LOG = {};"
             " passwordLogin(bob)")
    e = game.ev("entryFor('Bob')")
    check(e.role == 1 and e.changedBy == 1, "ROLE-032 a later password login makes an admin, given by admin password")
    check(game.logged("[AutoAdmin] Bob logged in with the admin password: now an admin") is not None,
          "ROLE-032 the log line")
    n = game.ev("lastOf(bobConn, AutoAdminNoticeEvent)")
    check(n.key == "aa_notice_remembered" and n.arg == "Bob"
          and TEXTS_EN["aa_notice_remembered"] == "%s, the server remembers you as an admin from now on.",
          "ROLE-032 the player is told")
    check(game.ev("savedFile()['autoAdmin.players.player(1)#role']") == "admin", "ROLE-032 the list is saved")
    check(game.ev("#sentOf(sue.connection, AutoAdminDataEvent)") == 1, "ROLE-032 open admin screens get the list")
    check(game.ev("bob.isMasterUser"), "ROLE-032 the player keeps the rights the password gave")


@test
def remember_off_keeps_password_logins_for_the_session():
    game = server()
    game.run("sue = joinUser('Sue', 'uid-sue'); passwordLogin(sue); bob, bobConn = joinUser('Bob', 'uid-bob');"
             " AutoAdmin.settings.rememberPasswordLogins = false; FILES = {}; bobConn.sent = {}; passwordLogin(bob)")
    check(game.ev("bob.isMasterUser") and game.ev("entryFor('Bob').role") == 0,
          "ROLE-036 remember off: admin rights for this session, role stays member")
    check(game.ev("countKeys(FILES)") == 0 and game.ev("#bobConn.sent") == 0,
          "ROLE-036 remember off: nothing saved, no notice")
    # a player the login puts on the list (before their join check): the list is saved and open screens get it
    game.run("viewer, viewerConn = joinUser('Vic', 'uid-vic'); viewer.isMasterUser = true;"
             " AutoAdmin.subscribers[viewerConn] = true; viewerConn.sent = {}; FILES = {};"
             " pat, patConn = connectUser('Pat', 'uid-pat'); passwordLogin(pat)")
    check(game.ev("pat.isMasterUser") and game.ev("entryFor('Pat').role") == 0
          and game.ev("#patConn.sent") == 0, "ROLE-036 a new player: rights for this session, member, no notice")
    check(game.ev("(function() for k, v in pairs(savedFile() or {}) do if v == 'uid-pat' then return true end end"
                  " return false end)()") is True,
          "ROLE-036 a player the login put on the list is saved")
    check(game.ev("#sentOf(viewerConn, AutoAdminDataEvent)") == 1, "ROLE-036 open admin screens get the list")


@test
def password_login_of_an_admin_changes_nothing():
    game = server()
    game.run("sue, sueConn = joinUser('Sue', 'uid-sue'); passwordLogin(sue); al, alConn = joinUser('Al', 'uid-al');"
             " passwordLogin(al); g_currentMission.userManager:removeMasterUser(al);"
             " g_currentMission.userManager:removeMasterUser(sue); FILES = {}; alConn.sent = {}; sueConn.sent = {};"
             " before = entryFor('Al').changed; CLOCK_DATE = '2030-01-01 00:00'; passwordLogin(al); passwordLogin(sue)")
    check(game.ev("entryFor('Al').role") == 1 and game.ev("entryFor('Sue').role") == 2
          and game.ev("entryFor('Al').changed == before"), "ROLE-034 an admin's password login changes nothing")
    check(game.ev("countKeys(FILES)") == 0 and game.ev("#alConn.sent + #sueConn.sent") == 0,
          "ROLE-034 nothing saved, no notice")


@test
def password_logins_ignored():
    client = new_game()
    client.run("newMission(false); AutoAdmin:loadMap('map.xml'); u = connectUser('Ann', 'uid-ann'); passwordLogin(u)")
    check(client.ev("#AutoAdmin.players") == 0, "ROLE-035 ignored on a client")
    single = server(multiplayer=False)
    single.run("u = connectUser('Ann', 'uid-ann'); passwordLogin(u)")
    check(single.ev("#AutoAdmin.players") == 0, "ROLE-035 ignored in single player")
    game = server()
    game.run("host = connectUser('Host', 'uid-host', true); passwordLogin(host)")
    check(game.ev("#AutoAdmin.players") == 0, "ROLE-035 ignored for the host")
    game.run("u = connectUser('Ann', 'uid-ann'); AutoAdmin.granting = true;"
             " g_currentMission.userManager:addMasterUser(u); AutoAdmin.granting = false")
    check(game.ev("#AutoAdmin.players") == 0, "ROLE-035 ignored while the mod grants rights itself")
    game.run("UserManager.autoAdminAddedHandler(g_currentMission.userManager, nil)")
    check(game.ev("#AutoAdmin.players") == 0, "ROLE-035 a login without a user is ignored")
    game.run("FILES = {}; noid = connectUser('NoId', ''); passwordLogin(noid); nil2 = connectUser('Nil', nil);"
             " passwordLogin(nil2)")
    check(game.ev("#AutoAdmin.players") == 0 and game.ev("countKeys(FILES)") == 0 and game.ev("noid.isMasterUser"),
          "ROLE-035 a player without a unique user id: the login works, the list doesn't change, nothing saved")


@test
def demoted_players_are_locked_out():
    game = server()
    game.run("sue, sueConn = joinUser('Sue', 'uid-sue'); passwordLogin(sue); bob, bobConn = joinUser('Bob', 'uid-bob');"
             " passwordLogin(bob)")
    check(game.ev("entryFor('Bob').locked") is False, "ROLE-040 an admin from the password is not locked")
    game.run("request(sueConn, AutoAdmin.ACTION.SET_ROLE, entryFor('Bob').id, 0)")
    check(game.ev("entryFor('Bob').locked") is True, "ROLE-040 demoted in the admin screen: locked out")
    game.run("request(sueConn, AutoAdmin.ACTION.SET_ROLE, entryFor('Bob').id, 1)")
    check(game.ev("entryFor('Bob').locked") is False and game.ev("bob.isMasterUser"),
          "ROLE-040 promoting again lifts the lock")
    game.run("request(sueConn, AutoAdmin.ACTION.SET_ROLE, entryFor('Bob').id, 0); request(sueConn, AutoAdmin.ACTION.SET_ROLE, entryFor('Bob').id, 2)")
    check(game.ev("entryFor('Bob').locked") is False, "ROLE-040 promoting to super admin lifts the lock too")
    game.run("AutoAdmin:setRole(entryFor('Sue'), 0, AutoAdmin.BY.FILE)")
    check(game.ev("entryFor('Sue').locked") is False, "ROLE-040 only a demotion by a player locks")


@test
def a_locked_out_login_is_undone():
    game = server()
    check(game.ev("AutoAdmin.REVOKE_DELAY") == 1500, "ROLE-041 the undo waits 1,500 ms")
    game.run("bob, bobConn = joinUser('Bob', 'uid-bob'); entryFor('Bob').locked = true; LOG = {}; BROADCASTS = {};"
             " FILES = {}; passwordLogin(bob, false)")
    check(game.ev("bob.isMasterUser") is True, "ROLE-041 the login works for a moment")
    check(game.logged("[AutoAdmin] Bob logged in with the admin password but was demoted by a super admin: undone")
          is not None, "ROLE-041 the log line")
    game.run("AutoAdmin:update(1499)")
    check(game.ev("bob.isMasterUser") is True, "ROLE-041 not undone before 1,500 ms")
    game.run("AutoAdmin:update(1)")
    check(game.ev("bob.isMasterUser") is False and game.ev("#BROADCASTS") == 1,
          "ROLE-041 undone at 1,500 ms, even without a super admin on the list; the revoke goes to every client")
    n = game.ev("lastOf(bobConn, AutoAdminNoticeEvent)")
    check(n.key == "aa_notice_lockedOut" and n.isWarning is True and TEXTS_EN["aa_notice_lockedOut"] ==
          "A super admin removed your admin rights: the admin password doesn't make you admin on this server.",
          "ROLE-041 the warning")
    check(game.ev("entryFor('Bob').role") == 0 and game.ev("entryFor('Bob').locked") is True,
          "ROLE-041 the role stays member, the lock stays")
    check(game.ev("countKeys(FILES)") == 0, "ROLE-041 nothing on the list changed, nothing saved")


@test
def undo_skipped_when_things_changed():
    game = server()
    # left the server
    game.run("bob, bobConn = joinUser('Bob', 'uid-bob'); entryFor('Bob').locked = true; BROADCASTS = {};"
             " passwordLogin(bob, false); leaveUser(bob); AutoAdmin:update(1500)")
    check(game.ev("#BROADCASTS") == 0, "ROLE-042 the player left: no undo")
    # lost the rights meanwhile
    game.run("bob, bobConn = joinUser('Bob', 'uid-bob'); passwordLogin(bob, false);"
             " g_currentMission.userManager:removeMasterUser(bob); bobConn.sent = {}; AutoAdmin:update(1500)")
    check(game.ev("#BROADCASTS") == 0 and game.ev("#bobConn.sent") == 0, "ROLE-042 no admin rights anymore: no undo")
    # promoted meanwhile
    game.run("passwordLogin(bob, false); entryFor('Bob').role = 1; entryFor('Bob').locked = false; AutoAdmin:update(1500)")
    check(game.ev("bob.isMasterUser") and game.ev("#BROADCASTS") == 0, "ROLE-042 promoted meanwhile: no undo")
    game.run("entryFor('Bob').role = 0; entryFor('Bob').locked = true; AutoAdmin:schedule('lockout', bob.connection, 0);"
             " entryFor('Bob').locked = false; AutoAdmin:update(1)")
    check(game.ev("bob.isMasterUser") and game.ev("#BROADCASTS") == 0, "ROLE-042 no longer locked: no undo")


@test
def delayed_jobs_and_their_clock():
    game = server()
    game.run("AutoAdmin:update(5000)")
    check(game.ev("AutoAdmin.clock") == 0, "ROLE-050 the clock doesn't run while no job waits")
    game.run("order = {}; AutoAdmin.onJoinDue = function(self, c) table.insert(order, 'join' .. c) end;"
             " AutoAdmin.onLockoutDue = function(self, c) table.insert(order, 'lock' .. c) end;"
             " AutoAdmin:schedule('join', 1, 100); AutoAdmin:schedule('lockout', 2, 100);"
             " AutoAdmin:schedule('join', 3, 50); AutoAdmin:schedule('join', 4, 300); AutoAdmin:update(100)")
    check(game.ev("table.concat(order, ',')") == "join1,lock2,join3",
          "ROLE-050 due jobs run in the order they were scheduled; later ones wait")
    check(game.ev("#AutoAdmin.pending") == 1 and game.ev("AutoAdmin.clock") == 100, "ROLE-050 the clock ran 100 ms")
    game.run("AutoAdmin:update(200)")
    check(game.ev("table.concat(order, ',')") == "join1,lock2,join3,join4", "ROLE-050 the last job at its time")
    client = new_game()
    client.run("newMission(false); AutoAdmin:loadMap('map.xml'); AutoAdmin:schedule('join', 1, 0); AutoAdmin:update(10)")
    check(client.ev("AutoAdmin.clock") == 0 and client.ev("#AutoAdmin.pending") == 1,
          "ROLE-050 the clock only runs on the server")


@test
def leaving_the_savegame_drops_jobs():
    game = server()
    game.run("u, c = connectUser('Ann', 'uid-ann'); FSBaseMission.onConnectionFinishedLoading(g_currentMission, c);"
             " AutoAdmin.subscribers[c] = true; AutoAdmin.clientData = {}; AutoAdmin:deleteMap()")
    check(game.ev("#AutoAdmin.pending") == 0 and game.ev("countKeys(AutoAdmin.subscribers)") == 0
          and game.ev("AutoAdmin.clientData") is None,
          "ROLE-051 deleteMap drops waiting jobs, subscriptions and the client's copy of the list")
    game.run("AutoAdmin:update(3000)")
    check(game.ev("entryFor('Ann')") is None, "ROLE-051 a dropped join check never runs")
