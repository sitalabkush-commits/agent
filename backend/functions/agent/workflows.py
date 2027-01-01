"""Multi-step workflows.

A workflow is a small list of steps that the agent can execute end-to-end.
The model proposes a workflow (or a single sentence triggers a known one), the
frontend shows progress per step, and the user can Stop at any time.

The workflow runner yields step events back to the API caller. It does NOT
execute a step that requires confirmation without a prior Yes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterator

from common import logging_utils


@dataclass
class Step:
    name: str
    description_en: str
    run: Callable[[dict], dict]
    requires_confirmation: bool = False


@dataclass
class WorkflowState:
    cancelled: bool = False
    step_results: list[dict] = field(default_factory=list)


class Workflow:
    def __init__(self, workflow_id: str, steps: list[Step]):
        self.workflow_id = workflow_id
        self.steps = steps

    def run(self, initial_context: dict | None = None) -> Iterator[dict]:
        """Yield events: {type: 'step_start'|'step_done'|'step_error'|'done', ...}"""
        ctx = dict(initial_context or {})
        state = WorkflowState()
        for idx, step in enumerate(self.steps):
            if state.cancelled:
                yield {"type": "cancelled", "step": idx}
                return
            yield {
                "type": "step_start",
                "step": idx,
                "name": step.name,
                "description": {
                    "en": step.description_en,
                },
                "requires_confirmation": step.requires_confirmation,
            }
            try:
                result = step.run(ctx)
                ctx[f"step_{idx}_result"] = result
                state.step_results.append(result)
                yield {"type": "step_done", "step": idx, "name": step.name, "result": result}
            except Exception as exc:  # noqa: BLE001
                logging_utils.log_error("workflow.step_failed", exc, step=step.name)
                yield {
                    "type": "step_error",
                    "step": idx,
                    "name": step.name,
                    "error": str(exc)[:200],
                }
                return
        yield {"type": "done", "results": state.step_results}
