"""Verify Shift+Tab permission cycling and the /connect dialog in the built TUI."""

import os
import pty
import select
import signal
import sys
import time

import pyte

root = "/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab"
binary = os.path.join(root, "new-opencode-cli-for-colab/bin/opencode")
home = os.path.join(root, "work-status/perm-home")
config = os.path.join(root, "work-status/perm-config")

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

screen = pyte.Screen(120, 40)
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
        if line.strip():
            print(line.rstrip())


def write(data):
    os.write(fd, data)


failures = []


def check(name, condition):
    print(f"CHECK {name}: {'OK' if condition else 'FAIL'}")
    if not condition:
        failures.append(name)


pump(10)
snap("START")
text = "\n".join(screen.display)
check("starts in ask mode", "shift+tab permissions" in text)

for index, expected in enumerate(["auto", "full", "ask"], start=1):
    write(b"\x1b[Z")
    pump(1.2)
    snap(f"SHIFT+TAB {index}")
    text = "\n".join(screen.display)
    check(f"cycle {index} shows {expected}", expected in text.lower())

# /models must open from the prompt and list both servers.
write(b"/models")
pump(0.5)
write(b"\r")
pump(3)
snap("MODELS")
text = "\n".join(screen.display)
check("models dialog lists Echo", "Echo" in text and "Echo-Qwen4-35B" in text)
write(b"\x1b")
pump(0.7)

# /connect opens and lists the server with status.
write(b"/connect")
pump(0.5)
write(b"\r")
pump(4)
snap("CONNECT")
text = "\n".join(screen.display)
check("connect lists Echo", "Echo" in text and "Colab servers" in text)
write(b"\x1b")
pump(0.7)

write(b"\x03")
pump(1)
write(b"\x03")
pump(2)
done, status = os.waitpid(pid, os.WNOHANG)
print("\n=== EXIT ===", "exited" if done else "still running", status)
if not done:
    os.kill(pid, signal.SIGTERM)
    os.waitpid(pid, 0)

print("=== RESULT ===", "PASS" if not failures else "FAIL: " + ", ".join(failures))
sys.exit(0 if not failures else 1)
