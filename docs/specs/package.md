# Mod package (PKG)
What modDesc.xml declares and the mod ships, the texts, and the hooks the scripts put on the game's functions when
they load.

## modDesc
- **PKG-001** modDesc.xml (descVersion 116) has the English title "Auto Admin", the icon `icon_autoAdmin.dds`,
  supports multiplayer and loads `scripts/AutoAdmin.lua`, `scripts/AutoAdminEvents.lua`,
  `scripts/gui/AutoAdminGui.lua` and `scripts/gui/AutoAdminDialog.lua`, in that order.
- **PKG-002** There is one action, `AUTOADMIN_OPEN`, named "Open the admin screen (Auto Admin)" in the controls,
  with the default Left Alt + A on the keyboard and no default on a controller.
- **PKG-003** Every text key the scripts and the screen's XML use is in modDesc.xml's l10n, with an English and a
  German text. The texts that get a name have exactly one `%s`, the subtitle has two `%d` (online, on the list),
  the German text has the same placeholders as the English one, and every other text has none.
- **PKG-004** The English and German descriptions and the README name the key (Left Alt + A), the file
  (`modSettings/FS25_AutoAdmin/admins.xml`) and the three roles the scripts use, and say no password is saved.
- **PKG-005** Every file the mod loads ships with it: the four scripts, `gui/AutoAdminDialog.xml`,
  `gui/autoAdmin_ui.dds` (512 x 512) and the icon.

## Hooks
- **PKG-010** Loading the scripts appends the mod to the game's `FSBaseMission.onConnectionFinishedLoading`,
  `UserManager.addMasterUser`, `Mission00.loadMission00Finished` and
  `PlayerInputComponent.registerGlobalPlayerActionEvents`, and registers the mod's event listener; the game's own
  functions still run first.
- **PKG-011** Loading the scripts again (the next savegame in the same game session) doesn't hook a second time, and
  the hooks call the newly loaded code.
- **PKG-012** Without the game's `UserManager.addMasterUser` the log says `[AutoAdmin] UserManager.addMasterUser not
  found: admin password logins are not remembered`; the rest of the mod still loads without a script error.
- **PKG-013** The game functions the mod relies on (`addMasterUserByConnection`, `addMasterUser`,
  `removeMasterUser`, `getIsMasterUser`, `onConnectionFinishedLoading`) exist in FS25 and behave as the mod expects
  on a dedicated server. [manual]
