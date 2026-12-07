"""Drive the built TUI through chat, /effort, /models, and /connect in a pty."""

import os
import pty
import re
import select
import signal
import time

root = "/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab"
binary = os.path.join(root, "opencode-dev/packages/cli/dist/cli-linux-x64/bin/opencode")
env = os.environ.copy()
env["HOME"] = os.path.join(root, "work-status/final-home3")
env["OPENCODE_CONFIG_DIR"] = os.path.join(root, "work-status/final-check3")
env["XDG_CONFIG_HOME"] = os.path.join(env["HOME"], ".config")
env["XDG_DATA_HOME"] = os.path.join(env["HOME"], ".local/share")
env["XDG_CACHE_HOME"] = os.path.join(env["HOME"], ".cache")
env["XDG_STATE_HOME"] = os.path.join(env["HOME"], ".local/state")
env["TERM"] = "xterm-256color"
env["COLUMNS"] = "120"
env["LINES"] = "40"

pid, fd = pty.fork()
if pid == 0:
    os.chdir(root)
    os.execvpe(binary, [binary], env)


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


def show(title, data, tail=2200):
    print(f"=== {title} ===")
    print(clean(data)[-tail:])


show("START", drain(9), 1500)

os.write(fd, b"hi there")
drain(0.8)
os.write(fd, b"\r")
frame = drain(14)
text = clean(frame)
show("CHAT", frame, 2500)
print("CHECKS chat_echo:", "ECHO {" in text, "thought:", "Thought" in text or "Thinking" in text)

os.write(fd, b"/effort")
drain(0.8)
os.write(fd, b"\r")
frame = drain(3)
show("EFFORT", frame, 2500)

for _ in range(5):
    os.write(fd, b"\x1b[B")
    drain(0.25)
os.write(fd, b"\r")
frame = drain(2.5)
show("EFFORT APPLIED", frame, 1200)

os.write(fd, b"/models")
drain(0.8)
os.write(fd, b"\r")
frame = drain(3)
show("MODELS", frame, 2500)
os.write(fd, b"\x1b")
drain(1)

os.write(fd, b"/connect")
drain(0.8)
os.write(fd, b"\r")
frame = drain(5)
show("CONNECT", frame, 2500)
os.write(fd, b"\x1b")
drain(1)

os.write(fd, b"\x03")
drain(1)
os.write(fd, b"\x03")
drain(1)
done, status = os.waitpid(pid, os.WNOHANG)
print("=== EXIT ===", "exited" if done else "still running", status)
if not done:
    os.kill(pid, signal.SIGTERM)
    os.waitpid(pid, 0)