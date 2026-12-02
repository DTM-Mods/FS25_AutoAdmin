# Specs

What Auto Admin must do, as numbered requirements. The offline tests in `tests/` name the IDs they check
(`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**ROLE-012**~~ Retired in 1.1.0.0, replaced by ROLE-031.`); its number is never used
again.

| File | Area | IDs |
|------|------|-----|
| [roles.md](roles.md) | Roles and admin rights on the server: joining, password logins, the lockout, delayed jobs | `ROLE-` |
| [file.md](file.md) | The list in `modSettings/FS25_AutoAdmin/admins.xml`: where it is, what is read and written | `FILE-` |
| [requests.md](requests.md) | The server's answers to the admin screen: who may do what, role changes, the list it sends | `REQ-` |
| [network.md](network.md) | The four network events and what they carry | `NET-` |
| [client.md](client.md) | A player's game: notices, losing admin rights, the key that opens the screen | `CLI-` |
| [screen.md](screen.md) | The admin screen: header, player list, details, the setting, the buttons, the image sheet | `SCR-` |
| [package.md](package.md) | modDesc, texts, shipped files, the hooks the scripts set when they load | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, plow; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
