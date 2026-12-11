from ai_hub.providers import classify_task


def test_task_classifier_routes_coding():
    assert classify_task("Debug this Python script and fix the API bug") == "coding"


def test_task_classifier_routes_research():
    assert classify_task("Search PubMed for recent research papers") == "research"


def test_task_classifier_routes_reasoning():
    assert classify_task("Analyze the results and evaluate the strategy") == "reasoning"


def test_task_classifier_has_general_fallback():
    assert classify_task("Write a short thank-you note") == "general"


def test_workflow_validation_rejects_unknown_action():
    import pytest
    from ai_hub.workflow import validate_steps

    with pytest.raises(ValueError, match="Unsupported action"):
        validate_steps([{"action": "run_shell"}])


def test_workflow_validation_caps_steps():
    import pytest
    from ai_hub.workflow import validate_steps, MAX_STEPS

    with pytest.raises(ValueError, match="limited"):
        validate_steps([{"action": "wait", "seconds": 0}] * (MAX_STEPS + 1))


def test_workflow_confirmation_is_not_counted_as_completed(monkeypatch):
    import ai_hub.workflow as workflow

    monkeypatch.setattr(workflow, "_run_step", lambda *_args: {"confirmation_required": True})
    result = workflow.run_workflow([{"action": "click"}, {"action": "wait", "seconds": 1}], save_report=False)
    assert result["status"] == "partial_or_paused"
    assert result["completed_steps"] == 0
    assert result["results"][0]["status"] == "needs_confirmation"
