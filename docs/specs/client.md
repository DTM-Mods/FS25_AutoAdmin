# A player's game (CLI)
What a player's own game does with what the server sends, and the key that opens the admin screen.

## Notices and messages
- **CLI-001** A notice shows the text of its key in the player's language, with the name put in when there is one,
  as an in-game notification: a warning as the game's critical notification, anything else as its OK notification.
  Without the game's in-game notifications nothing is shown and there is no error.
- **CLI-002** A message in a list from the server is turned into text: an empty message gives no text, `<key>` the
  text of that key, and `<key>|<name>` the text of that key with the name put in (everything after the first `|`).

## Losing admin rights
- **CLI-010** When the server revokes a player's admin rights (NET-030), every client takes that player's admin
  rights away too, if the player is known and has them (with the game's `removeMasterUser`, or by switching the
  admin flag off without it).
- **CLI-011** When it is this player's own rights: the game is told they are no longer admin, the ESC menu
  (`g_inGameMenu`, else the mission's `inGameMenu`) is told with its `onMasterUserRemoved`; when the menu has no such
  function, or this player is unknown to the user manager, the menu's admin flag goes off and its
  `updateHasMasterRights` runs when it has one. An open admin screen closes. Without a menu only the game's flag
  changes, without an error.
- **CLI-012** A revoke that arrives without a mission or user manager does nothing and gives no error.

## The list
- **CLI-020** A client keeps the last list the server sent and hands it to the admin screen (SCR-003).

## The key
- **CLI-030** The action `AUTOADMIN_OPEN` (Left Alt + A by default, PKG-002) is registered with the player's global
  action events, fires once when the key is pressed (not on release, not while held), and shows no help text.
- **CLI-031** The key does nothing while a menu or dialog is open or without a mission. In single player it shows
  the warning "Auto Admin only works on a multiplayer server."; for a player who is not admin, on a client, it
  shows the warning "Only admins can open the admin screen.". Otherwise (an admin, or the server's own player) it
  opens the admin screen.
