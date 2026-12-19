# Comprehension Gate

This example pauses a coding workflow after each Round-1 review until you can explain the reviewed slice. A read-only `comprehension_gate_coach` teaches you the slice with the bundled `cao-code-coach` skill. The supervisor goes on only when the coach certifies your understanding, or when you waive the gate.

## What it shows

- `comprehension_gate_supervisor` runs the built-in `developer` and `reviewer` on slices of about 80-120 changed code lines.
- After each Round-1 review, the supervisor assigns `comprehension_gate_coach` and holds the Reviewer's edit requests.
- `comprehension_gate_coach` sends `COACH_READY`, then asks you one question per turn in its own tmux window.
- You decide each Reviewer finding with the coach: `ACCEPT`, `REJECT_FALSE_POSITIVE`, or `MODIFY`. Then the coach reports `GATE_STATUS: MASTERY_CERTIFIED` or `SKIPPED_MECHANICAL` to the supervisor.

## Flow

```text
you      supervisor               developer     reviewer        coach
 |--- task -->|                       |             |             |
 |            |-------- slice ------->|             |             |
 |            |<---- slice ready -----|             |             |
 |            |---------- review request ---------->|             |
 |            |<--------- Round-1 review -----------|             |
 |            |-------------- slice + review report ------------->|
 |            |<------------------ COACH_READY -------------------|
 |<------------------- one question per turn ---------------------|
 |------------------ your answers and decisions ----------------->|
 |            |<-------------- GATE_STATUS report ----------------|
 |            |--- ACCEPTED_EDITS --->|             |             |
```

In the diagram, `supervisor` is `comprehension_gate_supervisor` and `coach` is `comprehension_gate_coach`. The supervisor sends `ACCEPTED_EDITS` to the Developer and your `REJECT_FALSE_POSITIVE` reasons to the Reviewer. If nothing is left to change or to dispute, it starts the next slice. If a blocking finding is still open after 3 review rounds, it stops and reports to you.

## Prerequisites

- A clone of this repository that contains this example, and `uv`. The `cao-code-coach` skill first ships here, so an older global `cao` does not seed it. Run every `cao` command below with `uv run`, from the root of this clone.
- tmux (`tmux -V`), and Claude Code installed and logged in. This example targets Claude Code only.
- Keep `CAO_ENABLE_SENDER_ID_INJECTION` at its default (`true`), so `send_message` includes the `[Message from terminal <id>. ...]` line that `comprehension_gate_supervisor` checks on `GATE_STATUS` callbacks.
- A git project with a small coding task.
- The built-in `developer` and `reviewer` need no install. They run on the provider of the supervisor.

## Run it

1. In a first terminal, at the root of this clone, install CAO and start a server with a new, empty CAO home. If another `cao-server` already runs, first run `export CAO_API_PORT=9890` in this terminal and in the second one.

   ```bash
   uv sync
   CAO_HOME_DIR="$(mktemp -d)" && export CAO_HOME_DIR && echo "$CAO_HOME_DIR" && uv run cao-server
   ```

   CAO keeps its profiles, context copies, skills, and database in `CAO_HOME_DIR`, so the temporary home keeps your own out of this example. On start, the server seeds the bundled skills into it. The `&&` chain starts the server only after `mktemp` succeeds: with an empty `CAO_HOME_DIR`, CAO uses your own CAO home.

2. In a second terminal, at the root of this clone, use the same CAO home, check the skill, and install the two profiles:

   ```bash
   export CAO_HOME_DIR=<the path that the first terminal printed>
   uv run cao skills list
   PROVIDER=claude_code
   uv run cao install examples/basics/comprehension-gate/comprehension_gate_coach.md --provider $PROVIDER
   uv run cao install examples/basics/comprehension-gate/comprehension_gate_supervisor.md --provider $PROVIDER
   ```

   The list must show `cao-code-coach`. If it does not, `comprehension_gate_coach` stops at its first step.

3. In the second terminal, launch the supervisor on your project. CAO attaches this terminal to the new tmux session.

   ```bash
   PROJECT="$(cd <your-project> && pwd)" &&
   uv run cao launch --agents comprehension_gate_supervisor --provider $PROVIDER --working-directory "$PROJECT" --session-name cao-comprehension-gate
   ```

   The `&&` stops the launch if `cd` fails, so the agents never start in this clone. If a tmux session named `cao-comprehension-gate` already exists, the launch fails: pick an unused name that starts with `cao-`, and use it in `--session-name` here and in Clean up step 1.

4. Give the supervisor a small task, for example `Add input validation to parse_config, with tests.`

## Work with the coach

1. When the supervisor says that the coach is ready, press `Ctrl+b`, then `w`, and select the `comprehension_gate_coach-` window.
2. Answer each question in your own words. After each feedback turn, reply `continue` to get the next question. The coach certifies you only at a score of 3 or more in each of its 4 areas.
3. Decide each Reviewer finding: `ACCEPT`, `REJECT_FALSE_POSITIVE`, or `MODIFY`.
4. Go back to the supervisor window. The supervisor goes on when the coach report arrives.

- For a purely mechanical slice (a lockfile, a rename), type `SKIP_GATE: <reason>` in the coach window.
- To waive the gate, type `I waive the gate for this slice.` in the supervisor window. The supervisor closes the coach with `delete_terminal` and sends the open Round-1 blocking findings to the Developer, or starts the next slice if none is open.

## Clean up

1. Detach from tmux (`Ctrl+b`, then `d`). Then, in the second terminal, stop the session that your own launch in Run it step 3 created. If you picked another name there, use it in place of `cao-comprehension-gate`. Never stop a name whose launch failed because it was already in use. If no launch succeeded, skip this step.

   ```bash
   uv run cao shutdown --session cao-comprehension-gate
   ```

   Take the name from your own launch command, not from `cao session list`: that list shows every `cao-` tmux session on this machine, also those of another CAO server.

2. Stop `cao-server` with `Ctrl+C` in the first terminal. Then remove the temporary CAO home in that terminal:

   ```bash
   rm -rf -- "${CAO_HOME_DIR:?}"
   ```

For Claude Code, `cao install` writes only into `CAO_HOME_DIR`: the profile copy in `agent-store/` and the context copy in `agent-context/`. So step 2 removes every copy, and no stale profile stays loadable. At launch, CAO can also set `skipDangerousModePermissionPrompt` in `~/.claude/settings.json`. That is a Claude Code setting, not an agent copy, and this cleanup leaves it.

## Tool enforcement

- On Claude Code, CAO blocks the tools that the `reviewer` role does not grant: the shell, file writes, `WebFetch`, and `WebSearch`.
- These native blocks skip MCP tools, and the role grants all of `@cao-mcp-server`. So "call only `load_skill` and `send_message`" is a prompt rule on every provider.
- On a soft-enforcement provider, such as Codex, every limit in these profiles is a prompt rule.
- Do not add `allowedTools` to `comprehension_gate_coach.md`, and do not launch with `--yolo`. Both can remove the role limits.

See [Tool Restrictions](../tool-restrictions/README.md) and [Provider Enforcement](../../../docs/tool-restrictions.md#provider-enforcement).
