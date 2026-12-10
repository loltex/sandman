import logging
import random
from datetime import datetime
from pathlib import Path

import pywintypes
import sounddevice as sd
import soundfile as sf
import win32file
import win32pipe

logger = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)

FLAG_STOP_RECORDING = False
USUAL_SAMPLERATE = 48000
previous_sound = None

def _setup():
    SOUNDS_FOLDER = Path("sounds")

    if not SOUNDS_FOLDER.exists():
        logger.info("Default sounds folder not found. Creating a new one.")
        SOUNDS_FOLDER.mkdir()
        SOUNDS = {}
    else:
        SOUNDS = {i: sound for i, sound in enumerate(SOUNDS_FOLDER.iterdir())}
        if not SOUNDS:
            logger.info("No sounds found.")

    logger.info("Loaded sounds directory.")
    return SOUNDS_FOLDER, SOUNDS


def listSounds():
    _, SOUNDS = _setup()
    SOUNDS_copy = {i: str(sound).strip("sounds\\") for i, sound in SOUNDS.items()}  # noqa: B005
    return repr(SOUNDS_copy)


def playSound(sound_index):
    global previous_sound

    _, SOUNDS = _setup()
    sound_to_play = SOUNDS[sound_index]
    try:
        data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
    except (OSError, RuntimeError, ValueError) as err:
        logger.error(f"Couldn't load audio file: {err}")
        return

    sd.play(data, samplerate)

    previous_sound = sound_to_play

def playRandomSound():
    global previous_sound

    _, SOUNDS = _setup()
    sound_to_play = random.choice(SOUNDS)
    try:
        data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
    except (OSError, RuntimeError, ValueError) as err:
        logger.error(f"Couldn't load audio file: {err}")
        return

    sd.play(data, samplerate)

    previous_sound = sound_to_play

def playPreviousSound():
    if previous_sound:
        sound_to_play = previous_sound
        try:
            data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
        except (OSError, RuntimeError, ValueError) as err:
            logger.error(f"Couldn't load audio file: {err}")
            return

        sd.play(data, samplerate)

def playNextSound():
    global previous_sound

    _, SOUNDS = _setup()

    if previous_sound:
        index_to_play = next(key for key, value in SOUNDS.items() if value == previous_sound) + 1
        if index_to_play not in range(min(SOUNDS.keys()), max(SOUNDS.keys()) + 1):
            index_to_play = 0
    else:
        index_to_play = 0

    sound_to_play = SOUNDS[index_to_play]
    try:
        data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
    except (OSError, RuntimeError, ValueError) as err:
        logger.error(f"Couldn't load audio file: {err}")
        return

    sd.play(data, samplerate)

    previous_sound = sound_to_play

def startRecording(seconds):
    # FIX: i can't think of a way to save rec in async run
    # 1. if we wait for required seconds, then it's almost like sync rec
    # 2. if we interrupt, then we can save on interrupt, but need a lot of safety checks
    # -  need some global buffer to track i guess?
    # -  but how do i both save on time-termination(1) and not block my thread (2)?

    SOUND_FOLDER, _ = _setup()

    rec = sd.rec(seconds * USUAL_SAMPLERATE, samplerate=USUAL_SAMPLERATE, channels=2)
    sd.wait()

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    sf.write(f"{SOUND_FOLDER}\\{timestamp}.mp3", data=rec, samplerate=USUAL_SAMPLERATE)
    logger.info("Saved an audio from recording.")

def stopSound():
    sd.stop()

def stopRecording():
    sd.stop()

def dispatchCommand(command):
    command = command.strip().split(" ")

    if command[0] == "listSounds":
        return listSounds()
    elif command[0] == "playSound":
        if len(command) != 2:
            logger.error(f"Expected 2 arguments, received {len(command)}")
            return

        try:
            sound_index = int(command[1])
            playSound(sound_index)
        except ValueError:
            logger.error("Invalid index integer literal")
    elif command[0] == "playRandomSound":
        playRandomSound()
    elif command[0] == "playPreviousSound":
        playPreviousSound()
    elif command[0] == "playNextSound":
        playNextSound()
    elif command[0] == "startRecording":
        if len(command) != 2:
            logger.error(f"Expected 2 arguments, received {len(command)}")
            return

        try:
            seconds = int(command[1])
            startRecording(seconds)
        except ValueError:
            logger.error("Invalid index integer literal")
        except IndexError:
            logger.error(f"What??? {command}")
    elif command[0] == "stopSound" or command[0] == "stopRecording":
        sd.stop()


def pipeServer():
    pipe = win32pipe.CreateNamedPipe(
        r"\\.\pipe\Sandman", # pipeName
        win32pipe.PIPE_ACCESS_DUPLEX, # openMode
        win32pipe.PIPE_TYPE_MESSAGE | win32pipe.PIPE_READMODE_MESSAGE | win32pipe.PIPE_WAIT, # pipeMode
        1, # nMaxInstances
        65536, # nOutBufferSize
        65536, # nInBufferSize
        0, # nDefaultTimeOut
        None # sa (security attributes)  # pyright: ignore[reportArgumentType]
    )
    logger.info("Pipe server \"Sandman\" started.")
    try:
        logger.info("Pipe server waiting for client...")

        while True:
            win32pipe.ConnectNamedPipe(pipe, None)
            logger.info("Pipe server client connected.")

            try:
                while True:
                    err, data = win32file.ReadFile(pipe, 64*1024)
                    command = data.decode("utf-8")  # pyright: ignore[reportAttributeAccessIssue]

                    resp_to_client = dispatchCommand(command)
                    if resp_to_client:
                        win32file.WriteFile(pipe, resp_to_client.encode("utf-8"))
                    else:
                        win32file.WriteFile(pipe, b"")

            except pywintypes.error as err:
                if err.args[0] == 109: # ERROR_BROKEN_PIPE: client disconnected
                    logger.info("Pipe server client disconnected.")
            except KeyboardInterrupt:
                logger.info("Closing pipe server.")
            finally:
                win32pipe.DisconnectNamedPipe(pipe)

    finally:
        logger.info("Closing pipe server.")
        win32file.CloseHandle(pipe)
