"""
simulator.py
Shared simulated home state + orchestration of the whole pipeline:
REPRESENT (facts) -> REASON (agents + engine) -> DECIDE (coordinator) -> EXPLAIN (trace)
"""
import copy
import datetime
from statistics import mean

from knowledge_base import (
    HOME, THRESHOLDS, DEFAULT_SETTINGS, default_state, build_working_memory,
    build_relations, device_name, device_power, load_rules, load_scenarios,
)
from reasoning_engine import ForwardChainingEngine
from agents import (LightingAgent, ClimateAgent, SecurityAgent, EnergyAgent, CoordinatorAgent)


class ValidationError(ValueError):
    pass


def _num(v, name, lo, hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValidationError(f"{name} must be a number.")
    if not lo <= v <= hi:
        raise ValidationError(f"{name} must be between {lo} and {hi}.")
    return v


def _bool(v, name):
    if not isinstance(v, bool):
        raise ValidationError(f"{name} must be true or false.")
    return v


class HomeSimulator:
    def __init__(self):
        self.engine = ForwardChainingEngine(max_cycles=20)
        self.agents = [LightingAgent(self.engine), ClimateAgent(self.engine),
                       SecurityAgent(self.engine), EnergyAgent(self.engine)]
        self.coordinator = CoordinatorAgent(self.engine)
        self.reset()

    # ------------------------------------------------------------------ basics
    def reset(self):
        self.state = default_state()
        self.rules = load_rules()
        self.log = []
        self.alert_history = []
        self.energy_history = []
        self.last_run = None
        self.run_counter = 0
        self._log_id = 0
        self._prev_alert_keys = set()
        self._log("system", "System", "Simulation reset to the default state.")

    def _log(self, kind, source, message, agent_key=None, device=None, rule_id=None):
        self._log_id += 1
        self.log.append({
            "id": self._log_id, "time": datetime.datetime.now().strftime("%H:%M:%S"),
            "run": self.run_counter, "kind": kind, "source": source, "agent_key": agent_key,
            "device": device, "rule_id": rule_id, "message": message,
        })
        if len(self.log) > 500:
            self.log = self.log[-500:]

    def total_power(self):
        return round(sum(device_power(d) for d in self.state["devices"].values()), 1)

    def device_view(self, dev_id):
        d = self.state["devices"][dev_id]
        return {"id": dev_id, "name": device_name(dev_id, d), "room_name": HOME[d["room"]]["name"],
                **d, "power_w": device_power(d)}

    def security_status(self):
        if not self.last_run:
            return "NOT EVALUATED"
        levels = {a["level"] for a in self.last_run["coordinator"]["alerts"]}
        if "HIGH" in levels:
            return "ALERT"
        if "WARNING" in levels:
            return "WARNING"
        return "SECURE"

    # ------------------------------------------------------------------ validation helpers
    @staticmethod
    def _set_device_values(label, dev, vals):
        if not isinstance(vals, dict) or not vals:
            raise ValidationError(f"No valid values supplied for {label}.")
        for key, v in vals.items():
            if key == "state":
                if v not in ("ON", "OFF"):
                    raise ValidationError(f"{label} state must be 'ON' or 'OFF'.")
                dev["state"] = v
            elif key == "level":
                if dev["type"] != "light":
                    raise ValidationError(f"{label} has no brightness level.")
                dev["level"] = int(_num(v, f"{label} brightness level", 0, 100))
            elif key == "speed":
                if dev["type"] != "fan":
                    raise ValidationError(f"{label} has no fan speed.")
                dev["speed"] = int(_num(v, f"{label} fan speed", 1, 3))
            elif key == "target_temp":
                if dev["type"] != "ac":
                    raise ValidationError(f"{label} has no target temperature.")
                dev["target_temp"] = int(_num(v, f"{label} target temperature", 16, 30))
            else:
                raise ValidationError(f"Unknown device setting '{key}'.")

    # ------------------------------------------------------------------ sensor simulator
    def update_sensors(self, payload):
        if not isinstance(payload, dict):
            raise ValidationError("Request body must be a JSON object.")
        st = copy.deepcopy(self.state)
        explicit_present = False

        rooms_payload = payload.get("rooms") or {}
        if not isinstance(rooms_payload, dict):
            raise ValidationError("'rooms' must be an object.")
        for rid, vals in rooms_payload.items():
            if rid not in st["rooms"]:
                raise ValidationError(f"Unknown room '{rid}'.")
            if not isinstance(vals, dict):
                raise ValidationError(f"Values for room '{rid}' must be an object.")
            room, label = st["rooms"][rid], HOME[rid]["name"]
            for key, v in vals.items():
                if key == "temperature":
                    room[key] = _num(v, f"{label} temperature", -10, 55)
                elif key == "brightness":
                    room[key] = _num(v, f"{label} brightness", 0, 100)
                elif key in ("presence", "motion"):
                    room[key] = _bool(v, f"{label} {key}")
                    if key == "presence" and v:
                        explicit_present = True
                elif key == "window":
                    if v not in ("open", "closed"):
                        raise ValidationError(f"{label} window must be 'open' or 'closed'.")
                    room[key] = v
                else:
                    raise ValidationError(f"Unknown sensor '{key}' for {label}.")

        if "door" in payload:
            if payload["door"] not in ("open", "closed"):
                raise ValidationError("Main door must be 'open' or 'closed'.")
            st["door"] = payload["door"]

        devices_payload = payload.get("devices") or {}
        if not isinstance(devices_payload, dict):
            raise ValidationError("'devices' must be an object.")
        for dev_id, vals in devices_payload.items():
            if dev_id not in st["devices"]:
                raise ValidationError(f"Unknown device '{dev_id}'.")
            self._set_device_values(device_name(dev_id, st["devices"][dev_id]),
                                    st["devices"][dev_id], vals)

        # Constraint: a person cannot be present in a room while the home is unoccupied
        if "home_occupied" in payload:
            occupied = _bool(payload["home_occupied"], "Home occupancy")
            if not occupied:
                if explicit_present:
                    raise ValidationError("Constraint violated: a room cannot have a person present "
                                          "while the home is marked as unoccupied.")
                for room in st["rooms"].values():
                    room["presence"] = False
            st["home_occupied"] = occupied
        elif any(r["presence"] for r in st["rooms"].values()):
            st["home_occupied"] = True

        self.state = st
        self._log("sensor", "Sensor Simulator", "Sensor facts were updated.")
        return self.get_state()

    # ------------------------------------------------------------------ manual / auto control
    def manual_control(self, dev_id, payload):
        st = copy.deepcopy(self.state)
        if dev_id not in st["devices"]:
            raise ValidationError(f"Unknown device '{dev_id}'.")
        dev = st["devices"][dev_id]
        label = device_name(dev_id, dev)
        self._set_device_values(label, dev, payload)
        dev["mode"] = "MANUAL"          # POLICY: any manual command switches the device to MANUAL
        self.state = st
        changes = ", ".join(f"{k}={v}" for k, v in payload.items())
        self._log("user", "User", f"{label}: {changes}. Device is now in MANUAL mode "
                                  f"(agents cannot override it, except safety-priority security actions).",
                  device=dev_id)
        return self.device_view(dev_id)

    def set_mode(self, dev_id, mode):
        if mode not in ("AUTO", "MANUAL"):
            raise ValidationError("Mode must be 'AUTO' or 'MANUAL'.")
        if dev_id == "all":
            for d in self.state["devices"].values():
                d["mode"] = mode
            self._log("user", "User", f"All devices set to {mode} mode.")
            return self.get_state()
        if dev_id not in self.state["devices"]:
            raise ValidationError(f"Unknown device '{dev_id}'.")
        self.state["devices"][dev_id]["mode"] = mode
        self._log("user", "User", f"{device_name(dev_id, self.state['devices'][dev_id])} set to {mode} mode.",
                  device=dev_id)
        return self.device_view(dev_id)

    # ------------------------------------------------------------------ settings and rules
    def update_settings(self, payload):
        if not isinstance(payload, dict):
            raise ValidationError("Request body must be a JSON object.")
        st = copy.deepcopy(self.state)
        for k, v in (payload.get("thresholds") or {}).items():
            meta = THRESHOLDS.get(k)
            if not meta or not meta["editable"]:
                raise ValidationError(f"'{k}' is not an editable threshold.")
            st["thresholds"][k] = _num(v, meta["label"], meta["min"], meta["max"])
        for k, v in (payload.get("settings") or {}).items():
            if k not in DEFAULT_SETTINGS:
                raise ValidationError(f"Unknown setting '{k}'.")
            st["settings"][k] = _bool(v, k)
        t = st["thresholds"]
        if t["fan_off_temp"] >= t["fan_on_temp"]:
            raise ValidationError("Fan OFF temperature must be lower than Fan ON temperature.")
        if t["ac_on_temp"] <= t["fan_on_temp"]:
            raise ValidationError("AC ON temperature must be higher than Fan ON temperature.")
        if t["ac_off_temp"] >= t["ac_on_temp"]:
            raise ValidationError("AC OFF temperature must be lower than AC ON temperature.")
        if t["dark_below"] >= t["bright_above"]:
            raise ValidationError("'Dark below' must be lower than 'Bright above'.")
        self.state = st
        self._log("system", "Settings", "Settings or thresholds were updated.")
        return {"thresholds": st["thresholds"], "settings": st["settings"]}

    def set_rule_enabled(self, rule_id, enabled):
        rule = next((r for r in self.rules if r.id == rule_id), None)
        if rule is None:
            raise ValidationError(f"Unknown rule '{rule_id}'.")
        if not isinstance(enabled, bool):
            raise ValidationError("'enabled' must be true or false.")
        if rule.locked:
            raise ValidationError(f"{rule_id} is a core coordination rule and cannot be disabled "
                                  f"(it guarantees consistent device states).")
        rule.enabled = enabled
        self._log("system", "Rule Base", f"Rule {rule_id} was {'ENABLED' if enabled else 'DISABLED'}.",
                  rule_id=rule_id)
        return rule.to_dict()

    # ------------------------------------------------------------------ THE PIPELINE
    def run_automation(self, facts=None):
        if facts:
            self.update_sensors(facts)
        self.run_counter += 1
        run_id = self.run_counter
        now = datetime.datetime.now().strftime("%H:%M:%S")
        thresholds = self.state["thresholds"]
        power_before = self.total_power()

        # REPRESENT
        wm = build_working_memory(self.state)
        facts_before = wm.to_list()

        # REASON: every agent runs forward chaining on its own rules (shared working memory)
        agent_results = [a.decide(wm, self.rules, thresholds) for a in self.agents]

        # DECIDE: coordinator resolves conflicts
        coord = self.coordinator.coordinate(wm, self.rules, thresholds, agent_results,
                                            self.state["devices"])
        self._apply_final(coord["final_actions"])
        power_after = self.total_power()

        # alert history (only NEW alerts) and recommendations
        current_keys = set()
        for a in coord["alerts"]:
            key = (a["rule_id"], a["message"])
            current_keys.add(key)
            if key not in self._prev_alert_keys:
                self.alert_history.append({"time": now, "run": run_id, "level": a["level"],
                                           "message": a["message"], "location": a.get("location"),
                                           "rule_id": a["rule_id"], "agent_name": a["agent_name"]})
                self._log("alert", a["agent_name"], f"[{a['level']}] {a['message']}",
                          agent_key=a["agent"], rule_id=a["rule_id"])
        self._prev_alert_keys = current_keys
        for r in coord["recommendations"]:
            self._log("recommendation", r["agent_name"], r["message"],
                      agent_key=r["agent"], rule_id=r["rule_id"])

        # EXPLAIN
        steps, n = [], 0
        for res in agent_results + [coord]:
            for e in res["trace"]:
                n += 1
                s = dict(e)
                s["n"] = n
                s["agent_key"] = res["agent_key"]
                s["agent_name"] = res["agent"]
                steps.append(s)

        explanations = []
        for fa in coord["final_actions"]:
            tag = "APPLIED" if fa["changed"] else "KEPT"
            explanations.append(f"[{tag}] {fa['device_name']} -> {fa['command']}: {fa['why']}")
        for e in coord["resolution_events"]:
            explanations.append(f"[CONFLICT RESOLVED by {e['resolved_by_rule']}] {e['reason']}")
        for a in coord["alerts"]:
            explanations.append(f"[ALERT {a['level']}] {a['message']} (rule {a['rule_id']})")
        for r in coord["recommendations"]:
            explanations.append(f"[RECOMMENDATION] {r['message']} (rule {r['rule_id']})")
        if not explanations:
            explanations.append("No rule required any action: the home state is already consistent with all rules.")

        energy = {"before_w": power_before, "after_w": power_after,
                  "saved_w": round(power_before - power_after, 1)}
        self.energy_history.append({"run": run_id, "time": now, **energy})
        self.energy_history = self.energy_history[-30:]

        result = {
            "run_id": run_id, "time": now,
            "facts_before": facts_before, "facts_after": wm.to_list(),
            "agents": agent_results, "coordinator": coord, "steps": steps,
            "fired_rules": sorted({s["rule_id"] for s in steps}),
            "summary": {
                "rules_fired": len(steps),
                "proposals": len(coord["proposals"]),
                "suppressed": len(coord["suppressed_proposals"]),
                "actions_applied": sum(1 for f in coord["final_actions"] if f["changed"]),
                "alerts": len(coord["alerts"]),
                "recommendations": len(coord["recommendations"]),
            },
            "energy": energy, "explanations": explanations,
            "final_state": [self.device_view(d) for d in self.state["devices"]],
        }
        self.last_run = result
        return result

    def _apply_final(self, final_actions):
        for fa in final_actions:
            if not fa["changed"]:
                continue
            dev = self.state["devices"][fa["device"]]
            dev["state"] = fa["command"]
            for k, v in fa["params"].items():
                if k in ("level", "speed", "target_temp") and k in dev:
                    dev[k] = v
            self._log("decision", fa["winner_agent_name"],
                      f"Decided {fa['device_name']} -> {fa['command']} (rule {fa['winner_rule']}, "
                      f"priority {fa['priority']}).", agent_key=fa["winner_agent"],
                      device=fa["device"], rule_id=fa["winner_rule"])
            self._log("action", "Central Coordinator Agent",
                      f"Applied {fa['device_name']} -> {fa['command']}. {fa['why']}",
                      agent_key="coordinator", device=fa["device"], rule_id=fa["winner_rule"])

    # ------------------------------------------------------------------ read APIs
    def get_state(self):
        st = self.state
        rooms = {}
        for rid, info in HOME.items():
            rooms[rid] = {"id": rid, "name": info["name"], **st["rooms"][rid],
                          "devices": [self.device_view(d) for d, _ in info["devices"]]}
        devices = [self.device_view(d) for d in st["devices"]]
        occupied = [HOME[r]["name"] for r, v in st["rooms"].items() if v["presence"]]
        stats = {
            "total_devices": len(devices),
            "active_devices": sum(1 for d in devices if d["state"] == "ON"),
            "avg_temperature": round(mean(r["temperature"] for r in st["rooms"].values()), 1),
            "occupancy": "Occupied" if st["home_occupied"] else "Empty",
            "occupied_rooms": occupied,
            "total_power_w": self.total_power(),
            "security_status": self.security_status(),
            "active_alerts": len(self.last_run["coordinator"]["alerts"]) if self.last_run else 0,
            "manual_devices": sum(1 for d in devices if d["mode"] == "MANUAL"),
        }
        return {
            "home_occupied": st["home_occupied"], "door": st["door"],
            "rooms": rooms, "devices": devices,
            "thresholds": st["thresholds"], "threshold_meta": THRESHOLDS,
            "settings": st["settings"], "stats": stats,
            "last_run_id": self.run_counter,
            "recent_log": list(reversed(self.log))[:8],
        }

    def get_rules(self):
        fired = set(self.last_run["fired_rules"]) if self.last_run else set()
        out = []
        for r in self.rules:
            d = r.to_dict()
            d["fired_last_run"] = r.id in fired
            out.append(d)
        return out

    def get_agents(self):
        results = {}
        if self.last_run:
            for r in self.last_run["agents"] + [self.last_run["coordinator"]]:
                results[r["agent_key"]] = r
        out = []
        for ag in self.agents + [self.coordinator]:
            info = ag.info()
            info["rules"] = [r.id for r in self.rules if r.agent == ag.key]
            res = results.get(ag.key)
            if res is None:
                info.update({"status": "Idle (no automation run yet)", "observation_count": 0,
                             "rules_fired": 0, "cycle_count": 0, "decisions": [], "observations": []})
            else:
                if ag.key == "coordinator":
                    decisions = [f"{f['device_name']} -> {f['command']} "
                                 f"({'applied' if f['changed'] else 'kept'}, via {f['winner_rule']})"
                                 for f in res["final_actions"]]
                    decisions += [f"Suppressed {s['rule_id']} on {s['device']}: {s['resolved_by_rule']}"
                                  for s in res["suppressed_proposals"]]
                else:
                    decisions = [f"{p['rule_id']}: propose {p['device']} -> {p['command']}" for p in res["proposals"]]
                    decisions += [f"{a['rule_id']}: ALERT [{a['level']}] {a['message']}" for a in res["alerts"]]
                    decisions += [f"{r['rule_id']}: {r['message']}" for r in res["recommendations"]]
                fired = len(res["trace"])
                info.update({
                    "status": f"Active: fired {fired} rule(s)" if fired else "Monitoring: no rule fired",
                    "observation_count": len(res["observations"]), "rules_fired": fired,
                    "cycle_count": res["cycle_count"], "decisions": decisions,
                    "observations": res["observations"][:40],
                })
            info["recent_activity"] = [l for l in reversed(self.log) if l["agent_key"] == ag.key][:8]
            out.append(info)
        return out

    def get_knowledge(self):
        wm = build_working_memory(self.state)
        return {"facts": wm.to_list(),
                "derived_facts": [f for f in (self.last_run["facts_after"] if self.last_run else []) if f["derived"]],
                "relations": build_relations(self.rules)}

    def get_security(self):
        st = self.state
        return {
            "status": self.security_status(), "door": st["door"],
            "home_occupied": st["home_occupied"],
            "rooms": {rid: {"name": HOME[rid]["name"], "window": r["window"], "motion": r["motion"]}
                      for rid, r in st["rooms"].items()},
            "active_alerts": self.last_run["coordinator"]["alerts"] if self.last_run else [],
            "history": list(reversed(self.alert_history))[:50],
            "disclaimer": "Prototype simulation only. This is not a real security service.",
        }

    def get_energy(self):
        devs = [self.device_view(d) for d in self.state["devices"]]
        by_room, by_type = {}, {}
        for d in devs:
            by_room[d["room_name"]] = round(by_room.get(d["room_name"], 0) + d["power_w"], 1)
            by_type[d["type"]] = round(by_type.get(d["type"], 0) + d["power_w"], 1)
        return {
            "total_w": self.total_power(), "devices": devs, "by_room": by_room, "by_type": by_type,
            "history": self.energy_history[-20:],
            "recommendations": self.last_run["coordinator"]["recommendations"] if self.last_run else [],
            "before_after": self.last_run["energy"] if self.last_run else None,
        }

    def get_log(self, limit=100):
        return list(reversed(self.log))[:limit]

    # ------------------------------------------------------------------ scenarios
    def apply_setup(self, setup):
        sensors = {k: setup[k] for k in ("home_occupied", "door", "rooms", "devices") if k in setup}
        if sensors:
            self.update_sensors(sensors)
        if "settings" in setup or "thresholds" in setup:
            self.update_settings({"settings": setup.get("settings", {}),
                                  "thresholds": setup.get("thresholds", {})})
        for rid in setup.get("rules_disabled", []):
            self.set_rule_enabled(rid, False)
        for dev_id, mode in setup.get("modes", {}).items():
            self.set_mode(dev_id, mode)


def evaluate_expectations(expect, sim, result):
    checks = []
    fired = {s["rule_id"] for s in result["steps"]}
    coord = result["coordinator"]

    def add(name, expected, actual, ok):
        checks.append({"check": name, "expected": str(expected), "actual": str(actual), "ok": bool(ok)})

    for dev, want in expect.get("device_states", {}).items():
        actual = sim.state["devices"][dev]["state"]
        add(f"{dev} final state", want, actual, actual == want)
    for rid in expect.get("fired_rules", []):
        add(f"{rid} fired", "fired", "fired" if rid in fired else "not fired", rid in fired)
    for rid in expect.get("not_fired_rules", []):
        add(f"{rid} not fired", "not fired", "fired" if rid in fired else "not fired", rid not in fired)
    alert_rules = {a["rule_id"] for a in coord["alerts"]}
    for rid in expect.get("alerts", []):
        add(f"alert from {rid}", "raised", "raised" if rid in alert_rules else "missing", rid in alert_rules)
    if expect.get("no_alerts"):
        add("no alerts", 0, len(coord["alerts"]), len(coord["alerts"]) == 0)
    rec_rules = {r["rule_id"] for r in coord["recommendations"]}
    for rid in expect.get("recommendations", []):
        add(f"recommendation from {rid}", "present", "present" if rid in rec_rules else "missing", rid in rec_rules)
    supp = {s["rule_id"] for s in coord["suppressed_proposals"]}
    for rid in expect.get("suppressed", []):
        add(f"proposal of {rid} suppressed", "suppressed", "suppressed" if rid in supp else "not suppressed",
            rid in supp)
    return checks


def run_scenario(scn, sim=None):
    """Run a scenario on a fresh simulator, or load it into `sim` (the live one)."""
    on_main = sim is not None
    if on_main:
        sim.reset()
    else:
        sim = HomeSimulator()
    sim.apply_setup(scn.get("setup", {}))
    result = sim.run_automation()
    checks = evaluate_expectations(scn.get("expect", {}), sim, result)
    out = {
        "id": scn["id"], "name": scn["name"], "description": scn.get("description", ""),
        "passed": all(c["ok"] for c in checks), "checks": checks,
        "summary": result["summary"], "explanations": result["explanations"],
        "fired_rules": result["fired_rules"],
    }
    if on_main:
        out["run"] = result
    return out