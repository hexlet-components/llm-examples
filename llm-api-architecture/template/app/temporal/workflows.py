"""CardWorkflow: extract → (generate → critique)* → сигнал оператора → финал.

Правила детерминизма workflow-кода:
- никаких datetime.now / random / HTTP / чтения конфига — только логика;
- все side-effects — в activities (app/temporal/activities.py);
- таймауты и лимиты — константы модуля, не settings (конфиг меняется
  между реплеями и ломает воспроизведение истории).

Песочница воркфлоу запрещает тяжёлые импорты, поэтому app.schemas
и activities проходят через workflow.unsafe.imports_passed_through().
"""
import json
from datetime import timedelta

from temporalio import workflow

with workflow.unsafe.imports_passed_through():
    from app.schemas import CritiqueReport
    from app.temporal.activities import (
        critique_activity,
        extract_activity,
        generate_activity,
    )

ACTIVITY_TIMEOUT = timedelta(seconds=300)


@workflow.defn
class CardWorkflow:
    def __init__(self) -> None:
        self._status = "starting"
        self._human_decision: str | None = None

    @workflow.run
    async def run(self, supplier_text: str, max_attempts: int = 3) -> str:
        # TODO(шаг 4):
        # 1) self._status = "extracting"; facts_json = await workflow.execute_activity(
        #        extract_activity, supplier_text, start_to_close_timeout=ACTIVITY_TIMEOUT)
        # 2) цикл до max_attempts: generate_activity(args=[facts_json, feedback-json-или-None])
        #        → critique_activity(args=[facts_json, draft_json]) → CritiqueReport...
        #        approve → break; иначе feedback = report.issues.
        #        Обновляй self._status = f"generating (attempt {n})" / "critiquing ..." для query.
        #    ВНИМАНИЕ: аргументы ТОЛЬКО через args=[...]; позиционный кортеж (a, b)
        #    передаётся как ОДИН аргумент — готча из практики §4.
        # 3) self._status = "awaiting human decision";
        #    await workflow.wait_condition(lambda: self._human_decision is not None)
        # 4) self._status = "completed" или "rejected by human"; return draft_json
        raise NotImplementedError("run")

    @workflow.signal
    def approve(self) -> None:
        # TODO(шаг 4): self._human_decision = "approve"
        raise NotImplementedError("approve")

    @workflow.signal
    def request_changes(self) -> None:
        # TODO(шаг 4): self._human_decision = "regenerate"
        raise NotImplementedError("request_changes")

    @workflow.query
    def current_status(self) -> str:
        return self._status
