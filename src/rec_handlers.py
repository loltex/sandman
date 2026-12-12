import logging
import os
from datetime import datetime

import sounddevice as sd
import soundfile as sf

from src.play_handlers import SOUNDS_FOLDER

logger = logging.getLogger(__name__)
logging.basicConfig(
    format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
)


RECORDING_SAMPLERATE = 48000


def start_recording(argv):
    if len(argv) != 2:
        return f"Expected 2 arguments, received {len(argv)}"

    try:
        seconds = int(argv[1])
    except ValueError:
        return "Invalid index integer literal"

    rec = sd.rec(
        seconds * RECORDING_SAMPLERATE, samplerate=RECORDING_SAMPLERATE, channels=2
    )
    sd.wait()

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    sf.write(
        f"{SOUNDS_FOLDER}\\{os.getenv('username')}_{timestamp}.wav",
        data=rec,
        samplerate=RECORDING_SAMPLERATE,
    )
    logger.info("Saved an audio from recording.")
