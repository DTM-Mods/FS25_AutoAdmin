# Requests from the admin screen (REQ)
The admin screen asks the server for everything: the list, role changes, removing a player, the setting. The
server checks the rights of the player behind every request again and answers with the new list and a message.

## Who may do what
- **REQ-001** The server decides per request from the player behind the connection: the host and super admins may
  change things; other players who have admin rights right now may only look; everybody else, and a connection
  without a player, may do nothing.
- **REQ-002** A player who may do nothing gets only the warning "Only admins can open the admin screen." for any
  request except closing; nothing changes and they get no list.
- **REQ-003** A player who may only look gets the list with the message "Only super admins can change roles." for
  any change they ask for; nothing changes.

## Opening and closing
- **REQ-010** Opening subscribes the player to updates (REQ-040) and sends them the list without a message, saying
  whether they may change things and whether "Remember password logins" is on.
- **REQ-011** Closing ends the subscription, whoever asks.

## Changes
- **REQ-020** The setting: the value 1 turns "Remember password logins" on, any other value off. The answer is
  "Password logins are remembered again." or "Password logins are no longer remembered.", and the log says
  `<name> turned remember password logins on` (or `off`).
- **REQ-021** A change to a player who is no longer on the list gets "That player is no longer on the list."; any
  change to a super admin (a role or removing them) gets "Super admins can't be changed in the game.". Nothing
  changes and nothing is saved.
- **REQ-022** A new role is held to member ... super admin (0 to 2). Asking for the role the player has already
  gets the list without a message; nothing changes and nothing is saved.
- **REQ-023** A promotion to admin or super admin sets the role, "role given" to now, "given by" to the nickname of
  the player who asked (`?` without one) and lifts a lock (ROLE-040). A target who is online and has no admin rights
  gets them right away (ROLE-020); a target who is online gets "<by> made you an admin." (or "<by> made you a super
  admin."), except when the game can't give the rights (REQ-029). The answer is "<name> is now an admin." (or
  "<name> is now a super admin."), and the log says `<by> made <name> admin` (or `superAdmin`).
- **REQ-024** A demotion to member sets the role, "role given" and "given by" the same way and locks the player out
  (ROLE-040). A target who is online and has admin rights loses them right away (ROLE-022) and gets the warning
  "<by> made you a member: your admin rights were removed.". The answer is "<name> is now a member.", and the log
  says `<by> made <name> member`.
- **REQ-025** Removing a player from the list works only for a member who is offline; an admin, or a member who
  is online, gets "Only members who are offline can be removed from the list." and stays. A removed player is gone
  from the list and the file; the answer is "<name> was removed from the list.", and the log says `<by> removed
  <name> from the list`. When they join again they come back as a new member (ROLE-019).
- **REQ-026** After every change the list is saved (FILE-020), the player who asked gets the new list with the
  message, and every other open admin screen gets it without a message (REQ-040).
- ~~**REQ-027**~~ Retired in 1.0.0.4, replaced by REQ-028 (an unknown action still saved the list).
- **REQ-028** A request from a player who may change things with an action number the server doesn't know changes
  nothing and saves nothing; the player who asked gets the list without a message, and no other admin screen gets
  it.
- **REQ-029** When the game has neither of the functions that give admin rights (ROLE-020), a promotion of a target
  who is online and has no admin rights still sets the role and answers as in REQ-023, but the target gets no
  rights and no "made you an admin" notice; the log also says `can't make <name> admin: the game has no
  addMasterUser`.

## The list it sends
- **REQ-030** The list has every player on the server's list with: their id (FILE-015), name, role, whether they
  are online, whether they have admin rights right now, whether it is the player who asked ("you"), first seen,
  last joined, role given, given by (the kind and the name), locked out, and the restored count.
- **REQ-031** The list is sorted: super admins, then admins, then members; within a role the players who are
  online first; then by name, ignoring upper and lower case.

## Open screens
- **REQ-040** After a change, a join or a remembered password login, every subscribed player who is still on the
  server gets the new list; the subscriptions of players who left are dropped.
- **REQ-041** A subscribed player who no longer may look (for example, demoted to member) gets no list anymore and
  their subscription ends.
