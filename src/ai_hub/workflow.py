from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any

from . import browser, desktop, memory
from .config import settings
from .providers import ask, route_task
from .research import research_with_ai
from .search import web_search


ALLOWED_ACTIONS = {
    "ask", "route", "ask_multiple", "search", "research", "open", "click", "type",
    "press", "read", "screenshot", "close_tab", "wait", "desktop_click",
    "desktop_type", "desktop_hotkey", "desktop_screenshot",
}
MAX_STEPS = 50
MAX_WAIT_SECONDS = 20


def validate_steps(steps: list[dict[str, Any]]) -> None:
    if not isinstance(steps, list) or not steps:
        raise ValueError("Workflow must be a non-empty list of steps.")
    if len(steps) > MAX_STEPS:
        raise ValueError(f"Workflow is limited to {MAX_STEPS} steps.")
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            raise ValueError(f"Workflow step {index} must be a JSON object.")
        action = str(step.get("action", "")).strip().lower()
        if action not in ALLOWED_ACTIONS:
            raise ValueError(f"Unsupported action in step {index}: {action or '(missing)'}")


def _required(step: dict[str, Any], key: str, number: int) -> Any:
    value = step.get(key)
    if value is None or value == "":
        raise ValueError(f"Step {number}: '{key}' is required.")
    return value


def _run_step(step: dict[str, Any], number: int) -> dict[str, Any]:
    action = str(step["action"]).lower()
    if action == "ask":
        return ask(str(_required(step, "account", number)), str(_required(step, "question", number)), step.get("system"))
    if action == "route":
        return route_task(str(_required(step, "question", number)), str(step.get("provider", "auto")), step.get("system"))
    if action == "ask_multiple":
        from .providers import ask_all
        return {"results": ask_all(str(_required(step, "question", number)), step.get("system"))}
    if action == "search":
        return web_search(str(_required(step, "query", number)), int(step.get("max_results", 5)))
    if action == "research":
        return research_with_ai(str(_required(step, "query", number)), str(step.get("provider", "auto")), int(step.get("max_results", 5)))
    if action == "open":
        return browser.browser.open_tab(str(_required(step, "tab", number)), str(_required(step, "url", number)))
    if action == "click":
        return browser.browser.click(str(_required(step, "tab", number)), str(_required(step, "selector", number)), confirm_action=bool(step.get("confirm_action", False)))
    if action == "type":
        return browser.browser.fill(str(_required(step, "tab", number)), str(_required(step, "selector", number)), str(_required(step, "text", number)))
    if action == "press":
        return browser.browser.press(str(_required(step, "tab", number)), str(_required(step, "selector", number)), str(_required(step, "key", number)), confirm_action=bool(step.get("confirm_action", False)))
    if action == "read":
        return browser.browser.page_text(str(_required(step, "tab", number)), int(step.get("max_chars", 12000)))
    if action == "screenshot":
        return browser.browser.screenshot(str(_required(step, "tab", number)), str(step.get("filename", "screenshot.png")))
    if action == "close_tab":
        return browser.browser.close_tab(str(_required(step, "tab", number)))
    if action == "wait":
        seconds = float(_required(step, "seconds", number))
        if seconds < 0 or seconds > MAX_WAIT_SECONDS:
            raise ValueError(f"Step {number}: wait must be between 0 and {MAX_WAIT_SECONDS} seconds.")
        time.sleep(seconds)
        return {"waited_seconds": seconds}
    if action == "desktop_click":
        if not step.get("confirm_action", False):
            raise PermissionError(f"Step {number}: desktop actions require confirm_action=true.")
        return desktop.click(int(_required(step, "x", number)), int(_required(step, "y", number)))
    if action == "desktop_type":
        if not step.get("confirm_action", False):
            raise PermissionError(f"Step {number}: desktop actions require confirm_action=true.")
        return desktop.type_text(str(_required(step, "text", number)))
    if action == "desktop_hotkey":
        if not step.get("confirm_action", False):
            raise PermissionError(f"Step {number}: desktop actions require confirm_action=true.")
        keys = _required(step, "keys", number)
        if not isinstance(keys, list):
            raise ValueError(f"Step {number}: keys must be a JSON array.")
        return desktop.hotkey([str(key) for key in keys])
    if action == "desktop_screenshot":
        if not step.get("confirm_action", False):
            raise PermissionError(f"Step {number}: desktop actions require confirm_action=true.")
        return desktop.screenshot(str(step.get("filename", "desktop.png")))
    raise ValueError(f"Unsupported action: {action}")


def run_workflow(steps: list[dict[str, Any]], save_report: bool = True) -> dict[str, Any]:
    validate_steps(steps)
    task = memory.start_task(
        title=f"Workflow with {len(steps)} steps", category="workflow",
        strategy="Sequential validated workflow; review confirmation gates and outputs.",
        tags=[str(step.get("action", "unknown")) for step in steps],
    )
    results: list[dict[str, Any]] = []
    for number, step in enumerate(steps, start=1):
        action = str(step["action"]).lower()
        try:
            result = _run_step(step, number)
            if result.get("confirmation_required"):
                results.append({"step": number, "action": action, "status": "needs_confirmation", "result": result})
                break
            results.append({"step": number, "action": action, "status": "success", "result": result})
        except Exception as exc:
            results.append({"step": number, "action": action, "status": "error", "error": f"{type(exc).__name__}: {exc}"})
            break

    report_path = None
    if save_report:
        settings.results_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = settings.results_dir / f"workflow_{timestamp}.json"
        target.write_text(json.dumps({"steps": steps, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
        report_path = str(target.resolve())
    final_status = "success" if all(item["status"] == "success" for item in results) and len(results) == len(steps) else "partial_or_paused"
    completed = sum(item["status"] == "success" for item in results)
    changes = [f"Step {item['step']}: {item['action']} -> {item['status']}" for item in results]
    memory.finish_task(task["task_id"], "completed" if final_status == "success" else "partial",
                       changes=changes, outcome=f"{completed}/{len(steps)} steps completed; final status: {final_status}.")
    return {"task_id": task["task_id"], "total_steps": len(steps), "completed_steps": completed,
            "status": final_status, "results": results, "report_path": report_path, "memory_recorded": True}
