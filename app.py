import threading

from flask import Flask, jsonify, render_template, request
from jinja2 import TemplateNotFound
from werkzeug.exceptions import HTTPException

from simulator import HomeSimulator, ValidationError, load_scenarios, run_scenario

app = Flask(__name__)
sim = HomeSimulator()
lock = threading.Lock()


def ok(data=None):
    return jsonify({"ok": True, "data": data})


def fail(message, code=400):
    return jsonify({"ok": False, "error": message}), code


def body():
    data = request.get_json(silent=True)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValidationError("JSON body must be an object.")
    return data


@app.errorhandler(ValidationError)
def handle_validation(e):
    return fail(str(e), 400)


@app.errorhandler(Exception)
def handle_any(e):
    if isinstance(e, HTTPException):
        if request.path.startswith("/api/"):
            return fail(e.description, e.code)
        return e
    if request.path.startswith("/api/"):
        return fail(f"Internal error: {e}", 500)
    raise e


# ------------------------------------------------------------------ pages
PAGES = {
    "/": "index", "/dashboard": "dashboard", "/rooms": "rooms", "/devices": "devices",
    "/agents": "agents", "/automation": "automation", "/reasoning": "reasoning",
    "/security": "security", "/analytics": "analytics", "/settings": "settings",
    "/testing": "testing",
}


def page(name):
    try:
        return render_template(f"{name}.html", active=name)
    except TemplateNotFound:
        return (f"<h2>Page '{name}' is not installed yet (frontend comes in Part 2).</h2>"
                f"<p>The API already works: <a href='/api/state'>/api/state</a></p>")


for _path, _name in PAGES.items():
    app.add_url_rule(_path, endpoint=_name, view_func=(lambda n=_name: page(n)))


# ------------------------------------------------------------------ API: read
@app.get("/api/state")
def api_state():
    with lock:
        return ok(sim.get_state())


@app.get("/api/rules")
def api_rules():
    with lock:
        return ok(sim.get_rules())


@app.get("/api/agents")
def api_agents():
    with lock:
        return ok(sim.get_agents())


@app.get("/api/knowledge")
def api_knowledge():
    with lock:
        return ok(sim.get_knowledge())


@app.get("/api/reasoning")
def api_reasoning():
    with lock:
        return ok(sim.last_run)


@app.get("/api/security")
def api_security():
    with lock:
        return ok(sim.get_security())


@app.get("/api/energy")
def api_energy():
    with lock:
        return ok(sim.get_energy())


@app.get("/api/log")
def api_log():
    with lock:
        return ok(sim.get_log(int(request.args.get("limit", 100))))


# ------------------------------------------------------------------ API: write
@app.post("/api/sensors")
def api_sensors():
    with lock:
        return ok(sim.update_sensors(body()))


@app.post("/api/run")
def api_run():
    with lock:
        return ok(sim.run_automation(body().get("facts")))


@app.post("/api/device/<dev_id>/control")
def api_device_control(dev_id):
    with lock:
        return ok(sim.manual_control(dev_id, body()))


@app.post("/api/device/<dev_id>/mode")
def api_device_mode(dev_id):
    with lock:
        return ok(sim.set_mode(dev_id, body().get("mode")))


@app.post("/api/rules/<rule_id>/toggle")
def api_rule_toggle(rule_id):
    with lock:
        return ok(sim.set_rule_enabled(rule_id, body().get("enabled")))


@app.post("/api/settings")
def api_settings():
    with lock:
        return ok(sim.update_settings(body()))


@app.post("/api/reset")
def api_reset():
    with lock:
        sim.reset()
        return ok(sim.get_state())


# ------------------------------------------------------------------ API: scenarios
@app.get("/api/scenarios")
def api_scenarios():
    return ok([{"id": s["id"], "name": s["name"], "description": s.get("description", ""),
                "expect": s.get("expect", {})} for s in load_scenarios()])


@app.post("/api/scenarios/<sid>/run")
def api_scenario_run(sid):
    scn = next((s for s in load_scenarios() if s["id"] == sid), None)
    if scn is None:
        return fail(f"Unknown scenario '{sid}'.", 404)
    with lock:
        if body().get("load"):
            return ok(run_scenario(scn, sim))
        return ok(run_scenario(scn))


@app.post("/api/scenarios/run_all")
def api_scenarios_all():
    results = [run_scenario(s) for s in load_scenarios()]
    passed = sum(1 for r in results if r["passed"])
    return ok({"total": len(results), "passed": passed, "failed": len(results) - passed,
               "results": results})


if __name__ == "__main__":
    app.run(debug=True, port=5000)