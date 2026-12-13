# Sandman - prototype copy of Soundpad's remote control
Named after "Sandman" ("Soundman") from JJBA SBR. Project intended to replace Soundpad's broken remote control (uncallable functions).
Sounds are loaded from internal "sounds/" folder upon startup.

# Installation
## Requirements:
- pywin32==312
- sounddevice==0.5.6
- soundfile==0.14.0
... and their dependencies.

## Bootstrap
``python -m venv .venv``
``pip install -r requirements.txt``

## Usage:
1. ``python main.py``

- To run a test running loop: ``python opt/repl.py``
- To run a built-in pipe CLI client: ``python opt/pipe_client.py``

# Skills acquired
- Discovered 'sounddevice' and 'soundfile' libraries
- Handling concurrent datastreams
- Working with Windows Pipes (Interprocess Communication)
- Working with Asyncio (coroutines, tasks, threads)
- Working with Windows Overlapped I/O
