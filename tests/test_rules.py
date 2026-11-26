from reasoning_engine import ForwardChainingEngine, Rule, WorkingMemory

engine = ForwardChainingEngine(max_cycles=20)


def rule(rid, conds, actions, priority=50, **extra):
    data = {"id": rid, "agent": "test", "priority": priority, "if": conds, "then": actions}
    data.update(extra)
    return Rule(data)


HOT = rule("T1", [{"pred": "temperature", "subject": "?r", "op": ">", "value": 28}],
           [{"type": "derive", "pred": "hot", "subject": "?r", "value": True}])


def test_simple_derivation():
    wm = WorkingMemory()
    wm.assert_fact("temperature", "room1", 31)
    res = engine.run(wm, [HOT], {})
    assert wm.get("hot", "room1") is True
    assert [t["rule_id"] for t in res["trace"]] == ["T1"]
    assert res["stopped"] == "fixpoint"


def test_rule_does_not_fire_when_condition_false():
    wm = WorkingMemory()
    wm.assert_fact("temperature", "room1", 20)
    res = engine.run(wm, [HOT], {})
    assert res["trace"] == []


def test_two_level_forward_chaining():
    wm = WorkingMemory()
    wm.assert_fact("temperature", "room1", 31)
    r2 = rule("T2", [{"pred": "hot", "subject": "?r", "op": "==", "value": True}],
              [{"type": "emit", "kind": "proposal", "device": "?r", "command": "ON"}])
    res = engine.run(wm, [r2, HOT], {})          # order of the list must not matter
    cycles = {t["rule_id"]: t["cycle"] for t in res["trace"]}
    assert cycles == {"T1": 1, "T2": 2}
    assert res["emitted"][0]["command"] == "ON"


def test_refraction_each_instance_fires_once():
    wm = WorkingMemory()
    wm.assert_fact("temperature", "room1", 31)
    res = engine.run(wm, [HOT], {})
    assert len(res["trace"]) == 1 and res["cycle_count"] == 1


def test_safety_limit_stops_long_chains():
    wm = WorkingMemory()
    wm.assert_fact("a", "x", True)
    chain = [
        rule("R1", [{"pred": "a", "subject": "?x", "op": "==", "value": True}],
             [{"type": "derive", "pred": "b", "subject": "?x", "value": True}]),
        rule("R2", [{"pred": "b", "subject": "?x", "op": "==", "value": True}],
             [{"type": "derive", "pred": "c", "subject": "?x", "value": True}]),
        rule("R3", [{"pred": "c", "subject": "?x", "op": "==", "value": True}],
             [{"type": "derive", "pred": "d", "subject": "?x", "value": True}]),
    ]
    res = ForwardChainingEngine(max_cycles=2).run(wm, chain, {})
    assert res["stopped"] == "safety_limit"
    assert not wm.has("d", "x")


def test_disabled_rule_is_skipped():
    wm = WorkingMemory()
    wm.assert_fact("temperature", "room1", 31)
    r = rule("T1", HOT.conditions, HOT.actions)
    r.enabled = False
    res = engine.run(wm, [r], {})
    assert res["trace"] == [] and res["disabled_rules"] == ["T1"]


def test_threshold_reference_is_configurable():
    r = rule("T3", [{"pred": "temperature", "subject": "?r", "op": ">", "value": "$limit"}],
             [{"type": "derive", "pred": "hot", "subject": "?r", "value": True}])
    wm1 = WorkingMemory()
    wm1.assert_fact("temperature", "room1", 29)
    assert len(engine.run(wm1, [r], {"limit": 28})["trace"]) == 1
    wm2 = WorkingMemory()
    wm2.assert_fact("temperature", "room1", 29)
    assert len(engine.run(wm2, [r], {"limit": 30})["trace"]) == 0


def test_count_condition():
    r = rule("T4", [{"count": {"pred": "waste"}, "op": ">=", "value": 3, "bind": "?n"}],
             [{"type": "emit", "kind": "recommend", "message": "{n} wasteful devices"}])
    wm = WorkingMemory()
    for d in ("a", "b"):
        wm.assert_fact("waste", d, True)
    assert engine.run(wm, [r], {})["emitted"] == []
    wm.assert_fact("waste", "c", True)
    res = engine.run(wm, [r], {})
    assert res["emitted"][0]["message"] == "3 wasteful devices"


def test_absent_condition_negation():
    r = rule("T5", [{"pred": "a", "subject": "?x", "op": "==", "value": True},
                    {"pred": "b", "subject": "?x", "absent": True}],
             [{"type": "derive", "pred": "c", "subject": "?x", "value": True}])
    wm = WorkingMemory()
    wm.assert_fact("a", "x", True)
    assert len(engine.run(wm, [r], {})["trace"]) == 1
    wm2 = WorkingMemory()
    wm2.assert_fact("a", "x", True)
    wm2.assert_fact("b", "x", True)
    assert engine.run(wm2, [r], {})["trace"] == []


def test_priority_order_inside_a_cycle():
    wm = WorkingMemory()
    wm.assert_fact("a", "x", True)
    low = rule("LOW", [{"pred": "a", "subject": "?x", "op": "==", "value": True}],
               [{"type": "derive", "pred": "l", "subject": "?x", "value": True}], priority=10)
    high = rule("HIGH", [{"pred": "a", "subject": "?x", "op": "==", "value": True}],
                [{"type": "derive", "pred": "h", "subject": "?x", "value": True}], priority=90)
    res = engine.run(wm, [low, high], {})
    assert [t["rule_id"] for t in res["trace"]] == ["HIGH", "LOW"]


def test_explanation_uses_bound_values():
    wm = WorkingMemory()
    wm.assert_fact("temperature", "room1", 31)
    r = rule("T6", [{"pred": "temperature", "subject": "?r", "op": ">", "value": 28, "bind": "?t"}],
             [{"type": "derive", "pred": "hot", "subject": "?r", "value": True}],
             explanation="{r} is {t} degrees")
    assert engine.run(wm, [r], {})["trace"][0]["explanation"] == "room1 is 31 degrees"