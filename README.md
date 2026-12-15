# Modular Red Team C2 Framework & Sysmon Detection Lab

> **⚠️ DISCLAIMER**: This project was built strictly for educational purposes in an isolated, host-only VirtualBox lab environment. It is intended to demonstrate Command & Control (C2) mechanics and how to detect them using Sysmon. Do not use this against any system you do not own or have explicit permission to test.

## 🔗 Live Interactive Demo
[Open the C2 Dashboard Demo](https://c2-sysmon-detection-lab.onrender.com)

> *The public demo runs in simulated mode with mock agents and tasks. Real agent check-in endpoints are disabled (`403`) for safety.*

## Project Overview
This project consists of a web-managed C2 server, a stealthy Windows agent written in C, and a comprehensive detection engineering document mapping the attack lifecycle to Sysmon Event IDs.

### Components
- **`/server`**: Python Flask C2 server with SQLite backend. Handles encrypted check-ins, task queuing, and result exfiltration.
- **`/agent/agent.c`**: C-based Windows agent using WinHTTP and Windows CNG (bcrypt) for AES-256-GCM encrypted communications and jitter.
- **`/injector/inject.c`**: C-based tool demonstrating `CreateRemoteThread` Process Injection into `explorer.exe`.
- **`detections.md` contains the file documenting how Sysmon catches this specific C2 framework.

## Lab Setup
- **Attacker/C2**: Kali Linux (Host-Only IP: 192.168.56.103)
- **Victim/Target**: Windows 10 VM (Host-Only IP: 192.168.56.104)
- **Telemetry**: Sysmon v15.22+ with custom XML config.

## How to Run (Lab Only)
1. Start the Flask server on Kali: `python3 app.py`
2. Compile the agent on Windows: `gcc agent.c/agent.c -o agent.exe -lwinhttp -lbcrypt`
3. Run `agent.exe` on Windows.
4. Compile the injector on Windows: `gcc injector/inject.c -o inject.exe`
5. Run `inject.exe` on Windows
6. Insert tasks via SQLite: `sqlite3 c2.db "INSERT INTO tasks (agent_id, command) VALUES ('agent-001', 'whoami');"`

## Visual Evidence & Screenshots

### 1. Agent Execution (Sysmon Event ID 1)
*Agent launched from the Desktop, visible in the process tree.*
![Agent Execution](screenshots/sysmon_event1_agent_parent.png)

### 2. Hidden Command Execution (Sysmon Event ID 1)
*Parent-child anomaly: `agent.exe` spawns `conhost.exe` for hidden command execution.*
![Hidden Command Execution](screenshots/sysmon_event1_conhost.png)

### 3. Encrypted C2 Traffic (Wireshark)
*AES-256-GCM encrypted payload sent via HTTP POST; only Base64 ciphertext is visible on the wire.*
![Encrypted C2 Traffic](screenshots/wireshark_encrypted_checkin.png)

### 4. ProcessAccess on explorer.exe (Sysmon Event ID 10)
*`inject.exe` requests `PROCESS_ALL_ACCESS` (`0x1FFFFF`) on `explorer.exe`.*
![Process Access](screenshots/sysmon_event10_inject_access.png)

### 5. CreateRemoteThread Injection (Sysmon Event ID 8)
*The smoking gun: `inject.exe` creates a remote thread in `explorer.exe` to run shellcode.*
![CreateRemoteThread](screenshots/sysmon_event8_remote_thread.png)

## Detection Engineering
See `detections.md` for a full breakdown of:
- Event ID 1: Hidden Command Execution (`cmd.exe` spawned by `agent.exe`)
- Event ID 3: C2 Network Beaconing (Jitter analysis)
- Event ID 8: CreateRemoteThread (Process Injection)
- Event ID 10: ProcessAccess (PROCESS_ALL_ACCESS on `explorer.exe`)
