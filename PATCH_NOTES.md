# Patch notes

## 1.0.0.4

- Fixed: when the game can't give admin rights, a player a super admin promotes is no longer told "<name> made you an admin." (they get the role, but no rights); the server log says the rights could not be given.
- Fixed: a player who joins with an empty name is listed as "?" instead of with no name.
- Fixed: with "Remember password logins" off, a player whom the admin password put on the list (before their join check) is saved and sent to open admin screens right away, instead of only with the next change.
- The server no longer saves the list or sends it to every open admin screen for a request it doesn't know.
- Code: removed an unused constant.

## 1.0.0.3

- Fixed: when the game can't give admin rights, an admin who joins is no longer told that their admin rights are restored, and the server log says the rights could not be given (before, it said they were given and counted the restore).

## 1.0.0.2

- The changelog is in the mod description now (ModHub's TestRunner asks for one in every update). No change in the game.

## 1.0.0.1

- Admin screen: the player list's scrollbar sat too low and hung out below the card; it now lines up with the list.

## 1.0.0.0

- First version: the server keeps every player's role (super admin, admin, member) and makes admins admin again when
  they join. No password is stored.
- The first admin password login makes the super admin; later password logins make admins (can be turned off).
- Admin screen (Left Alt + A): player list with roles, details, promote / demote / make super admin, remove offline
  members, the "Remember password logins" setting.
- A demoted admin loses their rights right away and is locked out of the admin password.
