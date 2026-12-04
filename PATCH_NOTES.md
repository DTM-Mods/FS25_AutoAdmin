# Patch notes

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
