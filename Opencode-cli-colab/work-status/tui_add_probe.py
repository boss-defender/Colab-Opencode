import os
import pty
import re
import select
import signal
import time

root = "/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab"
dev = os.path.join(root, "opencode-dev")
env = os.environ.copy()
env["HOME"] = os.path.join(root, "work-status/home")
env["OPENCODE_CONFIG_DIR"] = os.path.join(env["HOME"], "opencode")
env["TERM"] = "xterm-256color"
env["COLUMNS"] = "120"
env["LINES"] = "40"

pid, fd = pty.fork()
if pid == 0:
    os.chdir(dev)
    os.execvpe(
        os.path.join(root, ".tools/bun-linux-x64/bun"),
        [os.path.join(root, ".tools/bun-linux-x64/bun"), "run", "--cwd", "packages/cli", "src/index.ts"],
        env,
    )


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


drain(6)
os.write(fd, b"/connect")
drain(1)
os.write(fd, b"\r")
drain(3)
os.write(fd, b"Paste")
drain(1)
os.write(fd, b"\r")
drain(2)
os.write(fd, b"https://yen-graduate-viii-enb.trycloudflare.com")
drain(1)
os.write(fd, b"\r")
tail = drain(20)
os.write(fd, b"\x1b")
tail += drain(2)
try:
    os.kill(pid, signal.SIGTERM)
except ProcessLookupError:
    pass

text = tail.decode("utf-8", "replace")
clean = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", text)
clean = re.sub(r"\x1b\][^\x07]*\x07", "", clean)
print(clean[-8000:])
