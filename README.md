# Sandman - prototype copy of Soundpad's remote control interface
Named after "Sandman" ("Soundman") from JJBA SBR. Project intended to replace Soundpad's broken remote control interface.
Sounds are loaded from internal "sounds/" folder upon startup.

# Installation
---
## Requirements (so far):
- PySide6==6.12.1
- sounddevice==0.5.6
- soundfile==0.14.0

## Usage:
1. ``python main.py``

- To run a test running loop: ``python opt/repl.py``
- To run a built-in pipe CLI client: ``python opt/pipe_client.py``
