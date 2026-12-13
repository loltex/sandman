"""
THE SOLUTION: OVERLAPPED I/O
----------------------------
"Overlapped" is Windows' name for asynchronous I/O. With FILE_FLAG_OVERLAPPED:

    1. START   ReadFile() returns at once, typically with "I/O pending".
    2. WAIT    Windows signals an event object when the operation is done.
    3. COLLECT GetOverlappedResult() gives the byte count, or raises the error.

We still use a thread for step 2, because waiting on an event blocks too. The
difference is that this wait can be ended: CancelIo() aborts the operation,
Windows signals the event, and the thread returns. That makes cancellation work.
"""

import asyncio

import pywintypes
import win32event
import win32file
import win32pipe
import winerror

BUFFER_SIZE = 64 * 1024


class AsyncNamedPipe:
    def __init__(self, name):
        self._handle = win32pipe.CreateNamedPipe(
            name,
            win32pipe.PIPE_ACCESS_DUPLEX | win32file.FILE_FLAG_OVERLAPPED,
            win32pipe.PIPE_TYPE_MESSAGE
            | win32pipe.PIPE_READMODE_MESSAGE
            | win32pipe.PIPE_WAIT,
            1,  # nMaxInstances: one client at a time
            BUFFER_SIZE,  # nOutBufferSize
            BUFFER_SIZE,  # nInBufferSize
            0,  # nDefaultTimeOut (0 = system default)
            None,  # default security  # pyright: ignore[reportArgumentType]
        )

    async def connect(self):
        """Wait until a client connects."""
        while True:
            overlapped = _new_overlapped()
            try:
                result = win32pipe.ConnectNamedPipe(self._handle, overlapped)
            except pywintypes.error as err:
                if err.winerror != winerror.ERROR_NO_DATA:
                    raise
                # A client connected and left before we got here. Reset the pipe
                # and wait for the next one.
                self.disconnect()
                continue

            if result != winerror.ERROR_PIPE_CONNECTED:
                await self._finish(overlapped)
            return

    async def read(self):
        """Wait for one message and return it as bytes."""
        overlapped = _new_overlapped()
        # ReadFile returns before any data exists, so we supply the memory that
        # Windows will fill in later.
        buffer = win32file.AllocateReadBuffer(BUFFER_SIZE)
        win32file.ReadFile(self._handle, buffer, overlapped)

        size = await self._finish(overlapped)
        # The buffer is always 64 KiB; only the first `size` bytes are ours.
        return bytes(buffer[:size])  # pyright: ignore[reportIndexIssue]

    async def write(self, data):
        overlapped = _new_overlapped()
        win32file.WriteFile(self._handle, data, overlapped)
        await self._finish(overlapped)

    def disconnect(self):
        win32pipe.DisconnectNamedPipe(self._handle)

    def close(self):
        win32file.CloseHandle(self._handle)

    async def _finish(self, overlapped):
        """Wait for a started operation and return its byte count."""
        try:
            await asyncio.to_thread(
                win32event.WaitForSingleObject,
                overlapped.hEvent,
                win32event.INFINITE,
            )
        except asyncio.CancelledError:
            # Someone (e.g. Ctrl+C) cancelled us while we were waiting.
            win32file.CancelIo(self._handle)
            # CancelIo only REQUESTS cancellation. Until it is confirmed Windows
            # may still write into our buffer, so the buffer must not be freed.
            # `True` means "block until finished": a blocking call on the loop,
            # acceptable only because a cancelled operation ends promptly.
            try:
                win32file.GetOverlappedResult(self._handle, overlapped, True)
            except pywintypes.error:
                pass  # Expected: ERROR_OPERATION_ABORTED.
            # ALWAYS re-raise CancelledError after cleaning up. Swallowing it
            # makes the task ignore the cancellation and carry on running.
            raise

        # Errors such as "client disconnected" surface here, as pywintypes.error.
        return win32file.GetOverlappedResult(self._handle, overlapped, False)


def _new_overlapped():
    """Create the record in which Windows tracks one operation."""
    overlapped = pywintypes.OVERLAPPED()
    # Args: security, manual reset, initially signalled, name
    overlapped.hEvent = win32event.CreateEvent(None, True, False, None)
    return overlapped
