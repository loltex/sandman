# Sandman

A small soundboard server for Windows, controlled over a named pipe. It is a prototype
replacement for Soundpad's remote control, which has functions that can't be called.

Named after Sandman ("Soundman") from *JoJo's Bizarre Adventure: Steel Ball Run*.

## Setup

Requires Windows and Python 3.12+.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Usage

Put audio files in `sounds/`, then start the server from the repo root:

```powershell
python main.py
```

In a second terminal with the venv activated, start the CLI client:

```powershell
python opt/pipe_client.py
```

```
> listSounds
['badumtss.mp3', 'cue.mp3', 'firework.mp3', 'scream.mp3', 'white_noise.mp3']
> playSound 0
```

## Commands

| Command | Action |
| --- | --- |
| `listSounds` | List the files in `sounds/` |
| `playSound <index>` | Play a sound by its position in the list, from 0 |
| `playRandomSound` | Play a random sound |
| `playLastSound` | Replay the last sound |
| `playNextSound` | Play the next sound, wrapping at the end |
| `stopSound` | Stop playback |
| `startRecording <seconds>` | Record the default input device for up to this long |
| `stopRecording` | Stop recording early and save |

Recordings are saved to `sounds/` as WAV files, so they can be played like any other sound.

## Writing your own client

Connect to `\\.\pipe\Sandman` and send each command as one UTF-8 message.
Every command gets one reply, which is empty if there is nothing to report.
Only one client can be connected at a time.

## What I learned

- Playing and recording audio with `sounddevice` and `soundfile`
- Handling concurrent data streams
- Interprocess communication with Windows named pipes
- asyncio: coroutines, tasks and threads
- Windows overlapped I/O
