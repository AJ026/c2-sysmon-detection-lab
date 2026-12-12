# Detection: Hidden Command Execution (T1059)

## Behavior
The C2 agent uses the C standard library function `_popen()` to execute operating system commands. Windows spwans a hidden `conhost.exe` to handle the console output.

## Sysmon Telemetry
- **Event ID**: 1 (Process Create)
- **Target**: `conhost.exe`
- **Key Fields**:
  - `ParentImage`: `C:\Users\win10\Desktop\agent.exe`
  - `ParentCommandLine` : `"C:\Users\win10\Desktop\agent.exe"`

## Why this is a threat
Legitimate `conhost.exe` processes are usually spawned by `explorer.exe` or standard comm and shells. A custom binary in a user directory spawning a console host indicates an application is running hidden commands behind the scenes.

## Detection Rule (Concept)
Alert on Sysmon Event ID 1 where Image ends with `conhost.exe` or `cmd.exe` AND ParentImage is NOT in standard directories (`System32`, `Program Files`, `explorer.exe`).

# Detection: Encrypted C2 Traffic (T1071.001)

## Behavior
The C2 agent uses AES-256-GCM encryption and Base64 encoding for all HTTP POST payloads to evade network signature detection. The traffic masquerades as standard HTTP text.

## Network Telemetry (Wireshark)
- **Protocol**: HTTP
- **Content-Type**: text/plain
- **Payload**: A high-entropy Base64 string (e.g., `St0zt2p5Y74cn...`)

## Why this defeats basic defenders
Signature-based IDS (like Snort or Suricata) look for plaintext keywords like `whoami`, `cmd.exe`, or `password`. Because the payload is encrypted, the IDS sees random text and cannot match it to a malicious signature.

## How to Defend Against It (Network Heuristics)
Defenders must look at **metadata** rather than the payload:
1. **User-Agent**: `Agent/1.0` is highly suspicious. Standard browsers use Mozilla/Chrome/Safari strings.
2. **Port**: Port 5000 is non-standard for web traffic (which is usually 80/443/8080).
3. **Beacon Size**: The check-in is exactly 88 bytes every time (until a task is run). Automated, machine-like consistency is a red flag.
4. **Jitter Detection**: Even with jitter, connections happen frequently from a non-browser process.

# Detection: Encrypted C2 Traffic (T1071.001)

## Behavior
The C2 agent uses AES-256-GCM encryption and Base64 encoding for all HTTP POST payloads to evade network signature detection. The traffic masquerades as standard HTTP text.

## Network Telemetry (Wireshark)
- **Protocol**: HTTP
- **Content-Type**: text/plain
- **Payload**: A high-entropy Base64 string (e.g., `St0zt2p5Y74cn...`)

## Why this defeats basic defenders
Signature-based IDS (like Snort or Suricata) look for plaintext keywords like `whoami`, `cmd.exe`, or `password`. Because the payload is encrypted, the IDS sees random text and cannot match it to a malicious signature.

## How to Defend Against It (Network Heuristics)
Defenders must look at **metadata** rather than the payload:
1. **User-Agent**: `Agent/1.0` is highly suspicious. Standard browsers use Mozilla/Chrome/Safari strings.
2. **Port**: Port 5000 is non-standard for web traffic (which is usually 80/443/8080).
3. **Beacon Size**: The check-in is exactly 88 bytes every time (until a task is run). Automated, machine-like consistency is a red flag.
4. **Jitter Detection**: Even with jitter, connections happen frequently from a non-browser process.
