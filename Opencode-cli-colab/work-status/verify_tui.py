"""End-to-end TUI verification for the Colab build.

Runs the built binary in a pty against the local echo/dead mock servers and
checks chat, /effort, /models, /connect, and Ctrl+C exit.
"""

import os
import pty
import re
import select
import signal
import sys
import time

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
env.pop("OPENCODE_SERVER", None)

pid, fd = pty.fork()
if pid == 0:
    os.chdir(root)
    os.execvpe(binary, [binary, "--standalone"], env)


def drain(seconds):
    end = time.time() + seconds
    chunks = []
    while time.time() < end:
        ready, _, _ = select.select([fd], [], [], 0.2)
        if not ready:
            continue
        try:
            data = os.read(fd, 65536)
        except OSError:
            break
        if not data:
            break
        chunks.append(data)
    return b"".join(chunks)


def clean(data):
    text = data.decode("utf-8", "replace")
    text = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", text)
    text = re.sub(r"\x1b\][^\x07]*\x07", "", text)
    return text


def show(title, data, tail=2600):
    print(f"=== {title} ===")
    print(clean(data)[-tail:])


failures = []


def check(name, condition, detail=""):
    print(f"CHECK {name}: {'OK' if condition else 'FAIL'} {detail}")
    if not condition:
        failures.append(name)


frame = drain(10)
text = clean(frame)
show("START", frame, 2000)
check("tui started", "Ask anything" in text or "0.0.0-colab" in text)

os.write(fd, b"hi there")
drain(0.6)
os.write(fd, b"\r")
frame = drain(18)
text = clean(frame)
show("CHAT", frame, 2600)
check("chat echo", "ECHO {" in text)
check("thinking rendered", "thought" in text.lower())

os.write(fd, b"/effort")
drain(0.7)
os.write(fd, b"\r")
frame = drain(3)
text = clean(frame)
show("EFFORT", frame, 2200)
check("effort dialog", "Default" in text or "default" in text)
check("effort off", "off" in text)
check("effort medium", "medium" in text)
check("effort xhigh", "xhigh" in text)

# pick xhigh (last item) with up arrows
for _ in range(8):
    os.write(fd, b"\x1b[A")
    drain(0.1)
os.write(fd, b"\r")
frame = drain(2)
show("EFFORT APPLIED", frame, 1200)

os.write(fd, b"/models")
drain(0.7)
os.write(fd, b"\r")
frame = drain(4)
text = clean(frame)
show("MODELS", frame, 2600)
check("models lists echo", "Echo" in text)
check("models lists dead", "Dead" in text)
os.write(fd, b"\x1b")
drain(1)

os.write(fd, b"/connect")
drain(0.7)
os.write(fd, b"\r")
frame = drain(6)
text = clean(frame)
show("CONNECT", frame, 3000)
check("connect lists echo", "Echo" in text)
check("connect lists dead", "Dead" in text)
check("connect has add", "Paste a server URL" in text or "paste" in text.lower())
check("connect has integration", "integration" in text.lower())
os.write(fd, b"\x1b")
drain(1)

os.write(fd, b"\x03")
drain(1)
os.write(fd, b"\x03")
drain(2)
done, status = os.waitpid(pid, os.WNOHANG)
print("=== EXIT ===", "exited" if done else "still running", status)
check("ctrl+c exits", done != 0)
if not done:
    os.kill(pid, signal.SIGTERM)
    os.waitpid(pid, 0)

print("=== RESULT ===", "PASS" if not failures else "FAIL: " + ", ".join(failures))
sys.exit(0 if not failures else 1)
