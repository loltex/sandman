import asyncio
import logging

from src.pipe_handlers import pipe_server

logger = logging.getLogger(__name__)


def main():
    # Configure logging once, in the entry point. Only the first basicConfig()
    # call has any effect, so repeating it in every module is misleading.
    # Modules just call getLogger(__name__) and inherit this setup.
    logging.basicConfig(
        format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO
    )

    try:
        # asyncio.run() creates the event loop, runs pipe_server() and cleans up.
        # Call it once, at the outermost level of the program.
        asyncio.run(pipe_server())
    except KeyboardInterrupt:
        # On Ctrl+C, asyncio.run() does NOT raise KeyboardInterrupt inside our
        # coroutines. It cancels the main task, so the `await` we are paused on
        # raises asyncio.CancelledError and the `finally` blocks run. Once the
        # task has ended, asyncio.run() raises KeyboardInterrupt here.
        logger.info("Server stopped by Ctrl+C.")


# The guard means importing this file does not start a server.
if __name__ == "__main__":
    main()
