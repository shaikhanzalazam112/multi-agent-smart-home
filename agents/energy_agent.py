from .base_agent import BaseAgent


class EnergyAgent(BaseAgent):
    key = "energy"
    name = "Energy Management Agent"
    description = "Finds devices that waste energy and recommends savings."
    responsibilities = [
        "Monitor device states and simulated power draw",
        "Detect unnecessary devices in empty rooms",
        "Propose OFF decisions and energy-saving recommendations",
    ]
    observes = ["presence", "device_state", "device_power_w"]