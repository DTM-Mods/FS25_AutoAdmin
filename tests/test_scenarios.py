"""The older server scenarios (tests/scenarios.lua, also run by tests/run.py): a whole server session from the first
join to a restart. Their check messages start with the IDs they check."""
from harness import TESTS_DIR, check, load_script_path, new_game, test


@test
def server_scenarios():
    game = new_game(typed_streams=False)  # the scenarios use the plain streams of tests/stubs.lua
    failed = load_script_path(game.lua, TESTS_DIR / "scenarios.lua")
    log = game.g.LOG
    lines = [log[i] for i in range(1, len(log) + 1)]
    fails = [line for line in lines if line.startswith("FAIL")]
    summary = [line for line in lines if "checks passed" in line]
    check(failed == 0 and not fails, f"scenarios: {fails}")
    check(summary and summary[-1].startswith("55 checks passed"), f"scenarios: all 55 checks ran: {summary}")
