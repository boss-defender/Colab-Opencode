"""Verify a single Shift+Tab persists 'autoaccept' and survives a TUI restart."""

import json
import os
import pty
import select
import signal
import time

import pyte

root = "/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab"
binary = os.path.join(root, "new-opencode-cli-for-colab/bin/opencode")
home = os.path.join(root, "work-status/persist-home")
config = os.path.join(root, "work-status/persist-config")

os.makedirs(home, exist_ok=True)
os.makedirs(config, exist_ok=True)
open(os.path.join(config, "colab.env"), "w").write(
    "COLAB_AGENT_URL=http://127.0.0.1:18083\nCOLAB_AGENT_NAME=Echo\nCOLAB_AGENT_API_KEY=secret-token\n"
)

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

failures = []


def check(name, condition):
    print(f"CHECK {name}: {'OK' if condition else 'FAIL'}")
    if not condition:
        failures.append(name)


def session(keys, seconds=9):
    screen = pyte.Screen(120, 40)
    stream = pyte.ByteStream(screen)
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(root)
        os.execvpe(binary, [binary, "--standalone"], env)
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
    for key, wait in keys:
        os.write(fd, key)
        end = time.time() + wait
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
    text = "\n".join(screen.display)
    os.write(fd, b"\x03")
    time.sleep(0.5)
    os.write(fd, b"\x03")
    time.sleep(1)
    done, _ = os.waitpid(pid, os.WNOHANG)
    if not done:
        os.kill(pid, signal.SIGTERM)
        os.waitpid(pid, 0)
    return text


first = session([(b"\x1b[Z", 1.5)], 10)
check("first run starts in ask mode", "shift+tab permissions" in first)
check("first run shows auto after one press", "Build auto" in first)

saved = json.load(open(os.path.join(config, "cli.json")))
check("cli.json saved autoaccept", saved.get("session", {}).get("permissions") == "autoaccept")

second = session([], 10)
check("restart starts in auto mode", "Build auto" in second)
check("restart footer still hints shift+tab", "shift+tab permissions" in second)

print("=== RESULT ===", "PASS" if not failures else "FAIL: " + ", ".join(failures))
raise SystemExit(0 if not failures else 1)
