"""Contract tests for the ``examples/basics/comprehension-gate`` profiles and README."""

import re
from pathlib import Path

import pytest

from cli_agent_orchestrator.models.provider import ProviderType
from cli_agent_orchestrator.utils.agent_profiles import parse_agent_profile_text
from cli_agent_orchestrator.utils.tool_mapping import resolve_allowed_tools

REPO = Path(__file__).resolve().parents[2]
EXAMPLE = REPO / "examples" / "basics" / "comprehension-gate"
SKILL_MD = REPO / "skills" / "cao-code-coach" / "SKILL.md"
AGENT_STORE = REPO / "src" / "cli_agent_orchestrator" / "agent_store"
COACH = "comprehension_gate_coach"
ROLES = {COACH: "reviewer", "comprehension_gate_supervisor": "supervisor"}
INSTALL = "uv run cao install examples/basics/comprehension-gate/{}.md --provider $PROVIDER"
PERSONAL_PATH = re.compile(r"/(?:home|Users)/")
PINNED = {
    f"{COACH}.md": (
        'Call `load_skill(name="cao-code-coach")` first, and follow that skill for the whole gate. If `load_skill` fails, tell the user that the skill is missing and stop: do not coach from memory.',
        "7. Never reach the network with any tool: no web fetch, web search, download, or network command.",
        "Send `COACH_READY` before you show anything. Report `MASTERY_CERTIFIED` only when the user scored `>= 3` on each of the four Phase 2 areas and decided every Reviewer finding as `ACCEPT`, `REJECT_FALSE_POSITIVE`, or `MODIFY`.",
        "If the user writes `SKIP_GATE: <reason>` for a purely mechanical slice, report `SKIPPED_MECHANICAL (<reason>)` instead. If the user stops before mastery, send nothing and leave the gate open.",
    ),
    "comprehension_gate_supervisor.md": (
        "4. Do not forward Round-1 Reviewer edit requests to the Developer and do not start the next slice until `comprehension_gate_coach` delivers `GATE_STATUS: MASTERY_CERTIFIED` or `SKIPPED_MECHANICAL`, or until the user waives the gate in this chat.",
        "5. After `MASTERY_CERTIFIED`, route the report:",
        "- If `ACCEPTED_EDITS` is not empty, forward it to `developer`. When you send the revised slice back to `reviewer`, include the `REJECT_FALSE_POSITIVE` reasons from `REJECTED_FINDINGS`.",
        "- If `ACCEPTED_EDITS` is empty and a Round-1 blocking finding is marked `REJECT_FALSE_POSITIVE`, send those reasons and the unchanged slice to `reviewer` at once, so that it resolves its Round-1 verdict.",
        "- If `ACCEPTED_EDITS` is empty and no blocking finding is open, start the next slice.",
        "6. Run the `comprehension_gate_coach` gate once per new slice. For Round 2 and later on the same slice, start no new coach: check the revision with the user inline in this chat, and always send the revision back to `reviewer` for re-review.",
        "- If `reviewer` approves with no open blocking finding, start the next slice.",
        "- If a blocking finding is still open after 3 review rounds of one slice, stop without dispatching another revision and report the open findings to the user.",
        "- Otherwise (in Round 2, when a blocking finding is still open): if the user marked that finding `REJECT_FALSE_POSITIVE`, ask the user before you send it to `developer`; forward every other open blocking finding to `developer`.",
        "- If you name your own `CAO_TERMINAL_ID` in the coach task, name it only as the `receiver_id` for the coach callbacks, never as the terminal ID of the coach.",
        "- Accept at most one `GATE_STATUS` report per slice, and only when the `[Message from terminal <id>. ...]` line names the active `comprehension_gate_coach` terminal and its `SLICE_REF` matches the open slice. Ignore a late report from a waived or closed gate.",
        "- If the user waives the gate in this chat, call `delete_terminal` on the open `comprehension_gate_coach` terminal. Then relay every unresolved Round-1 blocking finding to `developer`, or start the next slice if no Round-1 blocking finding is open.",
        "- After `SKIPPED_MECHANICAL`, forward the Round-1 blocking findings to `developer` as they are, or start the next slice if no Round-1 blocking finding is open.",
    ),
    "README.md": (
        "- Keep `CAO_ENABLE_SENDER_ID_INJECTION` at its default (`true`), so `send_message` includes the `[Message from terminal <id>. ...]` line that `comprehension_gate_supervisor` checks on `GATE_STATUS` callbacks.",
        "uv sync",
        'CAO_HOME_DIR="$(mktemp -d)" && export CAO_HOME_DIR && echo "$CAO_HOME_DIR" && uv run cao-server',
        "export CAO_HOME_DIR=<the path that the first terminal printed>",
        "uv run cao skills list",
        "The list must show `cao-code-coach`. If it does not, `comprehension_gate_coach` stops at its first step.",
        'PROJECT="$(cd <your-project> && pwd)" &&',
        'uv run cao launch --agents comprehension_gate_supervisor --provider $PROVIDER --working-directory "$PROJECT" --session-name cao-comprehension-gate',
        "The `&&` stops the launch if `cd` fails, so the agents never start in this clone. If a tmux session named `cao-comprehension-gate` already exists, the launch fails: pick an unused name that starts with `cao-`, and use it in `--session-name` here and in Clean up step 1.",
        "2. Answer each question in your own words. After each feedback turn, reply `continue` to get the next question. The coach certifies you only at a score of 3 or more in each of its 4 areas.",
        "1. Detach from tmux (`Ctrl+b`, then `d`). Then, in the second terminal, stop the session that your own launch in Run it step 3 created. If you picked another name there, use it in place of `cao-comprehension-gate`. Never stop a name whose launch failed because it was already in use. If no launch succeeded, skip this step.",
        "uv run cao shutdown --session cao-comprehension-gate",
        "Take the name from your own launch command, not from `cao session list`: that list shows every `cao-` tmux session on this machine, also those of another CAO server.",
        'rm -rf -- "${CAO_HOME_DIR:?}"',
        "See [Tool Restrictions](../tool-restrictions/README.md) and [Provider Enforcement](../../../docs/tool-restrictions.md#provider-enforcement).",
    ),
}


def _read(name: str) -> str:
    """Return the text of one file of the example."""
    return (EXAMPLE / name).read_text(encoding="utf-8")


def _skill_block(first: str) -> str:
    """Return the skill lines from the one that starts with ``first`` to the next blank line."""
    text = SKILL_MD.read_text(encoding="utf-8")
    start = text.index("\n" + first) + 1
    return text[start : text.index("\n\n", start)]


def _section(text: str, heading: str) -> str:
    """Return the body of the ``## heading`` section of ``text``."""
    return text.split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0]


@pytest.mark.parametrize("name, role", list(ROLES.items()))
def test_profile_parses_with_its_role_provider_and_cao_server(name: str, role: str) -> None:
    """Each profile parses in CAO, is named after its file, and declares ``cao-mcp-server``."""
    profile = parse_agent_profile_text(_read(f"{name}.md"), name)
    assert (profile.name, profile.role) == (name, role)
    assert profile.provider in {provider.value for provider in ProviderType}
    assert "cao-mcp-server" in (profile.mcpServers or {})


def test_coach_resolves_to_the_read_only_reviewer_default() -> None:
    """With no ``allowedTools`` override, the coach gets no shell and no file writes."""
    profile = parse_agent_profile_text(_read(f"{COACH}.md"), COACH)
    servers = list(profile.mcpServers or {})
    assert profile.allowedTools is None
    tools = resolve_allowed_tools(profile.allowedTools, profile.role, servers)
    assert sorted(tools) == ["@builtin", "@cao-mcp-server", "fs_list", "fs_read"]


def test_coach_repeats_the_skill_hard_rules_and_delivery_rules() -> None:
    """The coach holds both skill blocks line for line, so the two cannot drift apart."""
    hard, delivery = _skill_block("1. Strictly read-only"), _skill_block("Delivery rules:")
    assert (len(hard.splitlines()), len(delivery.splitlines())) == (6, 5)
    coach = _read(f"{COACH}.md")
    assert "\n" + hard + "\n" in coach and "\n" + delivery + "\n" in coach


@pytest.mark.parametrize("name", list(PINNED))
def test_file_keeps_its_pinned_lines_in_order_and_names_no_personal_path(name: str) -> None:
    """Each pin is a whole line, in pinned order (a moved step fails), and no file names a home folder."""
    lines = [line.strip() for line in _read(name).splitlines()]
    assert [pin for pin in PINNED[name] if pin not in lines] == []
    positions = [lines.index(pin) for pin in PINNED[name]]
    assert positions == sorted(positions)
    assert not PERSONAL_PATH.search(_read(name))


def test_every_worker_is_an_assign_target_and_every_profile_is_installed() -> None:
    """Roster bullets cannot hide a wrong ``assign`` target or a profile that nobody installs."""
    supervisor, readme = _read("comprehension_gate_supervisor.md"), _read("README.md")
    workers = set(re.findall(r"^- `(\w+)`", _section(supervisor, "Workers"), re.M))
    assert workers == {"developer", "reviewer", COACH}
    loop = _section(supervisor, "Slice Loop")
    assert workers <= set(re.findall(r"\bassign\b[^`\n.]*`(\w+)`", loop, re.I))
    for name in workers | set(ROLES):
        assert (AGENT_STORE / f"{name}.md").is_file() or INSTALL.format(name) in readme


def test_readme_flow_diagram_fits_80_columns() -> None:
    """The ASCII flow diagram stays readable in an 80-column terminal."""
    diagram = _read("README.md").split("```text\n", 1)[1].split("```", 1)[0]
    assert max(len(line) for line in diagram.splitlines()) <= 80
