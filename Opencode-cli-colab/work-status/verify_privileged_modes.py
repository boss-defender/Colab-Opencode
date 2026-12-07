"""Verify sudo prompting in prompt mode and auto-accept in autoaccept mode."""

import json
import os
import pty
import select
import signal
import time

import pyte

root = "/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab"
binary = os.path.join(root, "new-opencode-cli-for-colab/bin/opencode")

failures = []


def check(name, condition):
    print(f"CHECK {name}: {'OK' if condition else 'FAIL'}")
    if not condition:
        failures.append(name)


def session(mode):
    home = os.path.join(root, f"work-status/priv-{mode}-home")
    config = os.path.join(root, f"work-status/priv-{mode}-config")
    os.makedirs(home, exist_ok=True)
    os.makedirs(config, exist_ok=True)
    open(os.path.join(config, "colab.env"), "w").write(
        "COLAB_AGENT_URL=http://127.0.0.1:18083\nCOLAB_AGENT_NAME=Echo\nCOLAB_AGENT_API_KEY=secret-token\n"
    )
    json.dump({"$schema": "https://opencode.ai/v2/cli.json", "session": {"permissions": mode}},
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

    pump(10)
    os.write(fd, b"SUDOTOOL")
    pump(0.4)
    os.write(fd, b"\r")
    pump(8)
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


prompt = session("prompt")
check("prompt mode asks before sudo", "sudo" in prompt and ("Allow" in prompt or "Reject" in prompt or "permission" in prompt.lower()))
check("prompt mode did not run sudo yet", "a password is required" not in prompt)

auto = session("autoaccept")
check("autoaccept mode runs sudo without a prompt", "a password is required" in auto or "Exit code" in auto)
check("autoaccept mode shows no permission dialog", "Allow once" not in auto and "Reject" not in auto)

print("=== RESULT ===", "PASS" if not failures else "FAIL: " + ", ".join(failures))
raise SystemExit(0 if not failures else 1)
