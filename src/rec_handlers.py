"""Recording the microphone in the background.

The audio arrives on a thread that belongs to PortAudio, not to asyncio:

    PortAudio thread                          Event loop thread
    ----------------                          -----------------
    on_audio()  collects chunks
    on_finished() --call_soon_threadsafe-->   done.set()
                                              _save_when_done()

We open our own InputStream instead of using sd.rec(), because sd.rec() and
sd.play() share one global stream: playing a sound would end the recording.
"""

import asyncio
import logging
import os
from datetime import datetime

import numpy as np
import sounddevice as sd
import soundfile as sf

from src.play_handlers import SOUNDS_FOLDER

logger = logging.getLogger(__name__)

RECORDING_SAMPLERATE = 48000
RECORDING_CHANNELS = 2

# The running recording task
_task = None
_done = None


async def start_recording(argv):
    """Start recording for argv[0] seconds; return an error text if invalid."""
    global _task, _done

    if len(argv) != 1:
        return f"Expected 1 argument, received {len(argv)}"
    try:
        seconds = int(argv[0])
    except ValueError:
        return "Invalid number of seconds"
    if seconds <= 0:
        return "Number of seconds must be positive"
    if _task and not _task.done():
        return "A recording is already in progress"

    loop = asyncio.get_running_loop()
    done = asyncio.Event()
    chunks = []
    frames_left = seconds * RECORDING_SAMPLERATE

    # 'on_audio' and 'on_finished' run on PortAudio's thread. They are closures: they use
    # the local variables above, so each recording has its own separate state.
    def on_audio(indata, _frames, _time, status):
        nonlocal frames_left
        if status:
            logger.warning(f"Recording problem: {status}")

        # .copy() is essential: PortAudio reuses indata's memory afterwards.
        chunk = indata[:frames_left].copy()
        chunks.append(chunk)
        frames_left -= len(chunk)
        if frames_left <= 0:
            raise sd.CallbackStop  # sounddevice's way of ending a stream.

    def on_finished():
        # asyncio objects are NOT thread-safe. Calling done.set() directly from
        # this thread might not even wake the loop. call_soon_threadsafe() is the
        # way to hand work from a foreign thread to the loop.
        loop.call_soon_threadsafe(done.set)

    try:
        stream = sd.InputStream(
            samplerate=RECORDING_SAMPLERATE,
            channels=RECORDING_CHANNELS,
            callback=on_audio,
            finished_callback=on_finished,
        )
        stream.start()
    except sd.PortAudioError as err:
        logger.error(f"Couldn't start recording: {err}")
        return "Couldn't open the recording device"

    _done = done
    # await coro means "run it and wait for it".
    # create_task(coro) means "run it alongside me", which lets us reply while recording continues.
    _task = asyncio.create_task(_save_when_done(stream, done, chunks))
    logger.info(f"Recording for up to {seconds} s.")
    return None


async def stop_recording():
    """End the current recording early and wait until it is saved."""
    if _task is None or _task.done():
        return
    _done.set()  # pyright: ignore[reportOptionalMemberAccess]
    # If WE are cancelled while awaiting a task, that task is cancelled too.
    # shield() prevents this, so Ctrl+C at this moment cannot lose the file.
    await asyncio.shield(_task)


async def _save_when_done(stream, done, chunks):
    # Two things can set `done`: the time running out (on_finished) or the user
    # (stop_recording). This code does not need to know which.
    try:
        await done.wait()
    finally:
        stream.close()  # After this, on_audio no longer runs.

    if not chunks:
        logger.warning("Nothing was recorded.")
        return

    # An exception in a background task has no caller to reach, so handle it here.
    try:
        path = await asyncio.to_thread(_write_wav, chunks)
    except (OSError, RuntimeError) as err:
        logger.error(f"Couldn't save recording: {err}")
    else:
        logger.info(f"Saved recording to {path}")


def _write_wav(chunks):
    """Write the chunks to a new file and return its path (blocking)."""
    # Grouping the blocking steps in a plain function means one trip to a worker
    # thread, and a function that can be tested without asyncio.
    SOUNDS_FOLDER.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    path = SOUNDS_FOLDER / f"{os.getenv('username')}_{timestamp}.wav"
    sf.write(path, np.concatenate(chunks), RECORDING_SAMPLERATE)
    return path
