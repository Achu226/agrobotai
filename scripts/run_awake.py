"""Runs a command while asking Windows not to idle-sleep (like a video player does; no settings change).

    python scripts/run_awake.py <command> [args...]
A closed lid or a manual Sleep still sleeps. On other systems the command just runs.
"""

import ctypes
import subprocess
import sys

ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001

if __name__ == "__main__":
    awake = sys.platform == "win32"
    if awake:
        ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        )
    try:
        sys.exit(subprocess.call(sys.argv[1:]))
    finally:
        if awake:
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
