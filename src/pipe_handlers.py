import logging

import pywintypes
import win32file
import win32pipe

from src.play_handlers import *
from src.rec_handlers import *

logger = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)


def pipe_dispatch_command(command):
    command = command.strip().split()
    if not command:
        return

    title, *argv = command
    if title == "listSounds":
        return list_sounds()
    elif title == "playSound":
        return play_sound(argv)
    elif title == "playRandomSound":
        play_random_sound()
    elif title == "playLastSound":
        play_last_sound()
    elif title == "playNextSound":
        play_next_sound()
    elif title == "startRecording":
        return start_recording(argv)
    elif title == "stopSound" or command[0] == "stopRecording":
        sd.stop()


def pipe_server():
    pipe = win32pipe.CreateNamedPipe(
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
    logger.info('Pipe server "Sandman" started.')
    try:
        logger.info("Pipe server waiting for client...")

        while True:
            win32pipe.ConnectNamedPipe(pipe, None)
            logger.info("Pipe server client connected.")

            try:
                while True:
                    _, data = win32file.ReadFile(pipe, 64 * 1024)
                    command = data.decode("utf-8")  # pyright: ignore[reportAttributeAccessIssue]

                    resp_to_client = pipe_dispatch_command(command)
                    if resp_to_client:
                        win32file.WriteFile(pipe, resp_to_client.encode("utf-8"))
                    else:
                        win32file.WriteFile(pipe, b"")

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
