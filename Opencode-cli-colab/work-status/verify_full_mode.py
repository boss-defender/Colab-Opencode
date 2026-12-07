"""Verify full-access mode: normal shell runs automatically, sudo still asks."""

import json
import os
import pty
import select
import signal
import time

import pyte

root = "/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab"
binary = os.path.join(root, "new-opencode-cli-for-colab/bin/opencode")
home = os.path.join(root, "work-status/full-home")
config = os.path.join(root, "work-status/full-config")

os.makedirs(home, exist_ok=True)
os.makedirs(config, exist_ok=True)
open(os.path.join(config, "colab.env"), "w").write(
    "COLAB_AGENT_URL=http://127.0.0.1:18083\nCOLAB_AGENT_NAME=Echo\nCOLAB_AGENT_API_KEY=secret-token\n"
)
json.dump({"$schema": "https://opencode.ai/v2/cli.json", "session": {"permissions": "full"}},
          open(os.path.join(config, "cli.json"), "w"), indent=2)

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


def text():
    return "\n".join(screen.display)


def send(value, wait=1):
    os.write(fd, value)
    pump(wait)


failures = []


def check(name, condition):
    print(f"CHECK {name}: {'OK' if condition else 'FAIL'}")
    if not condition:
        failures.append(name)


pump(10)
check("starts in full mode", "Build full" in text())

send(b"RUNTOOL", 0.4)
send(b"\r", 8)
frame = text()
print("=== AFTER RUNTOOL ===")
print("\n".join(line for line in frame.splitlines() if line.strip()))
check("normal shell auto-runs in full mode", "tool-ok" in frame)

send(b"SUDOTOOL", 0.4)
send(b"\r", 8)
frame = text()
print("=== AFTER SUDOTOOL ===")
print("\n".join(line for line in frame.splitlines() if line.strip()))
check("sudo still prompts in full mode", "sudo" in frame and ("Allow" in frame or "Reject" in frame or "permission" in frame.lower()))

send(b"\x03", 1)
send(b"\x03", 2)
done, _ = os.waitpid(pid, os.WNOHANG)
if not done:
    os.kill(pid, signal.SIGTERM)
    os.waitpid(pid, 0)

print("=== RESULT ===", "PASS" if not failures else "FAIL: " + ", ".join(failures))
raise SystemExit(0 if not failures else 1)
