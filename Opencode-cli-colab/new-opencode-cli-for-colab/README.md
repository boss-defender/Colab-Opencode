# opencode CLI for Google Colab

Self-contained Linux x64 build of the OpenCode CLI with the Colab provider.
No Node, Bun, or npm install is required at runtime.

## Run

```bash
./bin/opencode
```

The first launch opens the normal OpenCode TUI. Use `/connect` to add a
Cloudflare tunnel from inside the TUI, or add one from a shell:

```bash
./bin/opencode model add https://your-tunnel.trycloudflare.com
./bin/opencode model list
./bin/opencode
```

## Inside the TUI

| Command | What it does |
| --- | --- |
| `/connect` | Colab servers: status, add (paste URL), remove (`ctrl+d`), remove disconnected, integrations |
| `/models` or `/model` | Pick a server; the model, context window, and effort levels come from the server |
| `/effort` or `/variants` | Pick a thinking level the server actually advertises |
| `/compact` | Compact the session (automatic near the context limit) |
| `/btw` | One-shot side question without adding to the conversation |
| `shift+tab` | Cycle permissions: ask every time → auto accept → full access |
| `ctrl+alt+a` or `/agents` | Switch agent (build / plan) |
| `ctrl+p` | All commands |

`shift+tab` starts in **ask** mode. The second press is **auto accept**: tool calls run
without a prompt, but requests the server marks as required still ask. The third is
**full access**: everything runs without a prompt except commands that can become root
(`sudo`, `doas`, `pkexec`, `runuser`, `sudoedit`, `su`), which still ask. The choice is
saved in the OpenCode config and survives a restart. `--auto` starts in auto accept.

Everything else is stock OpenCode: tools, skills, MCP, permissions, sessions,
`opencode -c`, queued prompts, collapsible thinking and tool output.

## Skills

Fifteen coding skills ship in `skills/` and load automatically while the CLI
runs from this bundle: `commit`, `debug`, `review`, `refactor`, `test`,
`security-review`, `docs`, `explain`, `simplify`, `plan`, `git-recover`,
`linux`, `node`, `python`, `docker`.

The model sees them in its skill list and can invoke them by task. You can also
ask for one directly. OpenCode's built-in `opencode` and `report` skills remain
available. Skills added under the OpenCode config directory
(`$OPENCODE_CONFIG_DIR/skills/<name>/SKILL.md`, by default
`~/.config/opencode/skills/`) apply everywhere and take precedence for
same-named skills.

## Registry

The editable registry lives in the OpenCode config directory:

```bash
./bin/opencode model path     # print the exact path
./bin/opencode model edit     # edit it with $EDITOR
```

`colab.env.example` shows the ten-slot format. Empty URLs are ignored.
Set `OPENCODE_CONFIG_DIR` to keep a separate registry per workspace.

A tunnel that requires a bearer token can be added with `--api-key`, or by setting
`COLAB_AGENT_API_KEY=` in its registry block. The key is sent on chat requests and
health probes and is stored with mode `0600`.

## Failover

All configured servers are probed in parallel every 15 seconds. A server that
has not answered for about a minute (or refuses the connection) is skipped, and
requests are routed to the lowest-latency healthy server. The full conversation
is provider-agnostic, so the alternate server sees the same context. OpenCode's
native auto-compaction still handles context-window limits.

## Platform notes

This bundle targets **Linux x64 (glibc)**: Debian, Ubuntu, Fedora, Arch, Kali,
Parrot and derivatives. Alpine (musl) needs `gcompat`, or build the musl target
from source. It needs a POSIX terminal for the TUI.

For other architectures or libc, build from source:

```bash
cd opencode-dev
bun install
cd packages/cli
bun run build --single
# output: dist/cli-<os>-<arch>/bin/opencode
```

Source and full documentation: `../opencode-dev/README.md`.
