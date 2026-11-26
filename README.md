

\# Multi-Agent Smart Home Automation System



A Python and Flask-based smart home simulation that demonstrates how multiple intelligent agents collaborate to monitor home conditions, reason over rules, resolve conflicting decisions, and manage simulated devices.



\## Project Overview



The Multi-Agent Smart Home Automation System uses a multi-agent architecture and a forward-chaining reasoning engine to simulate intelligent home automation.



Four specialist agents independently analyze simulated sensor information and generate proposals. A Central Coordinator Agent evaluates those proposals, resolves conflicts according to priority rules, and selects consistent final actions for simulated devices.



The application also provides a web-based interface for monitoring agents, viewing reasoning traces, managing automation rules, and running predefined scenarios.



\*\*Note:\*\* This is an academic software simulation. It does not directly control real smart home hardware or provide a real security service.



\## Key Features



\- Multi-agent architecture with four specialist agents and one coordinator.

\- Rule-based reasoning using forward chaining.

\- Shared knowledge base and simulated sensor facts.

\- Conflict resolution using priority rules.

\- Simulated device control and automation.

\- Agent observations, proposals, alerts, and recommendations.

\- Reasoning traces for understanding decisions.

\- 15 predefined simulation scenarios.

\- Web-based dashboard built with Flask.

\- Automated tests using pytest.



\## System Architecture



The system follows this general workflow:



1\. Simulated sensors provide home environment information.

2\. Sensor information is represented as facts in the Knowledge Base.

3\. Specialist agents observe relevant facts and apply their own rules.

4\. Agents generate proposals, alerts, or recommendations.

5\. The Central Coordinator evaluates proposals and resolves conflicts.

6\. Final decisions update the simulated device states.

7\. The system records decisions and reasoning information.



\## Intelligent Agents



\### 1. Smart Lighting Agent

\- Monitors room brightness.

\- Observes human presence.

\- Proposes lighting ON/OFF decisions.



\### 2. Climate Control Agent

\- Monitors room temperature and presence.

\- Proposes fan ON/OFF decisions.

\- Supports air-conditioner automation when enabled.



\### 3. Security Agent

\- Monitors simulated door, window, and motion events.

\- Generates security alerts.

\- Can propose deterrence lighting actions.



\### 4. Energy Management Agent

\- Monitors simulated device states and power consumption.

\- Detects unnecessary active devices.

\- Proposes energy-saving actions and recommendations.



\### 5. Central Coordinator Agent

\- Receives proposals from specialist agents.

\- Resolves conflicting decisions using priority rules.

\- Respects manual device mode, subject to safety-priority proposals.

\- Selects a consistent final action for each device.

\- Records decision information.



\## Technology Stack



\- Python

\- Flask

\- HTML

\- CSS

\- JavaScript

\- JSON

\- Pytest



\## Project Structure



```text

multi-agent-smart-home/

├── agents/

├── data/

├── static/

├── templates/

├── tests/

├── app.py

├── knowledge\_base.py

├── reasoning\_engine.py

├── simulator.py

├── pytest.ini

├── requirements.txt

├── requirements-dev.txt

├── .gitignore

└── README.md

```





\## 📸 Project Screenshots



\### 1. Main Dashboard

!\[Smart Home Dashboard](screenshots/dashboard.png)



\### 2. Agent Control Center

!\[Agent Control Center](screenshots/agent-control-center.png)



\### 3. Scenario Lab

!\[Scenario Lab](screenshots/scenario-lab.png)



\### 4. AI Reasoning Center

!\[AI Reasoning Center](screenshots/reasoning-center.png)



\### 5. Analytics Dashboard

!\[Analytics Dashboard](screenshots/analytics.png)







\## Installation and Setup



\### Prerequisites



\- Python installed on your computer.

\- pip package installer.

\- Git (optional, for version control).



\### 1. Clone the Repository



```bash

git clone https://github.com/shaikhanzalazam112/multi-agent-smart-home.git

```



\### 2. Open the Project Directory



```bash

cd multi-agent-smart-home

```



\### 3. Create a Virtual Environment



Windows:



```bash

py -m venv .venv

```



\### 4. Activate the Environment



Windows Command Prompt:



```bash

.venv\\Scripts\\activate

```



Windows PowerShell:



```powershell

.\\.venv\\Scripts\\Activate.ps1

```



\### 5. Install Dependencies



```bash

python -m pip install -r requirements.txt

```



\### 6. Run the Application



```bash

python app.py

```



Open the following address in your browser:



http://127.0.0.1:5000



\## Running Automated Tests



Install development dependencies:



```bash

python -m pip install -r requirements-dev.txt

```



Run the test suite:



```bash

python -m pytest -v

```



\## Simulation Scenarios



The project includes 15 predefined scenarios covering examples such as:



\- Dark rooms with a person present.

\- Bright rooms.

\- Empty rooms with lights switched on.

\- Temperature-based climate decisions.

\- Motion and door security events.

\- Energy-saving recommendations.

\- Conflicting agent proposals.

\- Manual and automatic device modes.

\- Disabled rules.

\- Security-priority decisions.



\## Learning Objectives



This project demonstrates practical concepts related to:



\- Multi-Agent Systems.

\- Artificial Intelligence.

\- Rule-Based Systems.

\- Forward Chaining.

\- Knowledge Representation.

\- Decision Coordination.

\- Conflict Resolution.

\- Software Testing.

\- Flask Web Applications.



\## Project Scope



This application is intended for academic learning and demonstration. All sensor conditions, devices, automation decisions, and security events are simulated in software.



It should not be used as a replacement for real security systems or physical smart home controllers.



\## Author



\*\*Anzal Azam Shaikh\*\*



GitHub: https://github.com/shaikhanzalazam112



\---



\*Developed as an academic Multi-Agent Smart Home Automation project.\*



