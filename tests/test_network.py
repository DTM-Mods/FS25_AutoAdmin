"""The four network events (docs/specs/network.md, NET). Streams are typed (tests/harness.py): reading a value
in another order or as another type than it was written fails."""
from harness import check, new_game, server, test

ENTRY_KINDS = "int32 string uint8 bool bool bool string string string uint8 string bool int32"

SAMPLE = """
SAMPLE = {canManage = true, rememberPasswordLogins = false, message = 'aa_result_admin|Bob', entries = {
  {id = 7, name = 'Bob', role = 1, online = true, isAdminNow = false, isYou = true, firstSeen = '2026-01-01 10:00',
   lastSeen = '2026-02-02 11:00', changed = '2026-03-03 12:00', changedBy = 3, changedByName = 'Sue', locked = false,
   restored = 5},
  {id = 9, name = 'Cy', role = 0, online = false, isAdminNow = false, isYou = false, firstSeen = '', lastSeen = '',
   changed = '', changedBy = 0, changedByName = '', locked = true, restored = 0}}}
"""


def recorder(game, target):
    """Replace AutoAdmin.<target> with a function that records its arguments in CALLS."""
    game.run(f"CALLS = {{}}; AutoAdmin.{target} = function(...) table.insert(CALLS, {{...}}) end")


@test
def the_request_event():
    game = new_game()
    check(game.ev("AutoAdmin.ACTION.OPEN == 1 and AutoAdmin.ACTION.CLOSE == 2 and AutoAdmin.ACTION.SET_ROLE == 3"
                  " and AutoAdmin.ACTION.FORGET == 4 and AutoAdmin.ACTION.SET_REMEMBER == 5"),
          "NET-001 the actions: 1 open, 2 close, 3 set role, 4 remove, 5 the setting")
    game.run("AutoAdminRequestEvent.new(3, 70000, 2):writeStream('s', nil)")
    check(game.ev("streamKinds('s')") == "uint8 int32 uint8" and game.ev("streamValues('s')") == "3 70000 2",
          "NET-001 action (uint8), list id (int32), value (uint8), in that order")
    game.run("CALLS = {}; AutoAdmin.onRequest = function(self, c, a, e, v) table.insert(CALLS, {self, c, a, e, v}) end;"
             " AutoAdminRequestEvent.emptyNew():readStream('s', CLIENT_SIDE)")
    check(game.ev("#CALLS") == 1 and game.ev("CALLS[1][1] == AutoAdmin and CALLS[1][2] == CLIENT_SIDE")
          and [game.ev(f"CALLS[1][{i}]") for i in (3, 4, 5)] == [3, 70000, 2],
          "NET-001 NET-003 read back in the same order, the server runs it with the sender's connection")
    game.run("CALLS = {}; AutoAdminRequestEvent.new(1, 0, 0):run(SERVER_SIDE)")
    check(game.ev("#CALLS") == 0, "NET-003 a request that comes from the server's side is ignored")


@test
def a_client_sends_requests():
    game = new_game()
    game.run("AutoAdmin.sendRequest(1)")
    ev = game.ev("SERVER_CONNECTION.sent[1]")
    check(game.ev("getmetatable(SERVER_CONNECTION.sent[1]).__index == AutoAdminRequestEvent")
          and (ev.action, ev.entryId, ev.value) == (1, 0, 0),
          "NET-002 a request goes over the connection to the server, list id and value 0 when there is none")
    game.run("AutoAdmin.sendRequest(3, 12, 2)")
    ev = game.ev("SERVER_CONNECTION.sent[2]")
    check((ev.action, ev.entryId, ev.value) == (3, 12, 2), "NET-002 list id and value are sent as given")
    game.run("g_client = nil; AutoAdmin.sendRequest(1)")
    check(game.ev("#SERVER_CONNECTION.sent") == 2, "NET-002 without a client connection nothing is sent")


@test
def the_list_event():
    game = new_game()
    game.run(SAMPLE + "AutoAdminDataEvent.new(SAMPLE):writeStream('s', nil)")
    check(game.ev("streamKinds('s')") == "bool bool string uint16 " + ENTRY_KINDS + " " + ENTRY_KINDS,
          "NET-010 the fields and their types, in order")
    check(game.ev("streamValues('s')").startswith("true false aa_result_admin|Bob 2 7 Bob 1 true false true "
                                                  "2026-01-01 10:00 2026-02-02 11:00 2026-03-03 12:00 3 Sue false 5 "),
          "NET-010 the values, in order")
    recorder(game, "onData")
    game.run("AutoAdminDataEvent.emptyNew():readStream('s', SERVER_SIDE)")
    check(game.ev("#CALLS") == 1, "NET-010 NET-012 a client takes the list from the server")
    got = game.ev("CALLS[1][1]")
    check((got.canManage, got.rememberPasswordLogins, got.message) == (True, False, "aa_result_admin|Bob"),
          "NET-010 the head reads back")
    fields = ["id", "name", "role", "online", "isAdminNow", "isYou", "firstSeen", "lastSeen", "changed", "changedBy",
              "changedByName", "locked", "restored"]
    for i in (1, 2):
        for f in fields:
            check(got.entries[i][f] == game.ev(f"SAMPLE.entries[{i}].{f}"), f"NET-010 player {i}: {f} reads back")
    check(game.ev("#(STREAMS['s'] or {})") == 0, "NET-010 everything written is read")


@test
def at_most_1000_players():
    game = new_game()
    check(game.ev("AutoAdminDataEvent.MAX_ENTRIES") == 1000, "NET-011 the limit is 1,000")
    game.run(SAMPLE + "local e = SAMPLE.entries[1]; BIG = {canManage = false, rememberPasswordLogins = true,"
             " message = '', entries = {}}; for i = 1, 1001 do BIG.entries[i] = e end;"
             " AutoAdminDataEvent.new(BIG):writeStream('b', nil)")
    check(game.ev("STREAMS['b'][4][2]") == 1000 and game.ev("#STREAMS['b']") == 4 + 1000 * 13,
          "NET-011 a longer list is cut after the first 1,000")
    recorder(game, "onData")
    game.run("AutoAdminDataEvent.emptyNew():readStream('b', SERVER_SIDE)")
    check(game.ev("#CALLS[1][1].entries") == 1000, "NET-011 1,000 players arrive")


@test
def the_list_only_from_the_server():
    game = new_game()
    recorder(game, "onData")
    game.run(SAMPLE + "AutoAdminDataEvent.new(SAMPLE):run(CLIENT_SIDE)")
    check(game.ev("#CALLS") == 0, "NET-012 a list that doesn't come from the server is ignored")
    game.run("AutoAdminDataEvent.new(SAMPLE):run(SERVER_SIDE)")
    check(game.ev("#CALLS") == 1 and game.ev("CALLS[1][1] == SAMPLE"), "NET-012 a list from the server is taken")


@test
def the_notice_event():
    game = new_game()
    game.run("AutoAdminNoticeEvent.new('aa_notice_promoted', 'Sue', true):writeStream('s', nil)")
    check(game.ev("streamKinds('s')") == "string string bool" and game.ev("streamValues('s')") ==
          "aa_notice_promoted Sue true", "NET-020 key, name, warning, in that order")
    recorder(game, "onNotice")
    game.run("AutoAdminNoticeEvent.emptyNew():readStream('s', SERVER_SIDE)")
    check(game.ev("#CALLS") == 1 and [game.ev(f"CALLS[1][{i}]") for i in (1, 2, 3)] ==
          ["aa_notice_promoted", "Sue", True], "NET-020 a client shows a notice from the server")
    game.run("AutoAdminNoticeEvent.new('aa_notice_promoted', '', false):run(CLIENT_SIDE)")
    check(game.ev("#CALLS") == 1, "NET-020 a notice that doesn't come from the server is ignored")
    srv = server()
    srv.run("a, aConn = joinUser('Ann', 'uid-a'); b, bConn = joinUser('Bob', 'uid-b'); aConn.sent = {}; bConn.sent = {};"
            " AutoAdmin:notify(a, 'aa_notice_promoted', 'Sue'); AutoAdmin:notify(a, 'aa_notice_lockedOut')")
    check(srv.ev("#aConn.sent") == 2 and srv.ev("#bConn.sent") == 0, "NET-020 only the player it is for gets it")
    first, second = srv.ev("aConn.sent[1]"), srv.ev("aConn.sent[2]")
    check((first.key, first.arg, first.isWarning) == ("aa_notice_promoted", "Sue", False)
          and (second.arg, second.isWarning) == ("", False), "NET-020 the name is empty for none; not a warning")
    srv.run("n = User.new('NoConn', 'uid-n', nil); AutoAdmin:notify(n, 'aa_notice_promoted', 'Sue')")
    check(srv.ev("#aConn.sent") == 2, "NET-020 a player without a connection gets nothing, no error")


@test
def the_revoke_event():
    game = new_game()
    game.run("AutoAdminRevokeEvent.new(42):writeStream('s', nil)")
    check(game.ev("streamKinds('s')") == "int32" and game.ev("streamValues('s')") == "42", "NET-030 the user id (int32)")
    recorder(game, "onRevoke")
    game.run("AutoAdminRevokeEvent.emptyNew():readStream('s', SERVER_SIDE)")
    check(game.ev("#CALLS") == 1 and game.ev("CALLS[1][1]") == 42, "NET-030 a client acts on a revoke from the server")
    game.run("AutoAdminRevokeEvent.new(42):run(CLIENT_SIDE)")
    check(game.ev("#CALLS") == 1, "NET-030 a revoke that doesn't come from the server is ignored")
