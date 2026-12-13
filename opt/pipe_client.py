import ast
import time

import pywintypes
import win32file
import win32pipe


def pipe_client():
    print("pipe client")

    while True:
        handle = None

        try:
            handle = win32file.CreateFile(
                r"\\.\pipe\Sandman",
                win32file.GENERIC_READ | win32file.FILE_GENERIC_WRITE,
                0,
                None,
                win32file.OPEN_EXISTING,
                0,
                None,
            )

            result = win32pipe.SetNamedPipeHandleState(
                handle,
                win32pipe.PIPE_READMODE_MESSAGE,
                None,
                None,
            )
            if result == 0:
                print(f"SetNamedPipeHandleState return code: {result}")

            while True:
                prompt = input("> ")
                win32file.WriteFile(handle, prompt.encode("utf-8"))

                _, response = win32file.ReadFile(handle, 64 * 1024)
                decoded_response = response.decode("utf-8")

                if decoded_response:
                    if prompt == "listSounds":
                        # Parses data literals without executing arbitrary Python code.
                        print(ast.literal_eval(decoded_response))
                    else:
                        print(f"Server response: {decoded_response}")

        except pywintypes.error as err:
            error_code = err.args[0]

            if error_code == 2:
                print("no pipe, try again in a sec")
                time.sleep(1)
            elif error_code == 109:
                print("broken pipe, bye bye")
                return
            else:
                raise
        finally:
            if handle is not None:
                win32file.CloseHandle(handle)


if __name__ == "__main__":
    pipe_client()
