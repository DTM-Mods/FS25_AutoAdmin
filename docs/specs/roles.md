# Roles and admin rights (ROLE)
The server keeps a list of every player who joined, each with a role: member, admin or super admin. Admins and
super admins get their admin rights back every time they join; the admin password still works and feeds the list.
All of this runs on the server of a multiplayer game only.

## Roles
- **ROLE-001** There are three roles, member, admin and super admin (0, 1 and 2 in the scripts; `member`, `admin`
  and `superAdmin` in admins.xml). A player who is new to the list is a member, not locked out, with a restored
  count of 0.
- **ROLE-002** Only the server of a multiplayer game keeps the list: in single player and on a client the mod reads
  no file, puts nobody on the list, and ignores joins and password logins.
- **ROLE-003** The game's own host (a player whose connection is local, or who has no connection) is never put on
  the list: not when joining, not when logging in with the password (see REQ-001 for what the host may do).
- **ROLE-004** When a multiplayer savegame loads on the server, the log says `server ready, <n> players on the list
  (<file>). Game functions: addMasterUserByConnection=<true|false> addMasterUser=<true|false>
  removeMasterUser=<true|false>`, saying which of the game's functions it found.

## Joining
- **ROLE-010** When a player has finished joining (the game's `FSBaseMission.onConnectionFinishedLoading`), the
  server checks them 3,000 ms of update time later, not earlier, so their game is ready by then.
- ~~**ROLE-011**~~ Retired in 1.0.0.4, replaced by ROLE-019 (an empty nickname put a player on the list with an
  empty name).
- **ROLE-012** Every check sets "last joined" to now, saves the list (FILE-020) and sends the new list to every
  open admin screen (REQ-040).
- **ROLE-013** An admin or super admin who has no admin rights at the check gets them (ROLE-020), their restored
  count goes up by 1, the log says `<name> joined: <role>, admin rights given`, and they get the notice
  "Welcome back, <name>: your admin rights are restored." (a super admin: "Welcome back, <name>: your super admin
  rights are restored.").
- **ROLE-014** A player who already has admin rights at the check (for example from the admin password) gets no
  grant and no notice, and their restored count stays.
- **ROLE-015** A member gets no admin rights when joining.
- **ROLE-016** A player who left before the check, the host and a player without a unique user id are skipped:
  the list doesn't change and nothing is saved.
- ~~**ROLE-017**~~ Retired in 1.0.0.3, replaced by ROLE-018 (the check counted and announced rights the game
  couldn't give).
- **ROLE-018** When the game has neither of the functions that give admin rights (ROLE-020), the check of an admin
  or super admin gives no admin rights, leaves their restored count as it is, logs `<name> joined: <role>, but the
  game could not give admin rights` and sends no welcome back notice; the rest of the check (ROLE-012) still
  happens.
- **ROLE-019** The check puts a player who isn't on the list yet on it as a member, by their unique user id, with
  their nickname (`?` when the game gives none or an empty one) and "first seen" set to now (the game's date as
  `YYYY-MM-DD HH:MM`). A player who is on the list already keeps their entry; it takes their current nickname, when
  they have one that isn't empty.

## Giving and taking admin rights
- **ROLE-020** The mod gives admin rights with the game's `UserManager:addMasterUserByConnection` when the game has
  it and the player has a connection, otherwise with `addMasterUser`; without either the log says
  `can't make <name> admin: the game has no addMasterUser` and the player gets no rights. The grant reports whether
  it called one of the two functions; only then do the join check's count, log line and notice follow (ROLE-013,
  ROLE-018).
- **ROLE-021** The mod's own grants are not password logins: they never change a role (ROLE-030 to ROLE-034 don't
  apply to them).
- **ROLE-022** The mod takes admin rights away with the game's `UserManager:removeMasterUser` (without it, by
  switching the player's admin flag off) and sends the revoke event with the player's user id to every client
  (NET-030), because the game has no message of its own for it.

## Password logins
- **ROLE-030** A player who becomes admin with the admin password (the game's `UserManager.addMasterUser`) and isn't
  on the list yet is put on it as a member first (ROLE-019).
- **ROLE-031** The first password login on a server whose list has no super admin makes that player super admin
  ("given by": first admin login), even with "Remember password logins" off. The log says `<name> is the first super
  admin (first admin password login)`, the player gets "<name>, you are this server's first super admin. Left Alt+A
  opens the admin screen.", the list is saved and open admin screens get it.
- **ROLE-032** Once there is a super admin, a member's password login makes them admin ("given by": admin password).
  The log says `<name> logged in with the admin password: now an admin`, the player gets "<name>, the server
  remembers you as an admin from now on.", the list is saved and open admin screens get it.
- ~~**ROLE-033**~~ Retired in 1.0.0.4, replaced by ROLE-036 (a player the login put on the list was not saved).
- **ROLE-034** The password login of an admin or super admin changes nothing on the list.
- **ROLE-035** Password logins are ignored on a client, in single player, for the host, for a player without a
  unique user id and while the mod is granting admin rights itself: the list doesn't change and nothing is saved.
- **ROLE-036** With "Remember password logins" off (and a super admin on the list), a member's password login gives
  admin rights for this session only: the role stays member and there is no notice. Nothing is saved, unless the
  login put the player on the list (ROLE-030): then the list is saved and open admin screens get it.

## Locked out
- **ROLE-040** A member whom a super admin demoted in the admin screen is locked out. Promoting them again in the
  admin screen lifts the lock, so the admin password works for them again.
- **ROLE-041** A locked-out member's password login is undone 1,500 ms of update time later, even on a list without
  a super admin: the server takes the admin rights away (ROLE-022) and the player gets the warning "A super admin
  removed your admin rights: the admin password doesn't make you admin on this server.". The log says `<name> logged
  in with the admin password but was demoted by a super admin: undone`. The role stays member and the lock stays.
- **ROLE-042** The undo does nothing when, by then, the player has left, no longer has admin rights, or is no longer
  a locked-out member (a super admin promoted them in the meantime).

## Delayed jobs
- **ROLE-050** The join checks and the undos wait on the mod's own clock, which only runs on the server and only
  while a job is waiting; due jobs run in the order they were scheduled.
- **ROLE-051** Leaving the savegame (the mod's `deleteMap`) drops waiting jobs, the open admin screens'
  subscriptions and the client's copy of the list.
