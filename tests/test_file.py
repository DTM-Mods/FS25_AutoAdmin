"""The list file admins.xml (docs/specs/file.md, FILE)."""
from harness import check, new_game, server, test

P = "autoAdmin.players.player"
ATTRS = {"name", "role", "uniqueUserId", "firstSeen", "lastSeen", "changed", "changedBy", "changedByName", "locked",
         "restored"}


def saved(game):
    """The saved admins.xml as a Python dict (key -> value)."""
    data = game.ev("savedFile()")
    return {} if data is None else dict(data.items())


@test
def where_the_file_is():
    game = server()
    check(game.ev("(AutoAdmin:getFilename())") == "modSettings/FS25_AutoAdmin/admins.xml",
          "FILE-001 admins.xml in the settings folder the game gives the mod")
    game.run("ORDER = {}; local oldFolder, oldCreate = createFolder, createXMLFile;"
             " createFolder = function(p) table.insert(ORDER, 'folder ' .. p) return oldFolder(p) end;"
             " createXMLFile = function(n, p, r) table.insert(ORDER, 'file ' .. p) return oldCreate(n, p, r) end;"
             " AutoAdmin:saveToFile()")
    check(game.ev("table.concat(ORDER, ',')") ==
          "folder modSettings/FS25_AutoAdmin/,file modSettings/FS25_AutoAdmin/admins.xml",
          "FILE-001 the folder is created before the file is written")
    fallback = new_game(setup="g_currentModSettingsDirectory = nil")
    check(fallback.ev("(AutoAdmin:getFilename())") == "profile/modSettings/FS25_AutoAdmin/admins.xml",
          "FILE-001 without a settings folder from the game: <user profile>modSettings/<mod name>/admins.xml")
    fallback.run("AutoAdmin.settingsDirectory = ''")
    check(fallback.ev("(AutoAdmin:getFilename())") == "profile/modSettings/FS25_AutoAdmin/admins.xml",
          "FILE-001 an empty settings folder counts as none")


@test
def reading_when_the_savegame_loads():
    game = server()
    check(game.ev("#AutoAdmin.players") == 0 and game.ev("AutoAdmin.settings.rememberPasswordLogins") is True,
          "FILE-010 without a file the list is empty and remember password logins is on")
    game.run(f"FILES[AutoAdmin:getFilename()] = {{['autoAdmin.settings#rememberPasswordLogins'] = false,"
             f" ['{P}(0)#uniqueUserId'] = 'uid-a', ['{P}(0)#name'] = 'Ann',"
             f" ['{P}(1)#uniqueUserId'] = 'uid-b', ['{P}(1)#name'] = 'Bob',"
             f" ['{P}(3)#uniqueUserId'] = 'uid-d', ['{P}(3)#name'] = 'Dan'}}; startServer(true)")
    check(game.ev("AutoAdmin.settings.rememberPasswordLogins") is False,
          "FILE-010 FILE-011 the setting is read from autoAdmin.settings#rememberPasswordLogins")
    check(game.ev("#AutoAdmin.players") == 2 and game.ev("AutoAdmin.players[1].name") == "Ann"
          and game.ev("AutoAdmin.players[2].name") == "Bob",
          "FILE-011 players are read in order up to the first missing index")
    game.run(f"FILES[AutoAdmin:getFilename()] = {{['{P}(0)#uniqueUserId'] = 'uid-a'}}; startServer(true)")
    check(game.ev("AutoAdmin.settings.rememberPasswordLogins") is True, "FILE-011 the setting is on when missing")
    client = new_game()
    client.run(f"FILES['modSettings/FS25_AutoAdmin/admins.xml'] = {{['{P}(0)#uniqueUserId'] = 'uid-a'}};"
               " newMission(false); AutoAdmin:loadMap('map.xml')")
    check(client.ev("#AutoAdmin.players") == 0, "FILE-010 only the server reads the file")


@test
def the_attributes_of_a_player():
    game = server()
    game.run(f"FILES[AutoAdmin:getFilename()] = {{"
             f"['{P}(0)#uniqueUserId'] = 'uid-a', ['{P}(0)#name'] = 'Ann', ['{P}(0)#role'] = 'superAdmin',"
             f"['{P}(0)#firstSeen'] = '2026-01-01 10:00', ['{P}(0)#lastSeen'] = '2026-02-02 11:00',"
             f"['{P}(0)#changed'] = '2026-01-05 12:00', ['{P}(0)#changedBy'] = 3, ['{P}(0)#changedByName'] = 'Zed',"
             f"['{P}(0)#locked'] = true, ['{P}(0)#restored'] = 7,"
             f"['{P}(1)#uniqueUserId'] = 'uid-b', ['{P}(1)#role'] = 'admin',"
             f"['{P}(2)#uniqueUserId'] = 'uid-c', ['{P}(2)#role'] = 'owner',"
             f"['{P}(3)#uniqueUserId'] = 'uid-d', ['{P}(3)#role'] = 'member'}}; startServer(true)")
    a = game.ev("AutoAdmin.players[1]")
    check((a.uniqueUserId, a.name, a.role, a.firstSeen, a.lastSeen, a.changed, a.changedBy, a.changedByName,
           a.locked, a.restored) == ("uid-a", "Ann", 2, "2026-01-01 10:00", "2026-02-02 11:00", "2026-01-05 12:00", 3,
                                     "Zed", True, 7),
          "FILE-012 every attribute of a player is read")
    b = game.ev("AutoAdmin.players[2]")
    check(b.role == 1, "FILE-012 role admin reads as admin")
    check((b.name, b.firstSeen, b.lastSeen, b.changed, b.changedBy, b.changedByName, b.locked, b.restored)
          == ("?", "", "", "", 4, "", False, 0),
          "FILE-012 missing attributes: name ?, dates empty, given by 4 (the server file), not locked, restored 0")
    check(game.ev("AutoAdmin.players[3].role") == 0 and game.ev("AutoAdmin.players[4].role") == 0,
          "FILE-012 an unknown role and member read as member")
    check(game.ev("AutoAdmin.byUniqueId['uid-b'] == AutoAdmin.players[2]"), "FILE-012 players are found by unique id")
    game.run(f"FILES[AutoAdmin:getFilename()] = {{['{P}(0)#uniqueUserId'] = 'uid-a'}}; startServer(true)")
    check(game.ev("AutoAdmin.players[1].role") == 0, "FILE-012 no role reads as member")


@test
def players_without_id_or_twice_are_skipped():
    game = server()
    game.run(f"FILES[AutoAdmin:getFilename()] = {{"
             f"['{P}(0)#name'] = 'NoId',"
             f"['{P}(1)#uniqueUserId'] = '', ['{P}(1)#name'] = 'Empty',"
             f"['{P}(2)#uniqueUserId'] = 'uid-a', ['{P}(2)#name'] = 'Ann', ['{P}(2)#role'] = 'admin',"
             f"['{P}(3)#uniqueUserId'] = 'uid-a', ['{P}(3)#name'] = 'Ann2', ['{P}(3)#role'] = 'superAdmin',"
             f"['{P}(4)#uniqueUserId'] = 'uid-b', ['{P}(4)#name'] = 'Bob'}}; startServer(true)")
    names = [game.ev(f"AutoAdmin.players[{i}].name") for i in range(1, game.ev("#AutoAdmin.players") + 1)]
    check(names == ["Ann", "Bob"], f"FILE-013 no id, empty id and a second copy are skipped, later ones read: {names}")
    check(game.ev("entryFor('Ann').role") == 1, "FILE-013 the first copy of an id counts")


@test
def a_file_that_cant_be_read():
    game = server()
    game.run("fileExists = function() return true end; LOG = {}; startServer(true)")
    check(game.ev("#AutoAdmin.players") == 0 and game.ev("AutoAdmin.settings.rememberPasswordLogins") is True,
          "FILE-014 an unreadable file leaves the list empty and the setting on")
    check(game.logged("[AutoAdmin] could not read modSettings/FS25_AutoAdmin/admins.xml") is not None,
          "FILE-014 the log says could not read <file>")
    game.run("loadXMLFile = function() return nil end; LOG = {}; startServer(true)")
    check(game.logged("could not read") is not None and game.ev("#AutoAdmin.players") == 0,
          "FILE-014 also when the game gives no handle")


@test
def list_ids():
    game = server()
    game.run(f"FILES[AutoAdmin:getFilename()] = {{['{P}(0)#uniqueUserId'] = 'uid-a', ['{P}(0)#name'] = 'Ann',"
             f" ['{P}(1)#uniqueUserId'] = 'uid-b', ['{P}(1)#name'] = 'Bob',"
             f" ['{P}(2)#uniqueUserId'] = 'uid-c', ['{P}(2)#name'] = 'Cy'}}; startServer(true)")
    check([game.ev(f"AutoAdmin.players[{i}].id") for i in (1, 2, 3)] == [1, 2, 3],
          "FILE-015 ids 1, 2, 3 in the file's order")
    game.run("sue, sueConn = joinUser('Sue', 'uid-sue'); passwordLogin(sue)")
    check(game.ev("entryFor('Sue').id") == 4, "FILE-015 a player added later gets the next id")
    game.run("request(sueConn, AutoAdmin.ACTION.FORGET, 4 - 1, 0); dan = joinUser('Dan', 'uid-dan')")
    check(game.ev("entryFor('Cy')") is None and game.ev("entryFor('Dan').id") == 5,
          "FILE-015 an id is never reused while the savegame runs")
    check(not any(k.endswith("#id") for k in saved(game)), "FILE-015 the id is not saved")
    game.run("startServer(true)")
    check(sorted(game.ev(f"AutoAdmin.players[{i}].id") for i in (1, 2, 3, 4)) == [1, 2, 3, 4],
          "FILE-015 ids start at 1 again after a restart")


@test
def the_whole_file_is_written():
    game = server()
    game.run("sue, sueConn = joinUser('Sue', 'uid-sue'); passwordLogin(sue); bob = joinUser('Bob', 'uid-bob');"
             " cy = joinUser('Cy', 'uid-cy'); request(sueConn, AutoAdmin.ACTION.SET_REMEMBER, 0, 0)")
    data = saved(game)
    check(data.get("autoAdmin#version") == 1, "FILE-020 autoAdmin#version is 1")
    check(data.get("autoAdmin.settings#rememberPasswordLogins") is False, "FILE-020 the setting is written")
    for i, name in enumerate(["Sue", "Bob", "Cy"]):
        attrs = {k.split("#", 1)[1] for k in data if k.startswith(f"{P}({i})#")}
        check(attrs == ATTRS, f"FILE-020 player {i} has exactly the ten attributes: {sorted(attrs)}")
        check(data[f"{P}({i})#name"] == name, f"FILE-020 players are written in list order ({name})")
    check(len(data) == 2 + 3 * len(ATTRS), f"FILE-020 nothing else is written: {sorted(data)}")
    check(not any("pass" in k.lower() and "Logins" not in k for k in data), "FILE-020 no password")
    check(data[f"{P}(0)#role"] == "superAdmin" and data[f"{P}(1)#role"] == "member",
          "FILE-020 roles are written by name")
    game.run("leaveUser(bob); request(sueConn, AutoAdmin.ACTION.FORGET, entryFor('Bob').id, 0)")
    data = saved(game)
    check(data[f"{P}(1)#name"] == "Cy" and not any(k.startswith(f"{P}(2)") for k in data),
          "FILE-020 the file is written whole: a removed player is gone, no stale entries")


@test
def what_was_written_reads_back():
    game = server()
    game.run("CLOCK_DATE = '2026-11-01 09:00'; sue, sueConn = joinUser('Sue', 'uid-sue'); passwordLogin(sue);"
             " CLOCK_DATE = '2026-11-02 10:00'; al, alConn = joinUser('Al', 'uid-al'); passwordLogin(al);"
             " bob = joinUser('Bob', 'uid-bob'); request(sueConn, AutoAdmin.ACTION.SET_ROLE, entryFor('Bob').id, 1);"
             " request(sueConn, AutoAdmin.ACTION.SET_ROLE, entryFor('Bob').id, 0);"
             " entryFor('Al').restored = 3; request(sueConn, AutoAdmin.ACTION.SET_REMEMBER, 0, 0)")
    fields = ["uniqueUserId", "name", "role", "firstSeen", "lastSeen", "changed", "changedBy", "changedByName",
              "locked", "restored"]

    def snapshot():
        return [tuple(game.ev(f"AutoAdmin.players[{i}].{f}") for f in fields)
                for i in range(1, game.ev("#AutoAdmin.players") + 1)]

    before = snapshot()
    game.run("startServer(true)")
    after = snapshot()
    check(after == before and len(after) == 3, f"FILE-021 every player reads back the same: {before} / {after}")
    check(game.ev("AutoAdmin.settings.rememberPasswordLogins") is False, "FILE-021 the setting reads back")
    check(game.ev("entryFor('Bob').locked") is True and game.ev("entryFor('Bob').changedByName") == "Sue",
          "FILE-021 the lock and who gave the role read back")


@test
def a_file_that_cant_be_written():
    game = server()
    game.run("sue, sueConn = joinUser('Sue', 'uid-sue'); passwordLogin(sue); FILES = {};"
             " createXMLFile = function() return 0 end; LOG = {};"
             " d = request(sueConn, AutoAdmin.ACTION.SET_REMEMBER, 0, 0)")
    check(game.logged("[AutoAdmin] could not write modSettings/FS25_AutoAdmin/admins.xml") is not None,
          "FILE-022 the log says could not write <file>")
    check(game.ev("countKeys(FILES)") == 0, "FILE-022 nothing is written")
    check(game.ev("d ~= nil and d.data.message") == "aa_result_rememberOff",
          "FILE-022 the server goes on and answers the request")
    game.run("createXMLFile = function() return nil end; LOG = {}; AutoAdmin:saveToFile()")
    check(game.logged("could not write") is not None and game.ev("countKeys(FILES)") == 0,
          "FILE-022 also when the game gives no handle")
