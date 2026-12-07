"""Verify adding and removing a Colab server from inside the TUI /connect dialog."""

import os
import pty
import select
import signal
import sys
import time

import pyte

root = "/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab"
binary = os.path.join(root, "new-opencode-cli-for-colab/bin/opencode")
home = os.path.join(root, "work-status/verify-add-home")
config = os.path.join(root, "work-status/verify-add-config")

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
write(b"/connect")
pump(0.5)
write(b"\r")
pump(5)
snap("CONNECT")

# Echo -> Dead -> Add
write(b"\x1b[B")
pump(0.25)
write(b"\x1b[B")
pump(0.25)
write(b"\r")
pump(1)
snap("ADD PROMPT")

write(b"http://127.0.0.1:18082")
pump(0.4)
write(b"\r")
pump(12)
snap("AFTER ADD")
text = "\n".join(screen.display)
check("add toast", "Added" in text or "Mock" in text)
write(b"\x1b")
pump(1)

write(b"/models")
pump(0.5)
write(b"\r")
pump(4)
snap("MODELS AFTER ADD")
text = "\n".join(screen.display)
check("new model listed", "Mock" in text)
write(b"\x1b")
pump(1)

write(b"/connect")
pump(0.5)
write(b"\r")
pump(5)
snap("CONNECT AFTER ADD")

# remove Dead: goes to first server; down to Dead
write(b"\x1b[B")
pump(0.25)
write(b"\x04")  # ctrl+d
pump(1)
snap("REMOVE CONFIRM")
text = "\n".join(screen.display)
check("remove confirm", "Remove" in text and "Dead" in text)
write(b"\r")
pump(6)
snap("AFTER REMOVE")
text = "\n".join(screen.display)
check("removed toast", "Removed" in text or "18081" not in text)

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

print("=== RESULT ===", "PASS" if not failures else "FAIL: " + ", ".join(failures))
sys.exit(0 if not failures else 1)
