import time

import pywintypes
import win32file
import win32pipe


def pipe_client():
    print("pipe client")
    quit = False

    while not quit:
        try:
            handle = win32file.CreateFile(
                r"\\.\pipe\Sandman",
                win32file.GENERIC_READ | win32file.FILE_GENERIC_WRITE,
                0,
                None,
                win32file.OPEN_EXISTING,
                0,
                None
            )
            res = win32pipe.SetNamedPipeHandleState(handle, win32pipe.PIPE_READMODE_MESSAGE, None, None)  # pyright: ignore[reportArgumentType]
            if res == 0:
                print(f"SetNamedPipeHandleState return code: {res}")

            while True:
                prompt = input("> ")
                win32file.WriteFile(handle, prompt.encode("utf-8"))  # pyright: ignore[reportArgumentType]

                err, resp_from_server = win32file.ReadFile(handle, 64*1024)  # pyright: ignore[reportArgumentType]

                # Only case to print is when we request list of sounds.
                if prompt == "listSounds":
                    print(eval(resp_from_server.decode("utf-8")))  # pyright: ignore[reportAttributeAccessIssue]

        except pywintypes.error as err:
            if err.args[0] == 2:
                print("no pipe, try again in a sec")
                time.sleep(1)
            elif err.args[0] == 109:
                print("broken pipe, bye bye")
                quit = True

pipe_client()
