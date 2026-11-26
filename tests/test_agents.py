import pytest

from simulator import HomeSimulator, ValidationError


def run(setup):
    sim = HomeSimulator()
    sim.apply_setup(setup)
    return sim, sim.run_automation()


def agent(result, key):
    return next(a for a in result["agents"] if a["agent_key"] == key)


def test_lighting_agent_turns_light_on_in_dark_occupied_room():
    sim, res = run({"rooms": {"living_room": {"brightness": 10}}})
    assert any(p["device"] == "light_living" and p["command"] == "ON"
               for p in agent(res, "lighting")["proposals"])
    assert sim.state["devices"]["light_living"]["state"] == "ON"


def test_lighting_agent_turns_light_off_in_bright_room():
    sim, _ = run({"rooms": {"living_room": {"brightness": 90}},
                  "devices": {"light_living": {"state": "ON"}}})
    assert sim.state["devices"]["light_living"]["state"] == "OFF"


def test_lighting_agent_uses_only_its_own_rules():
    _, res = run({"rooms": {"living_room": {"brightness": 10}}})
    assert all(t["rule_id"].startswith("LGT") for t in agent(res, "lighting")["trace"])


def test_climate_agent_fan_on_above_threshold():
    sim, _ = run({"rooms": {"living_room": {"temperature": 29}}})
    assert sim.state["devices"]["fan_living"]["state"] == "ON"
    assert sim.state["devices"]["ac_living"]["state"] == "OFF"


def test_climate_agent_ac_on_with_configured_target():
    sim, _ = run({"rooms": {"living_room": {"temperature": 32}}})
    assert sim.state["devices"]["ac_living"]["state"] == "ON"
    assert sim.state["devices"]["ac_living"]["target_temp"] == 24


def test_climate_thresholds_are_configurable():
    sim, _ = run({"thresholds": {"fan_on_temp": 33, "ac_on_temp": 36},
                  "rooms": {"living_room": {"temperature": 31}}})
    assert sim.state["devices"]["fan_living"]["state"] == "OFF"


def test_climate_ac_automation_can_be_disabled():
    sim, _ = run({"settings": {"ac_enabled": False}, "rooms": {"living_room": {"temperature": 32}}})
    assert sim.state["devices"]["ac_living"]["state"] == "OFF"


def test_security_agent_alert_for_motion_in_empty_home():
    _, res = run({"home_occupied": False, "rooms": {"kitchen": {"motion": True}}})
    alerts = agent(res, "security")["alerts"]
    assert alerts and alerts[0]["level"] == "HIGH"


def test_security_agent_door_warning():
    _, res = run({"home_occupied": False, "door": "open"})
    assert agent(res, "security")["alerts"][0]["level"] == "WARNING"


def test_security_agent_quiet_when_home_is_occupied():
    _, res = run({"door": "open", "rooms": {"kitchen": {"motion": True}}})
    assert agent(res, "security")["alerts"] == []


def test_energy_agent_recommendation_for_many_devices():
    _, res = run({"devices": {"light_bedroom": {"state": "ON"}, "fan_bedroom": {"state": "ON"},
                              "light_kitchen": {"state": "ON"}}})
    assert agent(res, "energy")["recommendations"]


def test_agents_report_observations():
    _, res = run({})
    assert len(agent(res, "climate")["observations"]) > 0


def test_constraint_presence_requires_occupied_home():
    sim = HomeSimulator()
    with pytest.raises(ValidationError):
        sim.update_sensors({"home_occupied": False, "rooms": {"kitchen": {"presence": True}}})


def test_invalid_sensor_values_are_rejected():
    sim = HomeSimulator()
    with pytest.raises(ValidationError):
        sim.update_sensors({"rooms": {"kitchen": {"brightness": 500}}})
    with pytest.raises(ValidationError):
        sim.update_sensors({"rooms": {"garage": {"brightness": 5}}})
    with pytest.raises(ValidationError):
        sim.update_sensors({"door": "ajar"})


def test_invalid_threshold_combination_rejected():
    sim = HomeSimulator()
    with pytest.raises(ValidationError):
        sim.update_settings({"thresholds": {"fan_off_temp": 35, "fan_on_temp": 30}})