"""Build a stage agent's brief from the repo's prompts, rules and workflows.

The brief is everything the agent gets: the master prompt, its stage prompt
from prompts/agents.md, the rule packs workflows.yaml selects for the
project's workflow (inlined, since rules come first), the upstream references
to read, the gates it must pass and how to hand in external results, the
fields it may write, open change requests, and the feedback from its last
failed check.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from gates.common import domain, part_process, workflow
from gates.run import gates_for
from orchestrator import pipeline

REPO = Path(__file__).resolve().parent.parent
MASTER = REPO / "prompts" / "master_prompt.md"
AGENTS = REPO / "prompts" / "agents.md"
EXTERNAL_DIR = "design/external"


def text_blocks(markdown: str) -> list[str]:
    return [m.group(1).rstrip() for m in re.finditer(r"```text\n(.*?)```", markdown, re.S)]


def demote(markdown: str, levels: int) -> str:
    """Push every heading down so an inlined file nests under the brief's own sections."""
    out, fenced = [], False
    for line in markdown.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and re.match(r"#{1,6} ", line):
            line = "#" * levels + line
        out.append(line)
    return "\n".join(out)


def stage_prompt(sid: str, agents_md: str | None = None) -> str:
    """The ```text block under the '## <sid>. ' heading of agents.md."""
    md = agents_md if agents_md is not None else AGENTS.read_text()
    m = re.search(rf"^## {re.escape(sid)}\. .*?$(.*?)(?=^## |\Z)", md, re.S | re.M)
    if not m:
        raise KeyError(f"prompts/agents.md has no section for stage {sid}")
    blocks = text_blocks(m.group(1))
    if not blocks:
        raise KeyError(f"prompts/agents.md stage {sid} has no ```text block")
    return blocks[0]


def processes(spec: dict) -> list[str]:
    wf = workflow(spec)
    procs = {wf["mechanical_process"]} | {part_process(spec, p) for p in (spec.get("mechanical") or {}).get("parts") or []}
    return sorted(procs)


def options_for(wf_file: dict, spec: dict, family: str) -> list[tuple[str, dict]]:
    """(option, entry) for each workflow option of a pack family in use."""
    if family in ("firmware", "sourcing", "guide", "architecture", "proofs"):
        return [(family, wf_file.get(family) or {})]
    if family == "domain":
        dom = domain(spec)
        return [(dom, (wf_file.get("domains") or {}).get(dom) or {})]
    if family == "mechanical":
        table = wf_file.get("mechanical_process") or {}
        return [(p, table.get(p) or {}) for p in processes(spec)]
    mode = workflow(spec)["electronics_mode"]
    return [(mode, (wf_file.get("electronics_mode") or {}).get(mode) or {})]


def rule_packs(wf_file: dict, spec: dict, sid: str) -> list[str]:
    out: list[str] = []
    for family in pipeline.stage(sid).packs:
        for _, entry in options_for(wf_file, spec, family):
            for r in entry.get("rules") or []:
                if r not in out:
                    out.append(r)
    return out


def upstream_refs(wf_file: dict, spec: dict, sid: str) -> list[str]:
    if sid not in ("4b", "6"):
        return []
    out: list[str] = []
    for _, entry in options_for(wf_file, spec, "mechanical"):
        for r in entry.get("upstream") or []:
            if r not in out:
                out.append(r)
    return out


def kicad_config(wf_file: dict, spec: dict, sid: str) -> dict | None:
    """The KiCAD-MCP-Server toolboxes and mode for this stage, if it uses the server."""
    if sid == "9":
        cfg = (wf_file.get("shared") or {}).get(9) or (wf_file.get("shared") or {}).get("9") or {}
        if workflow(spec)["electronics_mode"] != "custom_pcb":
            return None
        return {"toolboxes": "core", "operating_mode": (cfg.get("kicad_mcp") or {}).get("operating_mode", "readonly"),
                "optional": False}
    _, entry = options_for(wf_file, spec, "electronics")[0]
    for key, sec in (entry.get("stages") or {}).items():
        if str(key) == sid and (sec or {}).get("kicad_mcp"):
            km = sec["kicad_mcp"]
            return {"toolboxes": km.get("toolboxes", "core"), "operating_mode": km.get("operating_mode", "write"),
                    "optional": entry.get("backend", "").startswith("none")}
    return None


def build(project: Path, spec: dict, wf_file: dict, sid: str, attempt: int, feedback: str | None,
          headless: bool = False) -> str:
    s = pipeline.stage(sid)
    wf = workflow(spec)
    master = "\n\n".join(text_blocks(MASTER.read_text()))
    parts: list[str] = []
    parts.append(f"# Blueprint brief: stage {sid}, {s.name}\n\n"
                 f"Project: {spec.get('meta', {}).get('name') or project.name} ({project})\n"
                 f"Attempt: {attempt} of 3\n"
                 f"Workflow: mechanical_process = {wf['mechanical_process']}"
                 f"{' (parts use: ' + ', '.join(processes(spec)) + ')' if len(processes(spec)) > 1 else ''}"
                 f", electronics_mode = {wf['electronics_mode']}\n")
    parts.append("## Master prompt\n\n```text\n" + master + "\n```")
    parts.append(f"## Your stage\n\nFollow only the IF branches that match the workflow above.\n\n```text\n{stage_prompt(sid)}\n```")

    if feedback:
        parts.append("## Fix this first\n\nYour last attempt did not pass. The orchestrator saw:\n\n"
                     f"```text\n{feedback.strip()[-6000:]}\n```\n\n"
                     "Fix the cause, not the check. Read the rule each finding names.")

    packs = rule_packs(wf_file, spec, sid)
    if packs:
        body = [f"## Rule packs\n\nThese rules apply to this stage (R15). Cite rule ids in your decisions. "
                "\"Your rules\" sections win over Blueprint defaults (R16)."]
        for p in packs:
            f = REPO / p
            text = demote(f.read_text().strip(), 2) if f.exists() else f"### {p}\n\n(missing)"
            body.append(f"<!-- {p} -->\n{text}")
        parts.append("\n\n".join(body))

    refs = upstream_refs(wf_file, spec, sid)
    if refs:
        parts.append("## Upstream references\n\nRead these before you model. They are reference only: never edit "
                     "anything under thirdparty/ (R16).\n\n" + "\n".join(f"- {REPO / r}" for r in refs))

    kc = kicad_config(wf_file, spec, sid)
    if kc:
        parts.append(f"## KiCAD-MCP-Server\n\nThe `kicad` MCP server runs with toolboxes `{kc['toolboxes']}` in "
                     f"`{kc['operating_mode']}` mode." + (" It is optional for this stage." if kc["optional"] else ""))

    gates = gates_for(wf_file, spec, sid)
    if gates:
        lines = ["## Gates\n\nThe stage is done when these pass, not when you say so (R14). The orchestrator runs "
                 "the script gates itself after you finish."]
        external = []
        for _, g in gates:
            how = g.get("script") or g.get("tool") or g.get("run")
            opt = " (optional)" if g.get("optional") else ""
            lines.append(f"- `{g['id']}`{opt}: {how}. Pass when: {g.get('pass', '')}")
            if not g.get("script"):
                external.append(g["id"])
        if external:
            lines.append(
                f"\nYou run {', '.join('`' + e + '`' for e in external)} yourself. Save each tool's full output "
                f"under logs/ and record the result in `{EXTERNAL_DIR}/{sid}.json`:\n\n"
                "```json\n" + json.dumps({e: {"exit": 0, "log": f"logs/{sid}_{e}.txt"} for e in external}, indent=2)
                + "\n```\n\nUse the tool's real exit code: 0 passed, 1 failed, 3 could not be judged. A result "
                "without the tool's output is not evidence.")
        parts.append("\n".join(lines))

    writes = list(s.writes) + list(pipeline.ALWAYS_WRITABLE)
    parts.append("## The spec\n\n"
                 f"Read and update `{project / 'design' / 'design_spec.json'}` (schema: "
                 f"`{REPO / 'spec' / 'design_spec.schema.json'}`). Keep it valid JSON that matches the schema.\n\n"
                 f"You may change only: {', '.join('`' + w + '`' for w in writes)}. To change anything else, append "
                 "to `change_requests` (`from`, `field`, `proposed`, `reason`, `status: \"open\"`) and work with "
                 "the current value. A change outside your fields fails the stage.")

    crs = [(i, c) for i, c in enumerate(spec.get("change_requests") or [])
           if c.get("field") and c.get("status") in ("open", "accepted")
           and pipeline.owner_of(c["field"]) == sid]
    if crs:
        parts.append("## Change requests for your fields\n\n" + "\n".join(
            f"- #{i} [{c['status']}] `{c['field']}` -> {json.dumps(c.get('proposed'))} from stage {c.get('from', '?')}: "
            f"{c.get('reason', '')}" for i, c in crs) +
            "\n\nDo the accepted ones and set their status to \"done\". Leave open ones to the orchestrator.")

    if sid == "9":
        parts.append(f"## Evidence\n\nThe gate log is `{project / 'design' / 'gate_log.json'}`; the orchestrator's "
                     f"run log is `{project / 'design' / 'run_state.json'}`.")

    if sid == "1":
        unanswered = [q for q in (spec.get("intake") or {}).get("questions") or [] if q.get("answer") in (None, "")]
        asked = bool((spec.get("intake") or {}).get("questions"))
        if not asked:
            parts.append("## Your questions\n\nYou can't ask the user directly. Write your one round of questions "
                         "(at most 5, the two workflow choices among them) to `intake.questions`, each with `topic`, "
                         "`question`, `why` and `recommended`, and `answer: null`. Write your draft requirements and "
                         "workflow from your recommendations, then stop: the orchestrator asks the user and runs you "
                         "again with the answers.")
        elif unanswered:
            parts.append("## Your questions\n\nThe user hasn't answered " + ", ".join(q["id"] for q in unanswered)
                         + " yet. Stop: the orchestrator asks the user.")
        else:
            parts.append("## The user's answers\n\nEvery question in `intake.questions` is answered. Finish the "
                         "requirements, the workflow and the assumptions from the answers; don't ask again (R13).")

    scripts = [Path(g["script"]).stem for _, g in gates if g.get("script")]
    selfcheck = ""
    if scripts:
        selfcheck = (f"Check your work as you go with a single gate (the Blueprint repo, {REPO}, is on PYTHONPATH): "
                     + ", ".join(f"`python -m gates.{n} --spec {project / 'design' / 'design_spec.json'}`" for n in scripts)
                     + ". ")
    parts.append("## When you finish\n\n" + selfcheck +
                 "Do not run gates.run or write design/gate_log.json: the orchestrator checks the stage when you "
                 "stop. Stop when your work is written.")
    return "\n\n".join(parts) + "\n"
