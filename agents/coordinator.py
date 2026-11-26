from knowledge_base import device_name
from .base_agent import BaseAgent


class CoordinatorAgent(BaseAgent):
    key = "coordinator"
    name = "Central Coordinator Agent"
    description = "Receives all agent decisions, resolves conflicts by priority rules and updates the home state."
    responsibilities = [
        "Receive observations and proposals from the four agents",
        "Resolve conflicts with IF-THEN priority rules (CRD-01..CRD-04)",
        "Respect manual mode (except safety-priority proposals)",
        "Guarantee one consistent final action per device",
        "Record every decision in the central log",
    ]
    observes = ["proposal", "alert_level", "device_mode"]

    @staticmethod
    def _brief(p):
        return {"id": p["id"], "rule_id": p["rule_id"], "agent_name": p["agent_name"],
                "device": p["device"], "command": p["command"], "priority": p["priority"]}

    def coordinate(self, wm, rules, thresholds, agent_results, devices):
        proposals, alerts, recommendations = [], [], []
        for res in agent_results:
            for p in res["proposals"]:
                q = dict(p)
                q["id"] = f"P{len(proposals) + 1}"
                q["agent_name"] = res["agent"]
                proposals.append(q)
            for a in res["alerts"]:
                q = dict(a)
                q["id"] = f"A{len(alerts) + 1}"
                q["agent_name"] = res["agent"]
                alerts.append(q)
            for r in res["recommendations"]:
                q = dict(r)
                q["agent_name"] = res["agent"]
                recommendations.append(q)

        # Proposals and alerts become FACTS, so the coordinator also reasons by rules
        for p in proposals:
            wm.assert_fact("proposal", p["id"], True)
            wm.assert_fact("proposal_device", p["id"], p["device"])
            wm.assert_fact("proposal_command", p["id"], p["command"])
            wm.assert_fact("proposal_priority", p["id"], p["priority"])
            wm.assert_fact("proposal_agent", p["id"], p["agent"])
            wm.assert_fact("proposal_rule", p["id"], p["rule_id"])
        for a in alerts:
            wm.assert_fact("alert_level", a["id"], a["level"])
            wm.assert_fact("alert_message", a["id"], a["message"])

        mine = [r for r in rules if r.agent == self.key]
        r1 = self.engine.run(wm, [r for r in mine if r.stage == 1], thresholds)   # manual filter
        r2 = self.engine.run(wm, [r for r in mine if r.stage == 2], thresholds)   # conflicts + alerts
        for c in r1["cycles"]:
            c["stage"] = 1
        for c in r2["cycles"]:
            c["stage"] = 2
        trace = r1["trace"] + r2["trace"]
        for i, e in enumerate(trace, 1):
            e["step"] = i

        by_id = {p["id"]: p for p in proposals}
        events, suppressed = [], []
        for e in r1["emitted"] + r2["emitted"]:
            if e["kind"] != "suppress":
                continue
            p = by_id[e["proposal"]]
            by = by_id.get(e.get("by"))
            events.append({"resolved_by_rule": e["rule_id"], "device": p["device"],
                           "suppressed": self._brief(p),
                           "by": self._brief(by) if by else None, "reason": e["reason"]})
            suppressed.append({**self._brief(p), "reason": e["reason"],
                               "resolved_by_rule": e["rule_id"]})

        # Final decision: one action per device
        survivors = [p for p in proposals if not wm.has("suppressed", p["id"])]
        by_dev = {}
        for p in survivors:
            by_dev.setdefault(p["device"], []).append(p)

        final = []
        for dev_id in sorted(by_dev):
            group = sorted(by_dev[dev_id], key=lambda p: (-p["priority"], p["id"]))
            fallback = False
            if len({p["command"] for p in group}) > 1:      # defensive: should never happen
                fallback = True
                group = [p for p in group if p["command"] == "OFF"] or group
            winner = group[0]
            supporters = [p for p in group[1:] if p["command"] == winner["command"]]
            overridden = [p for p in proposals
                          if p["device"] == dev_id and wm.has("suppressed", p["id"])]
            cur = devices[dev_id]
            params = winner.get("params") or {}
            changed = cur["state"] != winner["command"]
            if (not changed and winner["command"] == "ON" and "target_temp" in params
                    and cur.get("target_temp") != params["target_temp"]):
                changed = True

            why = winner["explanation"]
            if supporters:
                why += " Also requested by " + ", ".join(
                    f"{p['rule_id']} ({p['agent_name']})" for p in supporters) + "."
            if overridden:
                why += " Overrode: " + "; ".join(
                    f"{p['rule_id']} ({p['agent_name']}, {p['command']}, priority {p['priority']})"
                    for p in overridden) + "."
            if fallback:
                why += " Fallback rule used: conflicting commands remained, so OFF was chosen."
            if not changed:
                why += " The device was already in this state, so no change was needed."

            final.append({
                "device": dev_id, "device_name": device_name(dev_id, cur),
                "command": winner["command"], "params": params, "changed": changed,
                "winner_rule": winner["rule_id"], "winner_agent": winner["agent"],
                "winner_agent_name": winner["agent_name"], "priority": winner["priority"],
                "supporting_rules": [p["rule_id"] for p in supporters],
                "overridden": [self._brief(p) for p in overridden],
                "matched_facts": winner["matched_facts"], "why": why,
            })

        observations = [{"predicate": "proposal", "subject": p["id"],
                         "value": f"{p['rule_id']}: {p['device']} -> {p['command']} (priority {p['priority']})"}
                        for p in proposals]
        return {
            "agent_key": self.key, "agent": self.name,
            "observations": observations,
            "trace": trace, "cycles": r1["cycles"] + r2["cycles"],
            "cycle_count": r1["cycle_count"] + r2["cycle_count"],
            "stopped": "safety_limit" if "safety_limit" in (r1["stopped"], r2["stopped"]) else "fixpoint",
            "rules_total": len(mine), "rules_enabled": sum(1 for r in mine if r.enabled),
            "unmatched_rules": r1["unmatched_rules"] + r2["unmatched_rules"],
            "disabled_rules": r1["disabled_rules"],
            "proposals": proposals, "suppressed_proposals": suppressed,
            "resolution_events": events, "final_actions": final,
            "alerts": alerts, "recommendations": recommendations,
        }