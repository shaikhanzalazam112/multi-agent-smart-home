class BaseAgent:
    """Every agent has: observations (sensors), its own rules, a decision process
    (the shared forward-chaining engine run on ITS rules) and outputs."""
    key = ""
    name = ""
    description = ""
    responsibilities = []
    observes = []          # predicates this agent observes

    def __init__(self, engine):
        self.engine = engine

    def info(self):
        return {"key": self.key, "name": self.name, "description": self.description,
                "responsibilities": self.responsibilities, "observes": self.observes}

    def observations(self, wm):
        items = sorted(wm.facts.items(), key=lambda kv: (kv[0][0], str(kv[0][1])))
        return [{"predicate": p, "subject": s, "value": v}
                for (p, s), v in items
                if p in self.observes and (p, s) not in wm.derived]

    def decide(self, wm, rules, thresholds):
        mine = [r for r in rules if r.agent == self.key]
        observed = self.observations(wm)
        res = self.engine.run(wm, mine, thresholds)
        emitted = res["emitted"]
        return {
            "agent_key": self.key, "agent": self.name,
            "observations": observed,
            "trace": res["trace"], "cycles": res["cycles"],
            "cycle_count": res["cycle_count"], "stopped": res["stopped"],
            "rules_total": len(mine), "rules_enabled": sum(1 for r in mine if r.enabled),
            "unmatched_rules": res["unmatched_rules"], "disabled_rules": res["disabled_rules"],
            "proposals": [e for e in emitted if e["kind"] == "proposal"],
            "alerts": [e for e in emitted if e["kind"] == "alert"],
            "recommendations": [e for e in emitted if e["kind"] == "recommend"],
        }
        