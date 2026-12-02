# The list file (FILE)
The server keeps its list in `admins.xml` in the mod's settings folder: names, unique user ids, roles, dates and
the "Remember password logins" setting, never a password. It is read when a multiplayer savegame loads on the
server and written whole after every change.

## Where
- **FILE-001** The file is `admins.xml` in the settings folder the game gives the mod (`<profile>/modSettings/
  FS25_AutoAdmin/`); when the game gives none, in `<user profile>modSettings/<mod name>/`. The folder is created
  before the file is written.

## Reading
- **FILE-010** The server of a multiplayer game reads the file when the savegame loads. Without a file the list is
  empty and "Remember password logins" is on.
- **FILE-011** The setting is `autoAdmin.settings#rememberPasswordLogins` (on when missing); the players are
  `autoAdmin.players.player(0)`, `player(1)`, ... in that order, up to the first index that is missing.
- **FILE-012** Each player has the attributes `uniqueUserId`, `name` (`?` when missing), `role` (`member`, `admin`
  or `superAdmin`; anything else or nothing reads as member), `firstSeen`, `lastSeen` and `changed` (empty when
  missing), `changedBy` (a number: 1 admin password, 2 first admin login, 3 a player, 4 the server file; 4 when
  missing), `changedByName` (empty when missing), `locked` (false when missing) and `restored` (0 when missing).
- **FILE-013** A player without a unique user id, or with one that was already read, is skipped; the players after
  them are still read.
- **FILE-014** A file that can't be opened leaves the list empty, keeps the setting on and logs `could not read
  <file>`.
- **FILE-015** Every player on the list gets an id for the admin screen: 1, 2, 3, ... in the file's order, then on
  for players added later. The id is not saved and is never reused while the savegame runs.

## Writing
- **FILE-020** After every change the whole file is written: `autoAdmin#version` 1, the setting, and every player on
  the list in list order with the ten attributes of FILE-012. No other attribute is written, so no password.
- **FILE-021** What was written reads back the same after a restart: every player with their role, dates, "given
  by", lock and restored count, and the setting.
- **FILE-022** A file that can't be created logs `could not write <file>`; nothing is written and the server goes on.
