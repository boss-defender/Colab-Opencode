# Colab opencode CLI — work status

Goal: finish the opencode CLI fork that talks to AI models hosted in Google Colab
through Cloudflare tunnels, keeping every native opencode feature intact.

Working dir: `/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab/`
Source tree: `opencode-dev/`
Runnable bundle: `new-opencode-cli-for-colab/`

## Done and verified

- [x] `colab.env` registry, 10 editable slots, empty URLs ignored
- [x] `colab` provider generated in memory from the registry (no sign-in needed)
- [x] Auto-detection per server: model id, context window, output limit, vision, effort levels
- [x] One model per server, per-server `baseURL`, optional `COLAB_AGENT_API_KEY`
      (bearer token sent on requests and probes)
- [x] Effort variants (`off/low/medium/high/xhigh/...`) mirror exactly what the server advertises
- [x] `/connect` dialog: status dots, latency, add (paste URL), remove (`ctrl+d` + confirmation),
      remove-disconnected, refresh, and a link to opencode's integration sign-in
- [x] `/model` + `/models` picker lists every Colab server; `/effort` (alias `/variants`) picks effort
- [x] `opencode model list|add|rm|refresh|edit|path` (+ `--all`, `--noconnect`, `--json`, `--api-key`)
- [x] Failover plugin: parallel probes every 15s, ~60s soft-down, immediate hard-down on
      refused sockets / Cloudflare 52x-530, per-request model redirect, zero-delay retry
      when a healthy alternate exists
- [x] Shift+Tab cycles permission modes: ask every time → auto accept → full access
      (footer hint, prompt metadata row, toast, persisted in `cli.json`, survives restart)
- [x] Full access never runs root-capable shell commands: `sudo`, `doas`, `pkexec`,
      `runuser`, `sudoedit`, `su` still prompt in interactive sessions
      (`packages/core/src/permission.ts` forces the ask; unattended `run` keeps stock behavior)
- [x] Agent cycling moved to `ctrl+alt+a`; `ctrl+p` still lists all commands
- [x] Live chat, thinking (collapsed "+ 1 thought"), tool execution, vision, `-c` continue
      verified end-to-end against local Colab-compatible mock servers
- [x] Deterministic failover test with two local mock servers (dead 530 + live SSE)
- [x] Core tests (12 + 13 colab, 147 permission), full TUI suite (1797 pass / 2 skip),
      typechecks for core, cli, tui, oxlint on changed files
- [x] Built Linux x64 binary v0.0.0-colab-8, copied to `new-opencode-cli-for-colab/bin/opencode`
- [x] README updated with Colab quick start, commands, registry, permissions, failover, build

## Verification probes (in this directory)

| Probe | What it checks |
| --- | --- |
| `verify_tui.py` | start, chat, thinking, `/effort` levels, `/models`, `/connect`, Ctrl+C exit |
| `verify_tui_add.py` | paste-URL add from `/connect`, model appears, `ctrl+d` remove with confirm |
| `verify_permissions.py` | Shift+Tab cycles ask → auto → full → ask, `/models`, `/connect` |
| `verify_permission_persist.py` | auto accept persists to `cli.json` and survives a restart |
| `verify_full_mode.py` | full access auto-runs normal shell but still prompts for `sudo` |
| `verify_privileged_modes.py` | prompt asks for sudo; auto accept runs it without a dialog |
| `mock_colab.py` | dead 530 server + live SSE server for failover |
| `echo_colab.py` | echo server: payload checks (model, effort kwargs, bearer, skills, vision, tool calls) |

## Notes

- opencode hands the full, provider-agnostic history to every model. Switching Colab
  servers keeps the whole conversation; compaction only happens when the *new* model's
  window actually needs it (native auto-compact). This is better than the old
  colab-cli summary-on-switch and is the opencode-first behaviour the user asked to keep.
- Failover keeps the session's selected model in the UI but routes individual requests
  to a healthy server, so the conversation continues without a manual switch.
- The live tunnels supplied earlier are gone (DNS no longer resolves). Add a fresh
  tunnel from the Colab notebook with `opencode model add <url>`; every feature above
  was verified against local servers that speak the same protocol.
