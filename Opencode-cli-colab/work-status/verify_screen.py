"""Screen-accurate TUI verification using pyte (VT emulator).

Run from the project root with PYTHONPATH=work-status/.pylib.
"""

import os
import pty
import select
import signal
import sys
import time

import pyte

root = "/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab"
binary = os.path.join(root, "new-opencode-cli-for-colab/bin/opencode")
home = os.path.join(root, "work-status/verify-home")
config = os.path.join(root, "work-status/verify-config")

env = os.environ.copy()
env["HOME"] = home
env["OPENCODE_CONFIG_DIR"] = config
env["XDG_CONFIG_HOME"] = os.path.join(home, ".config")
env["XDG_DATA_HOME"] = os.path.join(home, ".local/share")
env["XDG_CACHE_HOME"] = os.path.join(home, ".cache")
env["XDG_STATE_HOME"] = os.path.join(home, ".local/state")
env["TERM"] = "xterm-256color"
env["COLUMNS"] = "120"
env["LINES"] = "40"

cols, rows = 120, 40
screen = pyte.Screen(cols, rows)
stream = pyte.ByteStream(screen)

pid, fd = pty.fork()
if pid == 0:
    os.chdir(root)
    os.execvpe(binary, [binary, "--standalone"], env)


def pump(seconds):
    end = time.time() + seconds
    while time.time() < end:
        ready, _, _ = select.select([fd], [], [], 0.1)
        if ready:
            try:
                data = os.read(fd, 65536)
            except OSError:
                break
            if not data:
                break
            stream.feed(data)


def snap(title):
    print(f"\n===== {title} =====")
    for line in screen.display:
        print(line.rstrip())


def write(data):
    os.write(fd, data)


pump(10)
snap("START")

write(b"hi there")
pump(0.4)
write(b"\r")
pump(16)
snap("CHAT")

write(b"/effort")
pump(0.5)
write(b"\r")
pump(3)
snap("EFFORT")

for _ in range(8):
    write(b"\x1b[A")
    pump(0.1)
write(b"\r")
pump(2)
snap("EFFORT APPLIED")

write(b"/models")
pump(0.5)
write(b"\r")
pump(3)
snap("MODELS")
write(b"\x1b")
pump(1)

write(b"/connect")
pump(0.5)
write(b"\r")
pump(5)
snap("CONNECT")

# walk down to see each manage row
for i in range(7):
    write(b"\x1b[B")
    pump(0.25)
    snap(f"CONNECT DOWN {i + 1}")

write(b"\x1b")
pump(1)
write(b"\x03")
pump(1)
write(b"\x03")
pump(2)
done, status = os.waitpid(pid, os.WNOHANG)
print("\n=== EXIT ===", "exited" if done else "still running", status)
if not done:
    os.kill(pid, signal.SIGTERM)
    os.waitpid(pid, 0)
