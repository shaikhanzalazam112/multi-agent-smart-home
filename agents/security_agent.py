from .base_agent import BaseAgent


class SecurityAgent(BaseAgent):
    key = "security"
    name = "Security Agent"
    description = "Detects unusual simulated conditions. Prototype only, not a real security service."
    responsibilities = [
        "Monitor simulated door, window and motion events",
        "Raise HIGH alerts and WARNINGS",
        "Propose deterrence lighting (safety priority 100)",
    ]
    observes = ["motion", "door", "window", "home_occupied"]