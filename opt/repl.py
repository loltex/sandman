#!/usr/bin/env python3

import logging
from pathlib import Path

import sounddevice as sd
import soundfile as sf

logger = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)

SOUNDS_FOLDER = Path("sounds")
SOUNDS = {}

def preload():
    global SOUNDS

    if not SOUNDS_FOLDER.exists():
        logger.info("Default sounds folder not found. Creating a new one.")
        SOUNDS_FOLDER.mkdir()

    SOUNDS = {i: sound for i, sound in enumerate(SOUNDS_FOLDER.iterdir())}
    if not SOUNDS:
        logger.info("No sounds found.")

    logger.info("Successfully preloaded sounds directory.")

def repl_loop():
    while True:
        prompt = input("> ").strip().split(' ')

        if prompt[0] == "l":
            if len(prompt) != 1:
                logger.error("Wrong syntax")
                continue
            for key, value in SOUNDS.items():
                print(f"{key}. {str(value).strip("sounds\\")}")  # noqa: B005
        elif prompt[0] in ("p", "play"):
            if len(prompt) != 2:
                logger.error(f"Expected 2 argument, received {len(prompt)}")
                continue
            try:
                sound_index = int(prompt[1]) # raises ValueError upon wrong int
                if sound_index not in range(min(SOUNDS.keys()), max(SOUNDS.keys()) + 1):
                    raise IndexError
            except ValueError:
                logger.error("Invalid integer index")
                continue
            except IndexError:
                logger.error(f"Index out of bounds: {min(SOUNDS.keys())}..{max(SOUNDS.keys())}")
                continue

            sound_to_play = SOUNDS[sound_index]
            try:
                data, samplerate = sf.read(
                    sound_to_play, dtype="float32", always_2d=True
                )
            except (OSError, RuntimeError, ValueError) as err:
                logger.error(f"Couldn't load audio file: {err}")
                return

            sd.play(data, samplerate)
            sd.wait()

def repl():
    preload()
    repl_loop()


if __name__ == "__main__":
    repl()
