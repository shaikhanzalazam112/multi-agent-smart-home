from knowledge_base import build_working_memory
from simulator import HomeSimulator


def proposal(device, command, rule_id, agent, priority):
    return {"kind": "proposal", "device": device, "command": command, "params": {},
            "rule_id": rule_id, "agent": agent, "priority": priority,
            "explanation": f"{rule_id} says {command}", "matched_facts": []}


def coordinate(sim, proposals, alerts=None):
    wm = build_working_memory(sim.state)
    fake = [{"agent": "Fake Agent", "agent_key": "fake", "proposals": proposals,
             "alerts": alerts or [], "recommendations": []}]
    return sim.coordinator.coordinate(wm, sim.rules, sim.state["thresholds"], fake, sim.state["devices"])


def test_higher_priority_wins_conflict():
    sim = HomeSimulator()
    sim.state["devices"]["light_living"]["state"] = "ON"
    out = coordinate(sim, [proposal("light_living", "OFF", "ENG-01", "energy", 30),
                           proposal("light_living", "ON", "SEC-03", "security", 100)])
    final = {f["device"]: f for f in out["final_actions"]}
    assert final["light_living"]["command"] == "ON"
    assert [s["rule_id"] for s in out["suppressed_proposals"]] == ["ENG-01"]


def test_tie_prefers_conservative_off():
    sim = HomeSimulator()
    sim.state["devices"]["light_living"]["state"] = "ON"
    out = coordinate(sim, [proposal("light_living", "ON", "X1", "lighting", 50),
                           proposal("light_living", "OFF", "X2", "energy", 50)])
    assert out["final_actions"][0]["command"] == "OFF"
    assert out["suppressed_proposals"][0]["resolved_by_rule"] == "CRD-03"


def test_only_one_final_action_per_device():
    sim = HomeSimulator()
    out = coordinate(sim, [proposal("light_living", "ON", "A", "lighting", 50),
                           proposal("light_living", "OFF", "B", "energy", 30),
                           proposal("light_living", "ON", "C", "security", 100),
                           proposal("fan_living", "ON", "D", "climate", 60)])
    devices = [f["device"] for f in out["final_actions"]]
    assert len(devices) == len(set(devices))


def test_duplicate_same_command_proposals_are_merged():
    sim = HomeSimulator()
    sim.state["devices"]["light_kitchen"]["state"] = "ON"
    out = coordinate(sim, [proposal("light_kitchen", "OFF", "LGT-03", "lighting", 55),
                           proposal("light_kitchen", "OFF", "ENG-01", "energy", 30)])
    fa = out["final_actions"][0]
    assert fa["winner_rule"] == "LGT-03" and fa["supporting_rules"] == ["ENG-01"]
    assert out["suppressed_proposals"] == []


def test_manual_mode_blocks_normal_proposals():
    sim = HomeSimulator()
    sim.state["devices"]["fan_living"]["mode"] = "MANUAL"
    out = coordinate(sim, [proposal("fan_living", "ON", "CLM-01", "climate", 60)])
    assert out["final_actions"] == []
    assert out["suppressed_proposals"][0]["resolved_by_rule"] == "CRD-01"


def test_safety_priority_overrides_manual_mode():
    sim = HomeSimulator()
    sim.state["devices"]["light_living"]["mode"] = "MANUAL"
    out = coordinate(sim, [proposal("light_living", "ON", "SEC-03", "security", 100)])
    assert out["final_actions"][0]["command"] == "ON"


def test_alerts_are_never_suppressed():
    sim = HomeSimulator()
    alert = {"kind": "alert", "level": "HIGH", "message": "Test alert", "location": "kitchen",
             "rule_id": "SEC-01", "agent": "security", "priority": 100,
             "explanation": "x", "matched_facts": []}
    out = coordinate(sim, [proposal("light_living", "OFF", "ENG-01", "energy", 30)], alerts=[alert])
    assert len(out["alerts"]) == 1
    assert any(t["rule_id"] == "CRD-04" for t in out["trace"])


def test_core_coordinator_rules_cannot_be_disabled():
    import pytest
    from simulator import ValidationError
    sim = HomeSimulator()
    with pytest.raises(ValidationError):
        sim.set_rule_enabled("CRD-02", False)


def test_manual_command_switches_device_to_manual_mode():
    sim = HomeSimulator()
    sim.manual_control("fan_living", {"state": "ON", "speed": 3})
    d = sim.state["devices"]["fan_living"]
    assert d["state"] == "ON" and d["speed"] == 3 and d["mode"] == "MANUAL"