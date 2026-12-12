import asyncio

import pywintypes
import win32file
import win32pipe


async def pipe_client():
    print("pipe client")
    quit = False

    while not quit:
        try:
            handle = await asyncio.to_thread(
                win32file.CreateFile,
                r"\\.\pipe\Sandman",
                win32file.GENERIC_READ | win32file.FILE_GENERIC_WRITE,
                0,
                None,
                win32file.OPEN_EXISTING,
                0,
                None,
            )
            res = await asyncio.to_thread(
                win32pipe.SetNamedPipeHandleState,
                handle,  # pyright: ignore[reportArgumentType]
                win32pipe.PIPE_READMODE_MESSAGE,
                None,
                None,
            )
            if res == 0:
                print(f"SetNamedPipeHandleState return code: {res}")

            while True:
                prompt = await asyncio.to_thread(input, "> ")
                await asyncio.to_thread(
                    win32file.WriteFile, handle, prompt.encode("utf-8") # pyright: ignore[reportArgumentType]
                )

                err, resp_from_server = await asyncio.to_thread(
                    win32file.ReadFile, handle, 64 * 1024  # pyright: ignore[reportArgumentType]
                )

                decoded_resp = resp_from_server.decode("utf-8")  # pyright: ignore[reportAttributeAccessIssue]
                if decoded_resp:
                    if prompt == "listSounds":
                        print(eval(decoded_resp))
                        continue
                    print(f"Server response: {decoded_resp}")

        except pywintypes.error as err:
            if err.args[0] == 2:
                print("no pipe, try again in a sec")
                await asyncio.sleep(1)
            elif err.args[0] == 109:
                print("broken pipe, bye bye")
                quit = True


asyncio.run(pipe_client())
