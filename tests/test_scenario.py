import pytest

from simulator import load_scenarios, run_scenario

SCENARIOS = load_scenarios()


def test_at_least_ten_scenarios_exist():
    assert len(SCENARIOS) >= 10


@pytest.mark.parametrize("scn", SCENARIOS, ids=[s["id"] for s in SCENARIOS])
def test_scenario(scn):
    out = run_scenario(scn)
    failed = [c for c in out["checks"] if not c["ok"]]
    assert out["passed"], f"{scn['name']} failed: {failed}"