# OpenCode CLI for Google Colab

Run a model in a Google Colab GPU runtime, expose it through a Cloudflare tunnel,
and use it as the model behind the normal OpenCode CLI on your computer. The TUI,
agents, tools, skills, commands, sessions, thinking display, queued prompts, `-c`,
`/btw`, and auto-compaction are all stock OpenCode.

- Binary: `new-opencode-cli-for-colab/bin/opencode` (self-contained Linux x64)
- Source: `opencode-dev/`
- Verification report: `work-status/STATUS.md`

---

## Requirements

- Linux x64 (glibc): Debian, Ubuntu, Fedora, Arch, Kali, Parrot, etc.
  Alpine/musl needs `gcompat`, or build from source.
- A POSIX terminal for the TUI.
- No Node, Bun, or npm install is needed at runtime.
- A Colab notebook that serves an OpenAI-compatible endpoint
  (`/v1/models`, `/props`, `/v1/chat/completions`) through a public tunnel.

---

## Run

```bash
cd /mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab
./new-opencode-cli-for-colab/bin/opencode
```

First launch opens the normal OpenCode TUI. If no server is configured yet, add one
with `/connect` (see below), or from a shell:

```bash
./new-opencode-cli-for-colab/bin/opencode model add https://your-tunnel.trycloudflare.com
./new-opencode-cli-for-colab/bin/opencode
```

New sessions start on the first configured Colab server. No OpenCode account or
sign-in is required.

Every `opencode ...` example below refers to this binary. Either put its directory on
`PATH` once per shell:

```bash
export PATH="$PWD/new-opencode-cli-for-colab/bin:$PATH"
opencode --version
```

or call it with the full path `./new-opencode-cli-for-colab/bin/opencode`.

---

## Add a server

### Inside the TUI

1. Type `/connect` and press Enter.
2. Choose `+ Paste a server URL…`.
3. Paste the Cloudflare tunnel URL and press Enter.

The CLI tests the server and detects the model name, context window, output limit,
vision support, and the effort levels the server actually advertises. The server is
saved but **not** selected automatically; use `/models` to switch to it.

### From a shell

```bash
opencode model add https://your-tunnel.trycloudflare.com

# Optional overrides
opencode model add https://your-tunnel.trycloudflare.com \
  --name "Server A" \
  --model "Qwen4-35B-A3B" \
  --api-key "secret-token"

# Save without contacting the server
opencode model add https://your-tunnel.trycloudflare.com --no-probe
```

`model add` prints what it detected:

```text
Added https://your-tunnel.trycloudflare.com
  model   Qwen4-35B-A3B
  context 131072 (128k)
  effort  off, low, medium, high, xhigh
  vision  yes
```

A tunnel that requires a bearer token is supported with `--api-key` (or
`COLAB_AGENT_API_KEY=` in the registry). The key is sent on chat requests and health
probes and is stored with mode `0600`.

---

## Remove a server

### Inside the TUI

- `/connect` → highlight a server → `ctrl+d` → confirm `Remove`.
- `/connect` → `- Remove a server…` → pick a server → confirm.
- `/connect` → `× Remove disconnected` removes every server that is currently
  unreachable (10-second probe).

### From a shell

```bash
opencode model rm https://your-tunnel.trycloudflare.com
opencode model rm "Server A"      # by display name
opencode model rm Qwen4-35B-A3B   # by model id
opencode model rm 2               # by list number

opencode model rm --all           # remove every server
opencode model rm --noconnect     # remove servers unreachable for at least 10s
```

---

## List and manage servers

```bash
opencode model list                 # status, model, context, latency, vision
opencode model list --json          # machine-readable
opencode model refresh              # re-detect models and rewrite the config
opencode model refresh --force      # ignore the metadata cache
opencode model path                 # print the registry file path
opencode model edit                 # open the registry in $EDITOR
```

`model list` example:

```text
 1. ✓ Server A  Qwen4-35B-A3B  128k  42ms vision
 2. ✗ Server B  unknown          -  HTTP 530
```

`✓` reachable, `✗` unreachable with the reason.

---

## Registry file

The editable registry lives in the OpenCode config directory:

```bash
opencode model path
# ~/.config/opencode/colab.env
```

Override the directory with `OPENCODE_CONFIG_DIR` to keep a separate registry per
workspace. Ten slots are generated; empty URLs are ignored. One block per server:

```bash
# ---- model 1 ----
COLAB_AGENT_URL=https://one.trycloudflare.com
COLAB_AGENT_MODEL=
COLAB_AGENT_NAME=Server A
COLAB_AGENT_API_KEY=

# ---- model 2 ----
COLAB_AGENT_URL=https://two.trycloudflare.com
COLAB_AGENT_MODEL=
COLAB_AGENT_NAME=Server B
```

| Key | Meaning |
| --- | --- |
| `COLAB_AGENT_URL` | Tunnel or OpenAI-compatible base URL (required) |
| `COLAB_AGENT_MODEL` | Model id override; detected when empty |
| `COLAB_AGENT_NAME` | Display name in `/models` and `/connect` |
| `COLAB_AGENT_API_KEY` | Bearer token for protected tunnels |
| `COLAB_AGENT_CONTEXT_WINDOW` | Context override; detected when empty |

Hand edits are picked up by the running app through the normal config watcher. You
can also restart the TUI or run `opencode model refresh`.

The provider config is generated from the registry (and cached probes) into
`colab.generated.json`; you do not need to edit it.

---

## Inside the TUI

| Command / key | What it does |
| --- | --- |
| `/connect` | Colab servers: status, add, remove (`ctrl+d`), remove disconnected, refresh, integrations |
| `/models` or `/model` | Pick a server; arrow keys + Enter |
| `/effort` or `/variants` | Pick a thinking level the selected server actually advertises |
| `/permissions` or `/permission` | Cycle permission mode (same as `shift+tab`) |
| `shift+tab` | Ask every time → auto accept → full access |
| `ctrl+alt+a` or `/agents` | Switch agent (build / plan) |
| `ctrl+t` | Cycle model variants |
| `ctrl+p` | All commands |
| `/compact` | Compact the session (automatic near the context limit) |
| `/btw` | One-shot side question without adding to the conversation |
| `Esc` | Interrupt the model |
| `Ctrl+C` | Exit |

### Permission modes

`shift+tab` cycles three modes; the choice is saved in `cli.json` and survives a restart:

1. **Ask every time** — permission requests prompt you.
2. **Auto accept** — normal requests are accepted automatically; a request that a
   managed policy marks as required still asks.
3. **Full access** — everything runs automatically **except** commands that can become
   root: `sudo`, `doas`, `pkexec`, `runuser`, `sudoedit`, `su` still prompt. This is
   enforced by the server, not only by the TUI.

`--auto` starts in auto accept. Full access never runs root escalation silently.

### Thinking, tools, and queues

- Thinking is collapsed by default and expandable (native OpenCode).
- Tool calls and command output are collapsed/expandable the same way.
- Prompts sent while the model is working are queued and delivered at the right time.
- Sessions, `/btw`, `/compact`, agent switching, and `-c` are opencode-native.

### Skills

Fifteen coding skills ship in `new-opencode-cli-for-colab/skills/` and load
automatically while the CLI runs from this bundle:

`commit`, `debug`, `review`, `refactor`, `test`, `security-review`, `docs`,
`explain`, `simplify`, `plan`, `git-recover`, `linux`, `node`, `python`, `docker`.

OpenCode's built-in `opencode` and `report` skills remain available. Skills added
under `$OPENCODE_CONFIG_DIR/skills/<name>/SKILL.md` apply everywhere and take
precedence for same-named skills.

---

## Multiple projects and servers

Every server is a model of the same `colab` provider, and every model carries its
own `baseURL`. That means:

- Project A in directory A can use Server A, project B in directory B can use Server B.
- Switching servers with `/models` keeps the whole conversation.
- The full provider-agnostic history is sent to whichever server answers; OpenCode's
  native auto-compaction handles the context window of the new model.

To keep completely separate registries per workspace, set `OPENCODE_CONFIG_DIR` per
shell/workspace.

---

## Failover

All configured servers are probed in parallel every 15 seconds. A server is treated
as down after about a minute without a successful answer, or immediately when the
connection is refused or Cloudflare returns 52x/530. While it is down, requests are
routed to the lowest-latency healthy server, so the session keeps working without a
manual model switch. The UI keeps the selected model; the rerouted request uses the
alternate server for that call.

When a request fails with a transport error and a healthy alternate exists, the retry
happens immediately instead of waiting for the provider's retry delay.

---

## Build from source

Requires Bun 1.4.4 (a copy is in `.tools/bun-linux-x64/bun`).

```bash
cd opencode-dev
export PATH="$PWD/../.tools/bun-linux-x64:$PATH"
bun install

cd packages/cli
# The tree is not a git checkout, so name the channel and version explicitly.
export OPENCODE_CHANNEL=colab
export OPENCODE_VERSION=0.0.0-colab-8

bun run build --single
# output: dist/cli-linux-x64/bin/opencode
```

Copy the result into the bundle:

```bash
cp dist/cli-linux-x64/bin/opencode \
  ../../../new-opencode-cli-for-colab/bin/opencode
```

For another architecture or libc, build the matching target (musl for Alpine).

---

## Troubleshooting

**The server shows `HTTP 530` or `unreachable`.**
The Cloudflare quick tunnel expired or the Colab runtime stopped. Restart the
notebook, copy the new URL, and run `opencode model add <new-url>`. Quick tunnels
change on every run.

**`/models` does not show a newly added server.**
Run `opencode model refresh`, or reopen `/connect`. The config watcher normally
picks it up within a second.

**Chat fails but `model list` shows the server reachable.**
`/v1/models` may be cached by Cloudflare while the origin is down. Check the Colab
cell is still running and the tunnel points at the llama.cpp server.

**The model answers with the wrong identity.**
OpenCode injects the real model name into the system prompt. If a server ignores it,
that is the model's behavior, not the CLI's.

**A protected tunnel returns 401.**
Add the token with `opencode model add <url> --api-key <token>`, or set
`COLAB_AGENT_API_KEY=` in that registry block.

**Terminal rendering looks broken over SSH.**
Use a UTF-8 locale and a 256-color terminal; the TUI needs a POSIX pty.

---

## Layout

```text
Opencode-cli-colab/
├── new-opencode-cli-for-colab/   # runnable bundle
│   ├── bin/opencode              # self-contained Linux x64 binary
│   ├── skills/                   # 15 bundled skills
│   ├── colab.env.example         # ten-slot registry template
│   └── README.md                 # bundle quick start
├── opencode-dev/                 # modified OpenCode CLI source (run bun install before rebuilding)
└── work-status/                  # TODO, STATUS, verification probes, mock servers
```
