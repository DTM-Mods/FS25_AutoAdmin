# The admin screen (SCR)
The screen Left Alt + A opens: a header with the role counts, the player list on the left, the selected player
and the server setting on the right, the actions in the button bar. It shows what the server sends (REQ-030) and
sends every change to the server, which checks the rights again (REQ-001).

## Opening and closing
- **SCR-001** At the end of mission loading, on every machine except a dedicated server, the screen is loaded from
  `gui/AutoAdminDialog.xml` as the dialog `AutoAdminDialog`. Without it loaded the key opens nothing.
- **SCR-002** Opening the screen clears the list and the status line, shows `-` for every count, "Loading from the
  server..." as subtitle and in the list, no details, puts the focus on the player list and asks the server for the
  list (NET-001, open). Closing it tells the server (close).
- **SCR-003** A list that arrives while the screen is closed is kept by the client (CLI-020) but not shown.

## Header
- **SCR-010** With the list loaded the header shows how many super admins, admins and members are on it, and the
  subtitle "<online> online now  ·  <count> players on the list".
- **SCR-011** An empty list shows "Nobody on the list yet. Every player who joins the server shows up here."; the
  loading note is hidden once a list arrived.

## Player list
- **SCR-020** A row shows the role's icon (member: a person, admin: a shield, super admin: a crown) in the role's
  color (member gray, admin green, super admin gold) on a tile, a dot in the online or the offline color, the name,
  a status line, a badge with the role's name in the role's color on the role's color at 16 % opacity, and the date
  and time of "last joined" on two lines (`-` and nothing for a player who never joined; a value without a space
  stays whole on the first line).
- **SCR-021** The status line is "You" for the player's own entry, then "Online", "Online, admin now" or "Offline",
  then "Locked out" for a locked-out player, joined by "  ·  ".
- **SCR-022** Selecting a row shows that player's details. When a new list arrives the same player stays selected
  (by their id); when they are gone, the first row is selected.

## Details
- **SCR-030** The details show the role's icon and color, the name, the role's name in the role's color, and:
  Status (as SCR-021), First seen, Last joined, Role given (each `-` when empty), Given by and Admin restored (the
  restored count).
- **SCR-031** "Given by" reads "Admin password", "First admin login", the name of the super admin who changed it
  (`-` without one), "Server file", or `-` for anything else.
- **SCR-032** Under the details, a super admin gets "Super admins can't be demoted in the game. To remove one, stop
  the server and edit modSettings/FS25_AutoAdmin/admins.xml." and a locked-out player "Locked out: a super admin
  demoted this player, so the admin password won't make them admin."; anybody else no note.
- **SCR-033** Without a selected player the details are hidden; "Select a player in the list." shows instead when
  the list is loaded and not empty.

## The setting
- **SCR-040** "Remember password logins" shows a pill: "On" in green with dark text, or "Off" in dark gray with
  white text (also before the list arrives).
- **SCR-041** Only a player who may change things can click the setting; a click sends the opposite value right
  away, without a question, and the status line says "Sending to the server...".
- **SCR-042** The note under the setting reads "You are a super admin: you can change every role except other super
  admins'. Super admins can only be removed in admins.xml on the server." for a player who may change things and
  "Only super admins can change roles." for one who may only look; it is empty before the list arrives.

## Buttons
- **SCR-050** For a player who may change things, with a selected player who isn't a super admin, the button bar
  shows "Make member" (for an admin) or "Make admin" (for a member), "Make super admin", and "Remove from list" only
  for a member who is offline. Every other button is hidden and disabled, with its separator, and the bar is laid
  out again.
- **SCR-051** Each of these buttons asks first, in a yes / no dialog titled "Server roles": "Make <name> an admin?
  They get admin rights now and every time they join.", "Make <name> a member? They lose their admin rights right
  away, and the admin password won't make them admin again.", "Make <name> a super admin? This can't be undone in
  the game: super admins can only be removed in the server's file." and "Remove <name> from the list? They show up
  again as a member the next time they join.".
- **SCR-052** Yes sends the request (set role to admin, member or super admin, or remove) and the status line says
  "Sending to the server..."; No sends nothing.
- **SCR-053** The buttons do nothing (no question, no request) without a selected player, before the list arrives,
  for a player who may only look, for a super admin, and "Remove from list" for an admin or an online member.
- **SCR-054** A message in an answer (CLI-002) shows in the status line; a list without a message leaves the status
  line as it is.
- **SCR-055** "Back" closes the screen.

## Image sheet and colors
- **SCR-060** Every image on the screen is a cell of `gui/autoAdmin_ui.dds` (512 x 512 px, cells of 64 px, 8 per
  row, 2 px inset on every side), in the cell order of `AutoAdminGui.CELLS`, which is the order
  `tools/make_textures.py` draws them in. An unknown cell name leaves the element as it is; setting the cell it
  already shows doesn't load the image again.
- **SCR-061** Every `Bitmap` the screen's XML gives one of the mod's own profiles (`aa...`) shows a cell of the
  sheet: the ones named `aaImg_<cell>` get that cell when the screen is set up and in every row, the others get
  theirs from the script (the row's tile, icon, dot and badge, the details' icon, the setting's pill). The game's
  own backgrounds, the scrollbar, the buttons and the separators keep the game's look.
- **SCR-062** The screen's colors are: gold 0.851 0.643 0.255, straw 0.914 0.780 0.478, night 0.078 0.200 0.149,
  green 0.435 0.749 0.541, online 0.373 0.816 0.478, offline 0.345 0.357 0.337, member 0.659 0.671 0.639, tile
  0.157 0.169 0.149, white 0.957 0.945 0.910, dim 0.600 0.612 0.588, red 0.902 0.412 0.333, off 0.290 0.298 0.282,
  all opaque; an unknown color name gives white.
- **SCR-063** The player list's scrollbar lines up with the list: it starts at the list's top (84 px below the
  card's top) and is as high as the list (506 px), 8 px in from the card's right edge (fixed in 1.0.0.1).
- **SCR-064** Every element the script uses (by id) is in the XML, every button calls a function the screen has, and
  every text the XML names is in modDesc.xml.
- **SCR-065** The screen's layout and look: card sizes, fonts, the selected row's gold outline, nothing overlapping
  at 1920 x 1080. [manual]
