"""Run a stage agent with the Claude Agent SDK (pip install claude-agent-sdk).

The SDK is imported only when a stage actually runs, so the rest of the
orchestrator works without it. Each agent:

  - gets Claude Code's system prompt with the stage brief appended
  - works in the project folder and may read the Blueprint repo (rules, skills,
    gates, thirdparty references) and run its calculators
  - runs in `dontAsk` mode: only the tools listed for its stage are allowed,
    anything else is refused rather than prompted for
  - loads no user or project settings, so runs are reproducible
  - gets KiCAD-MCP-Server when its stage uses it, with that stage's toolboxes
    and operating mode from workflows.yaml
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from orchestrator import pipeline

REPO = Path(__file__).resolve().parent.parent
KICAD_ENTRY = REPO / "thirdparty" / "KiCAD-MCP-Server" / "dist" / "index.js"
DEFAULT_MODEL = "claude-opus-5-6"
DEFAULT_MAX_TURNS = 200

BASE_TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "TodoWrite",
              "Bash(python -m gates.*)", "Bash(python3 -m gates.*)",
              "Bash(python -m generators.*)", "Bash(python3 -m generators.*)",
              "Bash(python -m calc)", "Bash(python -m calc *)", "Bash(python3 -m calc)", "Bash(python3 -m calc *)",
              "Bash(mkdir *)", "Bash(ls *)"]
COMMAND_TOOLS = {
    "cad": ["Bash(cad *)"],
    "pio": ["Bash(pio *)", "Bash(platformio *)"],
}


class RunnerError(Exception):
    """The agent could not be started."""


def kicad_server(kc: dict) -> dict:
    env = {"NODE_ENV": "production", "KICAD_MCP_TOOLBOXES": kc["toolboxes"],
           "KICAD_MCP_OPERATING_MODE": kc["operating_mode"]}
    if os.environ.get("KICAD_PYTHON"):
        env["KICAD_PYTHON"] = os.environ["KICAD_PYTHON"]
    return {"type": "stdio", "command": "node", "args": [str(KICAD_ENTRY)], "env": env}


def option_kwargs(project: Path, sid: str, brief: str, kicad: dict | None,
                  model: str = DEFAULT_MODEL, max_turns: int = DEFAULT_MAX_TURNS) -> dict[str, Any]:
    """The ClaudeAgentOptions arguments for a stage, as plain data (testable without the SDK)."""
    s = pipeline.stage(sid)
    tools = list(BASE_TOOLS)
    for c in s.commands:
        tools += COMMAND_TOOLS.get(c, [])
    if s.web:
        tools += ["WebSearch", "WebFetch"]
    mcp: dict[str, Any] = {}
    if kicad:
        if KICAD_ENTRY.exists():
            mcp["kicad"] = kicad_server(kicad)
            tools.append("mcp__kicad")
        elif not kicad.get("optional"):
            raise RunnerError(f"stage {sid} needs KiCAD-MCP-Server, but {KICAD_ENTRY} is missing: run "
                              "scripts/setup_thirdparty.sh and build the server (integrations/kicad-mcp/README.md)")
    return {
        "system_prompt": {"type": "preset", "preset": "claude_code", "append": brief},
        "cwd": str(project),
        "add_dirs": [str(REPO)],
        "allowed_tools": tools,
        "permission_mode": "dontAsk",
        "setting_sources": [],
        "mcp_servers": mcp,
        "env": {"PYTHONPATH": str(REPO)},  # so `python -m gates.<name>` works from the project folder
        "model": model,
        "max_turns": max_turns,
    }


async def run_stage(project: Path, sid: str, brief: str, kicad: dict | None, model: str = DEFAULT_MODEL,
                    max_turns: int = DEFAULT_MAX_TURNS, echo: bool = True) -> dict[str, Any]:
    """Run one stage agent to the end. Returns what the SDK reported: cost, turns, errors."""
    try:
        from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, query
    except ImportError as e:
        raise RunnerError("the agent runner needs the Claude Agent SDK: pip install claude-agent-sdk") from e

    options = ClaudeAgentOptions(**option_kwargs(project, sid, brief, kicad, model, max_turns))
    prompt = (f"Do stage {sid} ({pipeline.stage(sid).name}) for this project, following the brief in your "
              "system prompt. Write your work to the project files and the spec.")
    out: dict[str, Any] = {"is_error": True, "subtype": "no_result", "cost_usd": None, "turns": 0}
    async for message in query(prompt=prompt, options=options):
        if echo and isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock) and block.text.strip():
                    print(f"  [{sid}] {block.text.strip()[:400]}")
        elif isinstance(message, ResultMessage):
            out = {"is_error": message.is_error, "subtype": message.subtype, "cost_usd": message.total_cost_usd,
                   "turns": message.num_turns, "session_id": message.session_id,
                   "result": (message.result or "")[-2000:], "errors": message.errors}
    return out
