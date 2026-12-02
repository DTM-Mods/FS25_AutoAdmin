# Network events (NET)
Four events carry everything between the server and the players: the admin screen's requests, the list, notices
for one player and the revoke of a player's admin rights. Each event is read in exactly the order it is written.

## Request (client to server)
- **NET-001** `AutoAdminRequestEvent` carries the action (uint8: 1 open, 2 close, 3 set role, 4 remove from the
  list, 5 the setting), the list id of the player it is about (int32) and a value (uint8: the new role, or the
  setting), in that order.
- **NET-002** A client sends its requests over its connection to the server, with list id and value 0 when there is
  none; without a client connection nothing is sent.
- **NET-003** Only the server runs a request (REQ-001): a request that arrives from the server's side is ignored.

## List (server to client)
- **NET-010** `AutoAdminDataEvent` carries: may change things (bool), "Remember password logins" (bool), the
  message (string), the number of players (uint16), then per player: id (int32), name (string), role (uint8), online
  (bool), admin now (bool), you (bool), first seen, last joined, role given (strings), given by (uint8), the name of
  who gave it (string), locked out (bool) and the restored count (int32).
- **NET-011** At most 1,000 players are sent; a longer list is cut after the first 1,000.
- **NET-012** A client takes the list only from the server and keeps it (CLI-020).

## Notice (server to one player)
- **NET-020** `AutoAdminNoticeEvent` carries the text key (string), the name to put in (string, empty for none) and
  whether it is a warning (bool); the server sends it only to the player it is for, when they have a connection.
  A client shows it (CLI-001) only when it comes from the server.

## Revoke (server to every client)
- **NET-030** `AutoAdminRevokeEvent` carries the user id (int32) of the player who lost their admin rights; a client
  acts on it (CLI-010) only when it comes from the server.
