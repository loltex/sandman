import logging

import pywintypes
import winerror

from src.async_pipe import AsyncNamedPipe
from src.play_handlers import (
    list_sounds,
    play_last_sound,
    play_next_sound,
    play_random_sound,
    play_sound,
    stop_sound,
)
from src.rec_handlers import start_recording, stop_recording

logger = logging.getLogger(__name__)

PIPE_NAME = r"\\.\pipe\Sandman"


async def pipe_server():
    pipe = AsyncNamedPipe(PIPE_NAME)
    logger.info('Pipe server "Sandman" started.')

    try:
        while True:
            logger.info("Waiting for client...")
            await pipe.connect()
            logger.info("Client connected.")
            try:
                await _serve_client(pipe)
            finally:
                pipe.disconnect()
    finally:
        # There is deliberately no `except CancelledError`. Cancellation passes
        # through, and `finally` cleans up on the way out. Awaiting here is fine:
        # cancel() raises CancelledError once, it does not forbid later awaits.
        logger.info("Closing pipe server.")
        try:
            await stop_recording()  # Saves what has been recorded so far.
        finally:
            pipe.close()


async def _serve_client(pipe):
    try:
        while True:
            request = await pipe.read()
            reply = await _handle_request(request)

            await pipe.write(reply.encode("utf-8"))
    except pywintypes.error as err:
        if err.winerror in (winerror.ERROR_BROKEN_PIPE, winerror.ERROR_NO_DATA):
            logger.info("Client disconnected.")
        else:
            logger.error(f"Pipe error, dropping client: {err}")


async def _handle_request(request):
    try:
        return await dispatch_command(request.decode("utf-8")) or ""
    except Exception:
        logger.exception(f"Command failed: {request}")
        return "Internal server error"


async def dispatch_command(command):
    title, *argv = command.split() or [""]

    match title:
        case "listSounds":
            return list_sounds()
        case "playSound":
            return await play_sound(argv)
        case "playRandomSound":
            await play_random_sound()
        case "playLastSound":
            await play_last_sound()
        case "playNextSound":
            await play_next_sound()
        case "stopSound":
            stop_sound()
        case "startRecording":
            return await start_recording(argv)
        case "stopRecording":
            await stop_recording()
