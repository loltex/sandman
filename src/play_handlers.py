import logging
import random
from pathlib import Path

import sounddevice as sd
import soundfile as sf

logger = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)


SOUNDS_FOLDER = Path("sounds")

last_sound = None


def _setup():
    if not SOUNDS_FOLDER.exists():
        logger.info("Default sounds folder not found. Creating a new one.")
        SOUNDS_FOLDER.mkdir()
        SOUNDS = []
    else:
        SOUNDS = [sound for sound in SOUNDS_FOLDER.iterdir()]
        if not SOUNDS:
            logger.info("No sounds found.")

    logger.info("Loaded sounds directory.")
    return SOUNDS


def list_sounds():
    SOUNDS = _setup()
    return repr([sound.name for sound in SOUNDS])


def _play(sound_to_play):
    global last_sound

    try:
        data, samplerate = sf.read(sound_to_play, dtype="float32", always_2d=True)
    except (OSError, RuntimeError, ValueError) as err:
        logger.error(f"Couldn't load audio file: {err}")
        return

    sd.play(data, samplerate)

    last_sound = sound_to_play


def play_sound(argv):
    SOUNDS = _setup()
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

    _play(SOUNDS[sound_index])


def play_random_sound():
    SOUNDS = _setup()
    if SOUNDS:
        _play(random.choice(SOUNDS))


def play_last_sound():
    if last_sound:
        _play(last_sound)


def play_next_sound():
    SOUNDS = _setup()
    if not SOUNDS:
        return

    if last_sound:
        index_to_play = (
            next(i for i in range(len(SOUNDS)) if SOUNDS[i] == last_sound) + 1
        )
        if index_to_play not in range(len(SOUNDS)):
            index_to_play = 0
    else:
        index_to_play = 0

    _play(SOUNDS[index_to_play])
