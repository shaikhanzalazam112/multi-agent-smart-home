from .base_agent import BaseAgent


class LightingAgent(BaseAgent):
    key = "lighting"
    name = "Smart Lighting Agent"
    description = "Keeps lighting matched to ambient brightness and room occupancy."
    responsibilities = [
        "Monitor ambient room brightness",
        "Monitor human presence in each room",
        "Propose light ON/OFF decisions to the coordinator",
    ]
    observes = ["brightness", "presence"]