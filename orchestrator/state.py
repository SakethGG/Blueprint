"""The orchestrator's record of a project: design/run_state.json.

A stage's record holds what the orchestrator saw, never what an agent claimed:

  state          running | failed | unproven | passed | reopened
  attempts       failed checks since the stage was last started fresh
  inputs_digest  digest of the stage's depends_on when it passed
  snapshot       the spec when the stage was briefed, with the fields of each
                 stage judged beside it since (for the contract check)
  feedback       what the agent must fix on its next attempt

The status shown to the user is derived from the record and the current spec:

  waiting            a stage it needs has not passed
  ready              never run (or reset), and everything it needs has passed
  running            briefed; waiting for `check`
  repair             its last check failed; brief it again with the feedback
  unproven           its last check was NOT CHECKED (an external gate is pending
                     or something could not be judged): hand in the results
  needs_user         failed MAX_ATTEMPTS checks: a person decides
  awaiting_approval  stage 3, ready for the user's approve or change
  stale              it passed, but something it depends on changed since
  passed             it passed and nothing it depends on has changed
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

from orchestrator import pipeline

MAX_ATTEMPTS = 3
ACTIVE = ("running", "unproven")  # briefed and not yet judged
TO_BRIEF = ("ready", "repair", "stale")


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


class RunState:
    def __init__(self, project: Path):
        self.project = project
        self.path = project / "design" / "run_state.json"
        self.data: dict[str, Any] = {"version": 1, "stages": {}, "events": []}
        if self.path.exists():
            self.data = json.loads(self.path.read_text())

    # -- persistence ---------------------------------------------------------
    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.data, indent=2) + "\n")

    def record(self, sid: str) -> dict[str, Any]:
        return self.data["stages"].setdefault(sid, {"state": "ready", "attempts": 0})

    def has(self, sid: str) -> bool:
        return sid in self.data["stages"]

    def log(self, stage: str, event: str, **detail: Any) -> None:
        self.data["events"].append({"time": now(), "stage": stage, "event": event, **detail})

    # -- status --------------------------------------------------------------
    def statuses(self, spec: dict) -> dict[str, str]:
        out: dict[str, str] = {}
        for s in pipeline.STAGES:
            out[s.id] = self._status(s, spec, out)
        return out

    def _status(self, s: pipeline.Stage, spec: dict, done: dict[str, str]) -> str:
        if any(done.get(n) != "passed" for n in s.needs):
            return "waiting"
        rec = self.data["stages"].get(s.id)
        if rec is None:
            return "awaiting_approval" if s.human else "ready"
        state = rec.get("state", "ready")
        if state == "passed":
            if rec.get("inputs_digest") == pipeline.digest(spec, self.project, s.depends_on):
                return "passed"
            return "awaiting_approval" if s.human else "stale"
        if s.human:
            return "awaiting_approval"
        if rec.get("attempts", 0) >= MAX_ATTEMPTS:
            return "needs_user"
        return {"running": "running", "unproven": "unproven", "failed": "repair", "reopened": "repair"}.get(state, "ready")

    def next_actions(self, spec: dict) -> list[tuple[str, str]]:
        """(stage, what to do) for every stage that can move now."""
        acts = []
        for sid, st in self.statuses(spec).items():
            if st in TO_BRIEF:
                acts.append((sid, "brief"))
            elif st in ("running", "unproven"):
                acts.append((sid, "check"))
            elif st == "awaiting_approval":
                acts.append((sid, "approve"))
            elif st == "needs_user":
                acts.append((sid, "user"))
        return acts

    # -- transitions ---------------------------------------------------------
    def start(self, sid: str, spec: dict, fresh: bool) -> dict:
        rec = self.record(sid)
        if fresh:
            rec["attempts"] = 0
            rec.pop("feedback", None)
            rec.pop("confirmations", None)  # a person's check holds for one run of the stage
        rec["state"] = "running"
        rec["started"] = now()
        rec["snapshot"] = spec
        self.log(sid, "briefed", attempt=rec.get("attempts", 0) + 1)
        return rec

    def hand_over(self, sid: str, spec: dict) -> None:
        """An active stage is about to be judged or sent back, which closes its fields. The stages running beside it were
        briefed before it wrote them, so their snapshots get what it wrote: only a later change counts against them.
        A stage that still waits for this one gets nothing. Its brief is out of date, and it needs a new one."""
        st = self.statuses(spec)
        if st[sid] not in ACTIVE:
            return
        for other, status in st.items():
            snapshot = self.data["stages"].get(other, {}).get("snapshot")
            if other != sid and status in ACTIVE and snapshot is not None:
                for path in pipeline.stage(sid).writes:
                    pipeline.copy_path(spec, snapshot, path)

    def passed(self, sid: str, spec: dict, **detail: Any) -> None:
        self.hand_over(sid, spec)
        rec = self.record(sid)
        s = pipeline.stage(sid)
        rec.update(state="passed", passed_at=now(), inputs_digest=pipeline.digest(spec, self.project, s.depends_on))
        rec.pop("feedback", None)
        rec.pop("snapshot", None)
        self.log(sid, "passed", **detail)

    def failed(self, sid: str, feedback: str, spec: dict | None = None, **detail: Any) -> None:
        """`spec` is None when it can't be read."""
        if spec is not None:
            self.hand_over(sid, spec)
        rec = self.record(sid)
        rec["attempts"] = rec.get("attempts", 0) + 1
        rec.update(state="failed", feedback=feedback)
        self.log(sid, "failed", attempt=rec["attempts"], **detail)

    def unproven(self, sid: str, feedback: str, **detail: Any) -> None:
        rec = self.record(sid)
        rec.update(state="unproven", feedback=feedback)
        self.log(sid, "not_checked", **detail)

    def reopen(self, sid: str, feedback: str, by: str, spec: dict) -> None:
        """Send a stage back with new work: the user's change, or an accepted change request."""
        self.hand_over(sid, spec)
        rec = self.record(sid)
        rec.update(state="reopened", attempts=0, feedback=feedback)
        rec.pop("snapshot", None)
        self.log(sid, "reopened", by=by, feedback=feedback)

    def reset(self, sid: str, spec: dict, by: str = "user") -> None:
        self.hand_over(sid, spec)
        rec = self.record(sid)
        rec["attempts"] = 0
        if rec.get("state") != "passed":
            rec["state"] = "failed" if rec.get("feedback") else "ready"
        self.log(sid, "reset", by=by)

    def running_writes(self, spec: dict, also: str) -> list[str]:
        """Fields any briefed-and-unjudged stage may write, plus `also`'s own."""
        st = self.statuses(spec)
        ids = {sid for sid, v in st.items() if v in ACTIVE} | {also}
        out: list[str] = list(pipeline.ALWAYS_WRITABLE)
        for sid in ids:
            out += pipeline.stage(sid).writes
        return out

    def total_cost(self) -> float:
        return round(sum(e.get("cost_usd") or 0 for e in self.data["events"]), 4)
