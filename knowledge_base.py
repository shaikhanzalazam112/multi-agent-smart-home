"""
knowledge_base.py
REPRESENT stage: domain structure, thresholds, default home state, facts, relations.
Rules themselves live in data/rules.json (data, not hard-coded if/else).
"""
import json
import os

from reasoning_engine import Rule, WorkingMemory

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RULES_FILE = os.path.join(BASE_DIR, "data", "rules.json")
SCENARIOS_FILE = os.path.join(BASE_DIR, "data", "scenarios.json")

# ---------------------------------------------------------------- entities
HOME = {
    "living_room": {"name": "Living Room", "devices": [
        ("light_living", "light"), ("fan_living", "fan"), ("ac_living", "ac")]},
    "bedroom": {"name": "Bedroom", "devices": [
        ("light_bedroom", "light"), ("fan_bedroom", "fan"), ("ac_bedroom", "ac")]},
    "kitchen": {"name": "Kitchen", "devices": [
        ("light_kitchen", "light"), ("fan_kitchen", "fan")]},
    "bathroom": {"name": "Bathroom", "devices": [
        ("light_bathroom", "light"), ("fan_bathroom", "fan")]},
}
TYPE_LABEL = {"light": "Light", "fan": "Fan", "ac": "Air Conditioner"}

# ---------------------------------------------------------------- configurable thresholds
THRESHOLDS = {
    "fan_on_temp":        {"default": 28,  "label": "Fan ON above (°C)",            "min": 20, "max": 40, "editable": True},
    "fan_off_temp":       {"default": 24,  "label": "Fan OFF below (°C)",           "min": 15, "max": 35, "editable": True},
    "ac_on_temp":         {"default": 30,  "label": "AC ON above (°C)",             "min": 22, "max": 45, "editable": True},
    "ac_off_temp":        {"default": 26,  "label": "AC OFF below (°C)",            "min": 18, "max": 40, "editable": True},
    "ac_target":          {"default": 24,  "label": "AC target set by agents (°C)", "min": 16, "max": 30, "editable": True},
    "dark_below":         {"default": 30,  "label": "Room is DARK below (0-100)",   "min": 5,  "max": 50, "editable": True},
    "bright_above":       {"default": 70,  "label": "Room is BRIGHT above (0-100)", "min": 50, "max": 95, "editable": True},
    "multi_device_count": {"default": 3,   "label": "Many unnecessary devices (count)", "min": 2, "max": 10, "editable": True},
    "saving_ac_target":   {"default": 26,  "label": "Energy-saving AC target (°C)", "min": 20, "max": 30, "editable": True},
    "safety_priority":    {"default": 100, "label": "Safety priority (fixed)",      "min": 100, "max": 100, "editable": False},
}
DEFAULT_SETTINGS = {"energy_saving_mode": False, "ac_enabled": True, "auto_run_on_change": False}

# ---------------------------------------------------------------- relationships
AGENT_CONTROLS = {
    "lighting": ["light"], "climate": ["fan", "ac"],
    "security": ["light"], "energy": ["light", "fan", "ac"],
}
AGENT_SENSORS = {
    "lighting": ["brightness", "presence"], "climate": ["temperature", "presence"],
    "security": ["motion", "window", "presence"], "energy": ["presence"],
}
ROOM_SENSORS = ["temperature", "brightness", "presence", "motion", "window"]


def device_name(dev_id, dev):
    return f"{HOME[dev['room']]['name']} {TYPE_LABEL[dev['type']]}"


def device_power(dev):
    """Simulated power draw in watts."""
    if dev["state"] != "ON":
        return 0
    if dev["type"] == "light":
        return round(12 * dev["level"] / 100, 1)
    if dev["type"] == "fan":
        return 25 * dev["speed"]
    return int(1200 - (dev["target_temp"] - 16) * 40)      # AC: lower target = more power


def default_state():
    rooms = {
        rid: {"temperature": 26, "brightness": 50, "presence": rid == "living_room",
              "motion": False, "window": "closed"}
        for rid in HOME
    }
    devices = {}
    for rid, info in HOME.items():
        for dev_id, typ in info["devices"]:
            d = {"room": rid, "type": typ, "state": "OFF", "mode": "AUTO"}
            if typ == "light":
                d["level"] = 80
            elif typ == "fan":
                d["speed"] = 2
            else:
                d["target_temp"] = 24
            devices[dev_id] = d
    return {
        "home_occupied": True, "door": "closed", "rooms": rooms, "devices": devices,
        "thresholds": {k: v["default"] for k, v in THRESHOLDS.items()},
        "settings": dict(DEFAULT_SETTINGS),
    }


def build_working_memory(state):
    """Turn the simulated home state into structured facts."""
    wm = WorkingMemory()
    wm.assert_fact("home_occupied", "home", state["home_occupied"])
    wm.assert_fact("door", "main_door", state["door"])
    for rid, r in state["rooms"].items():
        for key in ROOM_SENSORS:
            wm.assert_fact(key, rid, r[key])
    for dev_id, d in state["devices"].items():
        wm.assert_fact("device_room", dev_id, d["room"])
        wm.assert_fact("device_type", dev_id, d["type"])
        wm.assert_fact("device_state", dev_id, d["state"])
        wm.assert_fact("device_mode", dev_id, d["mode"])
        wm.assert_fact("device_power_w", dev_id, device_power(d))
        if d["type"] == "light":
            wm.assert_fact("device_level", dev_id, d["level"])
        elif d["type"] == "fan":
            wm.assert_fact("device_speed", dev_id, d["speed"])
        else:
            wm.assert_fact("device_target_temp", dev_id, d["target_temp"])
    for k, v in state["settings"].items():
        wm.assert_fact("setting", k, v)
    return wm


def build_relations(rules):
    rel = []
    for rid, info in HOME.items():
        for dev_id, _typ in info["devices"]:
            rel.append(("contains", rid, dev_id))
        for kind in ROOM_SENSORS:
            rel.append(("monitors", f"sensor_{kind}_{rid}", rid))
    rel.append(("monitors", "sensor_door_main", "home"))
    for agent, types in AGENT_CONTROLS.items():
        for rid, info in HOME.items():
            for dev_id, typ in info["devices"]:
                if typ in types:
                    rel.append(("controls", agent, dev_id))
        for kind in AGENT_SENSORS[agent]:
            for rid in HOME:
                rel.append(("observes", agent, f"sensor_{kind}_{rid}"))
        rel.append(("receives_from", "coordinator", agent))
    rel.append(("observes", "security", "sensor_door_main"))
    for r in rules:
        rel.append(("applies_to", r.id, r.applies_to))
    return [{"subject": s, "relation": r, "object": o} for s, r, o in rel]


def load_rules():
    with open(RULES_FILE, encoding="utf-8") as f:
        return [Rule(d) for d in json.load(f)]


def load_scenarios():
    with open(SCENARIOS_FILE, encoding="utf-8") as f:
        return json.load(f)