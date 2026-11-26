from .base_agent import BaseAgent


class ClimateAgent(BaseAgent):
    key = "climate"
    name = "Climate Control Agent"
    description = "Manages comfort using fans and air conditioners with configurable thresholds."
    responsibilities = [
        "Monitor room temperature and presence",
        "Propose fan ON/OFF decisions",
        "Propose AC ON/OFF decisions when AC automation is enabled",
    ]
    observes = ["temperature", "presence"]