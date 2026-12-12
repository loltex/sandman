import asyncio
import logging
import os
import random
from datetime import datetime
from pathlib import Path

import numpy as np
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

last_sound = None


def _setup():
    SOUNDS_FOLDER = Path("sounds")

    if not SOUNDS_FOLDER.exists():
        logger.info("Default sounds folder not found. Creating a new one.")
        SOUNDS_FOLDER.mkdir()
        SOUNDS = {}
    else:
        SOUNDS = [sound for sound in SOUNDS_FOLDER.iterdir()]
        if not SOUNDS:
            logger.info("No sounds found.")

    logger.info("Loaded sounds directory.")
    return SOUNDS_FOLDER, SOUNDS


def listSounds():
    _, SOUNDS = _setup()
    SOUNDS_copy = [sound.name for sound in SOUNDS]
    return repr(SOUNDS_copy)


def playSound(argv):
    global last_sound
    _, SOUNDS = _setup()
    if not SOUNDS:
        return

    if len(argv) != 2:

        return f"Expected 2 arguments, received {len(argv)}"
    try:
        sound_index = int(argv[1])
        if not (0 <= sound_index < len(SOUNDS)):
            raise IndexError
    except ValueError:
        return "Invalid index literal"
    except IndexError:
        return "Index out of bounds"

    sound_to_play = SOUNDS[sound_index]
    try:
        data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
    except (OSError, RuntimeError, ValueError) as err:
        logger.error(f"Couldn't load audio file: {err}")
        return

    sd.play(data, samplerate)

    last_sound = sound_to_play


def playRandomSound():
    global last_sound

    _, SOUNDS = _setup()
    if SOUNDS:
        sound_to_play = random.choice(SOUNDS)
        try:
            data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
        except (OSError, RuntimeError, ValueError) as err:
            logger.error(f"Couldn't load audio file: {err}")
            return

        sd.play(data, samplerate)

        last_sound = sound_to_play


def playLastSound():
    if last_sound:
        sound_to_play = last_sound
        try:
            data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
        except (OSError, RuntimeError, ValueError) as err:
            logger.error(f"Couldn't load audio file: {err}")
            return

        sd.play(data, samplerate)


def playNextSound():
    global last_sound

    _, SOUNDS = _setup()
    if SOUNDS:
        if last_sound:
            index_to_play = (
                next(i for i in range(len(SOUNDS)) if SOUNDS[i] == last_sound) + 1
            )
            if index_to_play not in range(len(SOUNDS)):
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

        last_sound = sound_to_play


async def recordBuffer(buffer):
    loop = asyncio.get_event_loop()
    event = asyncio.Event()
    idx = 0

    def callback(indata, frame_count, time_info, status):
        nonlocal idx
        if status:
            logger.info(f"Recording status: {status}")
        remainder = len(buffer) - idx
        if remainder == 0 or FLAG_STOP_RECORDING:
            loop.call_soon_threadsafe(event.set)
            raise sd.CallbackStop
        indata = indata[:remainder]
        buffer[idx:idx + len(indata)] = indata
        idx += len(indata)

    stream = sd.InputStream(callback=callback, dtype=buffer.dtype, channels=buffer.shape[1])
    with stream:
        await event.wait()

async def startRecording(argv):
    global FLAG_STOP_RECORDING
    FLAG_STOP_RECORDING = False
    # FIX: i can't think of a way to save rec in async run
    # 1. if we wait for required seconds, then it's almost like sync rec
    # 2. if we interrupt, then we can save on interrupt, but need a lot of safety checks
    # -  need some global buffer to track i guess?
    # -  but how do i both save on time-termination(1) and not block my thread (2)?
    #
    if len(argv) != 2:
        return f"Expected 2 arguments, received {len(argv)}"

    try:
        seconds = int(argv[1])
    except ValueError:
        return "Invalid index integer literal"

    SOUND_FOLDER, _ = _setup()

#     rec = sd.rec(seconds * USUAL_SAMPLERATE, samplerate=USUAL_SAMPLERATE, channels=2)
#     sd.wait()
    rec = np.empty((seconds * USUAL_SAMPLERATE, 2), dtype="float32")
    logger.info("Began recording buffer...")
    await recordBuffer(rec)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    sf.write(f"{SOUND_FOLDER}\\{os.getenv('username')}_{timestamp}.wav", data=rec, samplerate=USUAL_SAMPLERATE)
    logger.info("Saved an audio from recording.")

def stopSound():
    sd.stop()


def stopRecording():
    global FLAG_STOP_RECORDING
    FLAG_STOP_RECORDING = True


async def dispatchCommand(command):
    command = command.strip().split()
    if not command:
        return

    if command[0] == "listSounds":
        return listSounds()
    elif command[0] == "playSound":
        return playSound(command)
    elif command[0] == "playRandomSound":
        playRandomSound()
    elif command[0] == "playLastSound":
        playLastSound()
    elif command[0] == "playNextSound":
        playNextSound()
    elif command[0] == "startRecording":
        await startRecording(command)
    elif command[0] == "stopSound":
        stopSound()
    elif command[0] == "stopRecording":
        stopRecording()

def _create_pipe():
    return win32pipe.CreateNamedPipe(
        r"\\.\pipe\Sandman",  # pipeName
        win32pipe.PIPE_ACCESS_DUPLEX,  # openMode
        win32pipe.PIPE_TYPE_MESSAGE
        | win32pipe.PIPE_READMODE_MESSAGE
        | win32pipe.PIPE_WAIT,  # pipeMode
        1,  # nMaxInstances
        65536,  # nOutBufferSize
        65536,  # nInBufferSize
        0,  # nDefaultTimeOut
        None,  # sa (security attributes)  # pyright: ignore[reportArgumentType]
    )

def _connect_pipe(pipe):
    try:
        win32pipe.ConnectNamedPipe(pipe, None)
    except pywintypes.error as err:
        if err.winerror != 535: # ERROR_PIPE_CONNECTED
            raise

async def _pipe_call(function, *args):
    return await asyncio.to_thread(function, *args)


async def pipeServer():
    pipe = await _pipe_call(_create_pipe)
    logger.info('Pipe server "Sandman" started.')

    try:
        while True:
            logger.info("Pipe server waiting for client...")
            await _pipe_call(_connect_pipe)
            logger.info("Pipe server client connected.")

            try:
                while True:
                    _, data = await _pipe_call(win32file.ReadFile, pipe, 64 * 1024)
                    command = data.decode("utf-8").strip()  # pyright: ignore[reportAttributeAccessIssue]

                    resp_to_client = await dispatchCommand(command)
                    if resp_to_client:
                        await _pipe_call(win32file.WriteFile, pipe, resp_to_client.encode("utf-8"))
                    else:
                        await _pipe_call(win32file.WriteFile, pipe, b"")

            except pywintypes.error as err:
                if err.args[0] == 109:  # ERROR_BROKEN_PIPE: client disconnected
                    logger.info("Pipe server client disconnected.")
            except KeyboardInterrupt:
                logger.info("Closing pipe server.")
            finally:
                win32pipe.DisconnectNamedPipe(pipe)

    finally:
        logger.info("Closing pipe server.")
        win32file.CloseHandle(pipe)
