import logging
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
    _, SOUNDS = _setup()
    sound_to_play = SOUNDS[sound_index]
    try:
        data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
    except (OSError, RuntimeError, ValueError) as err:
        logger.error(f"Couldn't load audio file: {err}")
        return

    sd.play(data, samplerate)
    sd.wait()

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
            return
        except ValueError:
            logger.error("Invalid index integer literal")
            return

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
