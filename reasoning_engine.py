"""
reasoning_engine.py
Custom forward-chaining inference engine (no external library).

Concepts (explain these in the viva):
  * Working Memory  : the set of current facts  (predicate, subject) -> value
  * Rule            : IF <conditions> THEN <actions>
  * Matching        : find every variable binding that satisfies a rule's conditions
  * Conflict set    : all rule instances that can fire in this cycle
  * Selection       : sorted by priority, then specificity (more conditions first)
  * Refraction      : the same rule + same bindings never fires twice
  * Fixpoint        : stop when no new rule instance can fire (or the safety limit is hit)
"""
import operator

OPS = {
    "==": operator.eq, "!=": operator.ne,
    ">": operator.gt, "<": operator.lt,
    ">=": operator.ge, "<=": operator.le,
}

UNBOUND = object()


def is_var(x):
    return isinstance(x, str) and x.startswith("?")


def is_thr(x):
    return isinstance(x, str) and x.startswith("$")


def fact_text(pred, subject, value):
    return f"{pred}({subject}) = {value}"


class WorkingMemory:
    """Stores facts as (predicate, subject) -> value."""

    def __init__(self):
        self.facts = {}
        self.derived = set()

    def assert_fact(self, pred, subject, value, derived=False):
        key = (pred, subject)
        changed = key not in self.facts or self.facts[key] != value
        self.facts[key] = value
        if derived:
            self.derived.add(key)
        return changed

    def get(self, pred, subject, default=None):
        return self.facts.get((pred, subject), default)

    def has(self, pred, subject):
        return (pred, subject) in self.facts

    def by_pred(self, pred):
        return [(s, v) for (p, s), v in self.facts.items() if p == pred]

    def to_list(self):
        items = sorted(self.facts.items(), key=lambda kv: (kv[0][0], str(kv[0][1])))
        return [
            {"predicate": p, "subject": s, "value": v, "derived": (p, s) in self.derived}
            for (p, s), v in items
        ]


class Rule:
    def __init__(self, data):
        self.id = data["id"]
        self.agent = data["agent"]
        self.kind = data.get("kind", "action")
        self.priority = data.get("priority", 50)
        self.stage = data.get("stage", 1)
        self.applies_to = data.get("applies_to", "any")
        self.conditions = data["if"]
        self.actions = data["then"]
        self.if_text = data.get("if_text", "")
        self.then_text = data.get("then_text", "")
        self.explanation = data.get("explanation", "")
        self.enabled = data.get("enabled", True)
        self.locked = data.get("locked", False)

    def to_dict(self):
        return {
            "id": self.id, "agent": self.agent, "kind": self.kind,
            "priority": self.priority, "stage": self.stage,
            "applies_to": self.applies_to, "if_text": self.if_text,
            "then_text": self.then_text, "explanation": self.explanation,
            "enabled": self.enabled, "locked": self.locked,
        }


class _SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def _pretty(v):
    return v.replace("_", " ") if isinstance(v, str) else v


class ForwardChainingEngine:
    def __init__(self, max_cycles=20):
        self.max_cycles = max_cycles

    # ------------------------------------------------------------ helpers
    @staticmethod
    def _compare(a, op, b):
        try:
            return OPS[op](a, b)
        except TypeError:
            return False

    @staticmethod
    def _resolve(term, bindings, thr):
        if is_thr(term):
            key = term[1:]
            if key not in thr:
                raise KeyError(f"Unknown threshold '{key}'")
            return thr[key]
        if is_var(term):
            return bindings.get(term, UNBOUND)
        return term

    def _subst(self, value, bindings, thr, ctx):
        if isinstance(value, dict):
            return {k: self._subst(v, bindings, thr, ctx) for k, v in value.items()}
        if isinstance(value, list):
            return [self._subst(v, bindings, thr, ctx) for v in value]
        if is_var(value):
            v = bindings.get(value, UNBOUND)
            if v is UNBOUND:
                raise ValueError(f"Variable {value} is not bound in the rule")
            return v
        if is_thr(value):
            return thr[value[1:]]
        if isinstance(value, str) and "{" in value:
            return value.format_map(ctx)
        return value

    # ------------------------------------------------------------ matching
    def _match(self, conds, i, bindings, matched, wm, thr):
        """Generator: yields (bindings, matched_fact_texts) for every way the
        conditions conds[i:] can be satisfied (a simple backtracking join)."""
        if i == len(conds):
            yield dict(bindings), list(matched)
            return
        c = conds[i]

        # --- comparison between already bound variables / thresholds
        if "test" in c:
            left, op, right = c["test"]
            lv = self._resolve(left, bindings, thr)
            rv = self._resolve(right, bindings, thr)
            if lv is UNBOUND or rv is UNBOUND:
                return
            if self._compare(lv, op, rv):
                matched.append(f"test: {lv} {op} {rv}")
                yield from self._match(conds, i + 1, bindings, matched, wm, thr)
                matched.pop()
            return

        # --- aggregate: count facts of a predicate
        if "count" in c:
            spec = c["count"]
            n = sum(1 for _, v in wm.by_pred(spec["pred"])
                    if "value" not in spec or v == spec["value"])
            target = self._resolve(c["value"], bindings, thr)
            if target is UNBOUND or not self._compare(n, c.get("op", ">="), target):
                return
            b2 = dict(bindings)
            if c.get("bind"):
                b2[c["bind"]] = n
            matched.append(f"count({spec['pred']}) = {n}")
            yield from self._match(conds, i + 1, b2, matched, wm, thr)
            matched.pop()
            return

        pred = c["pred"]
        op = c.get("op", "==")
        s_term = c.get("subject")
        v_term = c.get("value", True)

        # --- negation as failure: fact must NOT exist
        if c.get("absent"):
            subj = self._resolve(s_term, bindings, thr)
            if subj is UNBOUND:
                return
            if not wm.has(pred, subj):
                matched.append(f"no {pred}({subj})")
                yield from self._match(conds, i + 1, bindings, matched, wm, thr)
                matched.pop()
            return

        # --- normal fact condition
        for subj, val in wm.by_pred(pred):
            b2 = dict(bindings)
            if is_var(s_term):
                if s_term in b2 and b2[s_term] != subj:
                    continue
                b2[s_term] = subj
            elif s_term is not None and s_term != subj:
                continue

            if is_var(v_term) and v_term not in b2:
                if op != "==":
                    continue
                b2[v_term] = val
            else:
                target = self._resolve(v_term, b2, thr)
                if target is UNBOUND or not self._compare(val, op, target):
                    continue

            if c.get("bind"):
                if c["bind"] in b2 and b2[c["bind"]] != val:
                    continue
                b2[c["bind"]] = val

            matched.append(fact_text(pred, subj, val))
            yield from self._match(conds, i + 1, b2, matched, wm, thr)
            matched.pop()

    # ------------------------------------------------------------ firing
    @staticmethod
    def _emit_text(item):
        kind = item.get("kind")
        if kind == "proposal":
            return f"PROPOSE {item['device']} -> {item['command']}"
        if kind == "alert":
            return f"ALERT[{item['level']}] {item['message']}"
        if kind == "recommend":
            return f"RECOMMEND {item['message']}"
        if kind == "suppress":
            return f"SUPPRESS proposal {item['proposal']}"
        if kind == "forward_alert":
            return f"FORWARD alert {item['alert']}"
        return f"EMIT {kind}"

    def _fire(self, rule, bindings, matched, wm, thr, cycle, step, emitted):
        ctx = _SafeDict(thr)
        ctx.update({k.lstrip("?"): _pretty(v) for k, v in bindings.items()})
        explanation = rule.explanation.format_map(ctx) if rule.explanation else ""
        action_texts = []
        for act in rule.actions:
            if act["type"] == "derive":
                subject = self._subst(act["subject"], bindings, thr, ctx)
                value = self._subst(act.get("value", True), bindings, thr, ctx)
                wm.assert_fact(act["pred"], subject, value, derived=True)
                action_texts.append("DERIVE " + fact_text(act["pred"], subject, value))
            elif act["type"] == "emit":
                item = {k: self._subst(v, bindings, thr, ctx)
                        for k, v in act.items() if k != "type"}
                item.update({
                    "rule_id": rule.id, "agent": rule.agent, "priority": rule.priority,
                    "explanation": explanation, "matched_facts": list(matched), "step": step,
                })
                emitted.append(item)
                action_texts.append(self._emit_text(item))
            else:
                raise ValueError(f"Unknown action type '{act['type']}' in rule {rule.id}")
        return {
            "step": step, "cycle": cycle, "rule_id": rule.id, "agent": rule.agent,
            "priority": rule.priority, "condition": rule.if_text,
            "matched_facts": list(matched),
            "bindings": {k.lstrip("?"): v for k, v in bindings.items()},
            "actions": action_texts, "explanation": explanation,
        }

    # ------------------------------------------------------------ main loop
    def run(self, wm, rules, thresholds):
        active = [r for r in rules if r.enabled]
        fired_keys = set()
        trace, emitted, cycles = [], [], []
        matched_ids = set()
        cycle = 0
        step = 0
        stopped = "fixpoint"

        while True:
            # 1) MATCH: build the conflict set against the current working memory
            conflict_set = []
            for rule in active:
                for bindings, matched in self._match(rule.conditions, 0, {}, [], wm, thresholds):
                    key = (rule.id, tuple(sorted((k, str(v)) for k, v in bindings.items())))
                    if key in fired_keys:          # refraction
                        continue
                    conflict_set.append((rule, bindings, matched, key))
            if not conflict_set:
                break                              # fixpoint reached
            if cycle >= self.max_cycles:
                stopped = "safety_limit"
                break

            cycle += 1
            # 2) SELECT order: priority, then specificity, then id
            conflict_set.sort(key=lambda c: (-c[0].priority, -len(c[0].conditions),
                                             c[0].id, str(c[3][1])))
            record = {
                "cycle": cycle,
                "matched": [{"rule_id": c[0].id,
                             "bindings": {k.lstrip("?"): v for k, v in c[1].items()}}
                            for c in conflict_set],
                "fired": [],
            }
            # 3) FIRE
            for rule, bindings, matched, key in conflict_set:
                fired_keys.add(key)
                step += 1
                matched_ids.add(rule.id)
                trace.append(self._fire(rule, bindings, matched, wm, thresholds,
                                        cycle, step, emitted))
                record["fired"].append(rule.id)
            cycles.append(record)

        return {
            "trace": trace, "emitted": emitted, "cycles": cycles, "stopped": stopped,
            "cycle_count": len(cycles),
            "unmatched_rules": [r.id for r in active if r.id not in matched_ids],
            "disabled_rules": [r.id for r in rules if not r.enabled],
        }