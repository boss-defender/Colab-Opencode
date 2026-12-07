# Final status — opencode CLI for Google Colab

Date: 2026-12-07
Work dir: `/mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab/`

## What this is

A stock **OpenCode CLI** (v2.4.5 source) with a built-in `colab` provider. A model
running in a Google Colab GPU runtime is exposed through a Cloudflare tunnel; the
CLI reads the tunnel URLs from an editable `colab.env` file and turns each server
into a model of the `colab` provider. The TUI, agents, tools, skills, commands,
sessions, thinking display, queued prompts, `-c`, `/btw`, and auto-compaction are
all opencode-native.

## Deliverables

| Path | What |
| --- | --- |
| `new-opencode-cli-for-colab/bin/opencode` | self-contained Linux x64 CLI binary, v0.0.0-colab-8 |
| `new-opencode-cli-for-colab/skills/` | 15 coding skills loaded automatically from the bundle |
| `new-opencode-cli-for-colab/README.md` | quick start for the bundle |
| `new-opencode-cli-for-colab/colab.env.example` | ten-slot registry template |
| `opencode-dev/` | modified CLI source tree (desktop app, marketing site, and Rust port removed) |
| `work-status/TODO.md` | working checklist |
| `work-status/STATUS.md` | this report |
| `work-status/verify_*.py` | TUI/CLI probes used for verification |
| `work-status/mock_colab.py`, `echo_colab.py` | deterministic Colab-compatible mock servers |

## Source changes

New:

- `packages/core/src/colab.ts` — registry parser, URL normalization, probing,
  metadata detection (model/context/output/vision/effort), API key support, cache,
  generated provider config, model ids, add/remove helpers.
- `packages/core/src/plugin/colab.ts` — failover plugin: parallel health probes,
  hard/soft down state, per-request model redirect, zero-delay retry when an
  alternate is healthy.
- `packages/core/test/colab.test.ts` — 13 tests.
- `packages/tui/src/component/dialog-colab.tsx` — `/connect` manager.
- `packages/cli/src/commands/handlers/model/*.ts` — `model list|add|rm|refresh|edit|path`.

Modified:

- `packages/core/src/config.ts` — inject the generated Colab provider document and
  watch `colab.env` / `colab.cache.json`.
- `packages/core/src/plugin/internal.ts` — register the failover plugin.
- `packages/core/src/permission.ts` — interactive sessions always ask before a shell
  command that can become root (`sudo`, `doas`, `pkexec`, `runuser`, `sudoedit`, `su`),
  so full-access mode cannot silently run root escalation. Unattended `run` keeps the
  stock behavior.
- `packages/tui/src/context/permission.tsx` — three permission modes plus `cycle()`.
- `packages/tui/src/config/keybind.ts`, `config/v1/keybind.ts` — Shift+Tab is
  `permission.cycle`; agent cycling moved to `ctrl+alt+a`.
- `packages/tui/src/app.tsx` — `/model` alias, `/connect` opens the Colab manager,
  `/permissions` command and toast, permission.cycle keybinding registration.
- `packages/tui/src/routes/session/index.tsx` — permission mode filtering (including
  privileged shell in full access), remove the hosted-plan upsell from the free-limit
  notice, and only mark a tool as awaiting permission when its request is actually shown.
- `packages/tui/src/component/prompt/index.tsx`, `component/prompt/metadata.tsx` —
  show `auto` or `full` in the prompt metadata row.
- `packages/tui/src/feature-plugins/prompt/footer.tsx` — footer hint shows
  `shift+tab permissions`.
- `packages/tui/src/config/index.tsx`, `component/dialog-config.tsx` — the `full`
  permission mode is a valid, editable setting.
- `packages/tui/test/keybind.test.ts`, `test/feature-plugins/prompt-footer.test.tsx`,
  `test/app-lifecycle.test.tsx` — matching expectations.
- `packages/cli/src/commands/commands.ts`, `packages/cli/src/index.ts`,
  `packages/cli/package.json` — command registration and core dependency.
- `README.md` — Colab provider documentation.

## Feature coverage

| Request | Status |
| --- | --- |
| Run any OpenAI-compatible Colab model over a Cloudflare tunnel | done |
| Editable file with up to 10 servers, empty slots ignored | done (`colab.env`) |
| Optional bearer token per server | done (`COLAB_AGENT_API_KEY`, `--api-key`) |
| Auto-detect model, context, output limit, vision, effort levels | done |
| `/model` / `/models` picks a server; per-server model | done |
| `/effort` picker mirrors the server's levels; arrow keys + enter | done |
| Thinking collapsed/expandable, tool output, queued prompts | opencode-native |
| `/connect`: status, latency, paste URL, remove, remove disconnected, refresh | done |
| `ctrl+d` remove with confirmation in `/connect` | done |
| Keep opencode's integration sign-in reachable | done (`/connect` → Connect an integration) |
| `model list` with reachability indicator | done |
| `model add <url>` with detection | done |
| `model rm <url\|name\|model\|number>` | done |
| `model rm --all`, `model rm --noconnect` | done |
| Auto failover when a server is unresponsive | done |
| Shift+Tab: ask → auto accept → full access, persisted | done |
| Full access still asks for sudo/root-capable commands | done |
| Context across model/server switches | full provider-agnostic history; native auto-compact |
| `-c` continue previous session | opencode-native, verified |
| `/btw`, `/compact`, `ctrl+p`, Esc interrupt, Ctrl+C | opencode-native |
| Linux, any distribution | glibc binary; musl target buildable from source |
| README | updated |

## Verification performed (v0.0.0-colab-8)

- `bun test packages/core/test/colab.test.ts` — 13 pass.
- `bun test packages/core/test/permission*` — 147 pass.
- Full TUI suite — 1797 pass, 2 skip, 0 fail (231 files).
- Typecheck: core (2,117 files), cli (2,244), tui (2,056) — no errors.
- oxlint on all 23 changed files — 0 warnings / 0 errors.
- CLI end-to-end against `echo_colab.py`:
  - `model add` detected `Echo-Qwen4-35B`, 131,072 context, vision, effort `off,low,medium,high,xhigh`.
  - `model list` showed the server reachable with latency and vision.
  - Chat returned the echo payload with `bearer: true`, `system_has_model: true`, and all
    15 bundled skills plus the native ones in `skill_ids`.
  - `--thinking -m ...#xhigh` sent `enable_thinking: true, reasoning_effort: "xhigh"` and
    rendered the thinking block; `#off` sent `enable_thinking: false`.
  - Tool execution ran `echo tool-ok` and fed the result back.
  - Vision attached an image (`images: 1`).
  - `run -c` recalled the previous turn (message count 2 → 4 with the earlier text).
  - Failover: dead 530 server first, live second — retried and answered in 0.5 s.
  - `model rm --noconnect` removed only the dead server; `model rm --all` cleared the rest.
  - Unattended `run` still runs `sudo` without a prompt (stock behavior preserved).
- TUI probes:
  - `verify_tui.py` — start, chat, thinking, `/effort` levels, `/models`, `/connect`, Ctrl+C.
  - `verify_tui_add.py` — paste-URL add, model appears in `/models`, `ctrl+d` remove with confirm.
  - `verify_permissions.py` — Shift+Tab cycles ask → auto → full → ask.
  - `verify_permission_persist.py` — auto accept persists in `cli.json` and survives restart.
  - `verify_full_mode.py` — full access auto-runs normal shell, still prompts for `sudo`.
  - `verify_privileged_modes.py` — prompt asks for sudo; auto accept runs it without a dialog.

## Current environment note

The two tunnels supplied earlier are no longer resolvable (Cloudflare quick tunnels
expire when the Colab runtime stops). Every feature above was verified against local
Colab-compatible servers, so the client is ready. When the notebook gives a new URL:

```bash
./new-opencode-cli-for-colab/bin/opencode model add https://new-tunnel.trycloudflare.com
./new-opencode-cli-for-colab/bin/opencode
```

## How to run

```bash
cd /mnt/shared/All-Projects/new-colab-opencode-cli-project/Opencode-cli-colab
./new-opencode-cli-for-colab/bin/opencode
```

First run: `/connect` → “+ Paste a server URL…”, or from a shell:

```bash
./new-opencode-cli-for-colab/bin/opencode model add https://your-tunnel.trycloudflare.com
```

Config lives in `~/.config/opencode/colab.env` (override with `OPENCODE_CONFIG_DIR`).
`opencode model path` prints the exact path; `opencode model edit` opens it.

Permission modes: `shift+tab` cycles **ask every time → auto accept → full access**;
the choice is saved in `cli.json`. Full access still asks before `sudo`, `doas`,
`pkexec`, `runuser`, `sudoedit`, and `su`.
