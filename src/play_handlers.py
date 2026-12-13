import asyncio
import logging
import random
from pathlib import Path

import sounddevice as sd
import soundfile as sf

logger = logging.getLogger(__name__)

SOUNDS_FOLDER = Path("sounds")

_last_sound = None


def _load_sounds():
    if not SOUNDS_FOLDER.exists():
        logger.info("Default sounds folder not found. Creating a new one.")
        SOUNDS_FOLDER.mkdir()

    sounds = list(SOUNDS_FOLDER.iterdir())
    if not sounds:
        logger.info("No sounds found.")
    return sounds


def list_sounds():
    return repr([sound.name for sound in _load_sounds()])


async def _play(sound):
    global _last_sound

    try:
        data, samplerate = await asyncio.to_thread(
            sf.read, sound, dtype="float32", always_2d=True
        )
    except (OSError, RuntimeError, ValueError) as err:
        logger.error("Couldn't load audio file: %s", err)
        return

    sd.play(data, samplerate)
    _last_sound = sound


async def play_sound(argv):
    """Play sound with a given index"""
    sounds = _load_sounds()
    if not sounds:
        return None

    if len(argv) != 1:
        return f"Expected 1 argument, received {len(argv)}"
    try:
        index = int(argv[0])
    except ValueError:
        return "Invalid index literal"
    if not 0 <= index < len(sounds):
        return "Index out of bounds"

    await _play(sounds[index])
    return None


async def play_random_sound():
    sounds = _load_sounds()
    if sounds:
        await _play(random.choice(sounds))


async def play_last_sound():
    if _last_sound:
        await _play(_last_sound)


async def play_next_sound():
    sounds = _load_sounds()
    if not sounds:
        return

    # Module divide by len(sounds) to wrap index around the edge of the list.
    if _last_sound in sounds:
        index = (sounds.index(_last_sound) + 1) % len(sounds)
    else:
        index = 0
    await _play(sounds[index])


def stop_sound():
    sd.stop()
