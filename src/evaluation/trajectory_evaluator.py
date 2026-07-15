from typing import Any, Dict, List

from src.state import RouteGuardState


EXPECTED_AGENT_SEQUENCE = [
    "incident_agent",
    "route_agent",
    "decision_agent",
    "execution_agent",
]

EXPECTED_TOOLS = {
    "route_agent": "search_alternative_routes",
    "execution_agent": "execute_carrier_reroute",
}


def _score_agent_sequence(
    trajectory: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluate whether the expected workflow stages were visited.

    Repeated execution_agent steps are allowed because retries are
    part of the self-healing workflow.
    """

    observed_agents = [
        step.get("agent")
        for step in trajectory
        if step.get("agent")
    ]

    missing_agents = [
        agent
        for agent in EXPECTED_AGENT_SEQUENCE
        if agent not in observed_agents
    ]

    score = (
        len(EXPECTED_AGENT_SEQUENCE) - len(missing_agents)
    ) / len(EXPECTED_AGENT_SEQUENCE)

    return {
        "score": round(score, 3),
        "observed_agents": observed_agents,
        "missing_agents": missing_agents,
    }


def _score_tool_calling_accuracy(
    trajectory: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluate whether tool-enabled agents invoked the expected tools.

    This is a structural tool-calling metric. In a larger benchmark,
    argument correctness can also be compared against a scenario-level
    reference trajectory.
    """

    checks = []

    for agent_name, expected_tool in EXPECTED_TOOLS.items():
        agent_steps = [
            step
            for step in trajectory
            if step.get("agent") == agent_name
        ]

        if not agent_steps:
            checks.append(
                {
                    "agent": agent_name,
                    "expected_tool": expected_tool,
                    "correct": False,
                    "reason": "Agent step missing.",
                }
            )
            continue

        correct = all(
            step.get("tool") == expected_tool
            for step in agent_steps
        )

        checks.append(
            {
                "agent": agent_name,
                "expected_tool": expected_tool,
                "observed_tools": [
                    step.get("tool")
                    for step in agent_steps
                ],
                "correct": correct,
            }
        )

    correct_calls = sum(
        1 for check in checks if check["correct"]
    )

    score = correct_calls / len(EXPECTED_TOOLS)

    return {
        "score": round(score, 3),
        "checks": checks,
    }


def _score_intermediate_reasoning(
    trajectory: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluate the presence and completeness of observable intermediate
    decision reasoning.

    The evaluator checks whether the decision step exposes:
    - policy delay limit
    - minimum reliability constraint
    - candidate routes
    - selection strategy

    This is a process-completeness proxy rather than a semantic judge.
    """

    decision_steps = [
        step
        for step in trajectory
        if step.get("agent") == "decision_agent"
    ]

    if not decision_steps:
        return {
            "score": 0.0,
            "reason": "Decision trajectory missing.",
        }

    reasoning = decision_steps[-1].get("reasoning", {})

    expected_fields = [
        "delay_limit_hours",
        "minimum_reliability",
        "policy_compliant_routes",
        "selection_strategy",
    ]

    present_fields = [
        field
        for field in expected_fields
        if field in reasoning
    ]

    score = len(present_fields) / len(expected_fields)

    return {
        "score": round(score, 3),
        "expected_fields": expected_fields,
        "present_fields": present_fields,
        "missing_fields": [
            field
            for field in expected_fields
            if field not in reasoning
        ],
    }


def _score_state_consistency(
    state: RouteGuardState,
) -> Dict[str, Any]:
    """
    Check consistency between the decision state and final execution.

    A successfully executed workflow should contain a selected route.
    The execution trajectory should reference the same route ID.
    """

    selected_route = state.get("selected_route")
    execution_status = state.get("execution_status")
    trajectory = state.get("trajectory", [])

    consistency_checks = []

    consistency_checks.append(
        {
            "check": "successful_execution_has_selected_route",
            "passed": not (
                execution_status == "SUCCESS"
                and selected_route is None
            ),
        }
    )

    execution_steps = [
        step
        for step in trajectory
        if step.get("agent") == "execution_agent"
    ]

    if selected_route and execution_steps:
        expected_route_id = selected_route.get("route_id")

        route_ids = [
            step.get("tool_input", {}).get("route_id")
            for step in execution_steps
            if step.get("tool_input")
        ]

        consistency_checks.append(
            {
                "check": "execution_uses_selected_route",
                "passed": all(
                    route_id == expected_route_id
                    for route_id in route_ids
                ),
                "expected_route_id": expected_route_id,
                "observed_route_ids": route_ids,
            }
        )

    passed_checks = sum(
        1
        for check in consistency_checks
        if check["passed"]
    )

    score = passed_checks / len(consistency_checks)

    return {
        "score": round(score, 3),
        "checks": consistency_checks,
    }


def _score_error_recovery(
    state: RouteGuardState,
) -> Dict[str, Any]:
    """
    Evaluate recovery from intermediate execution failures.

    The metric distinguishes:
    - no failure occurred
    - failure occurred and was recovered
    - failure occurred and remained unresolved
    """

    trajectory = state.get("trajectory", [])

    error_steps = [
        step
        for step in trajectory
        if step.get("status") == "error"
    ]

    retryable_failures = [
        step
        for step in error_steps
        if step.get("recovery", {}).get("retryable")
    ]

    if not error_steps:
        return {
            "score": 1.0,
            "recovery_observed": False,
            "reason": "No intermediate failure occurred.",
        }

    if (
        retryable_failures
        and state.get("execution_status") == "SUCCESS"
    ):
        return {
            "score": 1.0,
            "recovery_observed": True,
            "retryable_failure_count": len(
                retryable_failures
            ),
            "reason": (
                "Retryable failure was autonomously recovered."
            ),
        }

    return {
        "score": 0.0,
        "recovery_observed": bool(retryable_failures),
        "retryable_failure_count": len(
            retryable_failures
        ),
        "reason": (
            "Workflow contained unresolved execution errors."
        ),
    }


def _score_task_success(
    state: RouteGuardState,
) -> Dict[str, Any]:
    """
    Evaluate final autonomous rerouting success.
    """

    success = state.get("execution_status") == "SUCCESS"

    return {
        "score": 1.0 if success else 0.0,
        "execution_status": state.get(
            "execution_status"
        ),
        "success": success,
    }


def evaluate_trajectory(
    state: RouteGuardState,
) -> Dict[str, Any]:
    """
    Run the complete trajectory-based evaluation.

    Metric weights:
    - Intermediate reasoning: 25%
    - Tool-calling accuracy: 20%
    - Error recovery: 20%
    - State consistency: 15%
    - Agent sequence coverage: 10%
    - Final task success: 10%

    Process metrics receive 90% of the total evaluation weight,
    intentionally reducing over-reliance on final-answer success.
    """

    trajectory = state.get("trajectory", [])

    agent_sequence = _score_agent_sequence(
        trajectory
    )

    tool_calling = _score_tool_calling_accuracy(
        trajectory
    )

    intermediate_reasoning = (
        _score_intermediate_reasoning(
            trajectory
        )
    )

    state_consistency = _score_state_consistency(
        state
    )

    error_recovery = _score_error_recovery(
        state
    )

    task_success = _score_task_success(
        state
    )

    weights = {
        "intermediate_reasoning": 0.25,
        "tool_calling_accuracy": 0.20,
        "error_recovery": 0.20,
        "state_consistency": 0.15,
        "agent_sequence": 0.10,
        "task_success": 0.10,
    }

    weighted_score = (
        intermediate_reasoning["score"]
        * weights["intermediate_reasoning"]
        + tool_calling["score"]
        * weights["tool_calling_accuracy"]
        + error_recovery["score"]
        * weights["error_recovery"]
        + state_consistency["score"]
        * weights["state_consistency"]
        + agent_sequence["score"]
        * weights["agent_sequence"]
        + task_success["score"]
        * weights["task_success"]
    )

    return {
        "trajectory_score": round(
            weighted_score * 100,
            2,
        ),
        "metrics": {
            "intermediate_reasoning": (
                intermediate_reasoning
            ),
            "tool_calling_accuracy": tool_calling,
            "error_recovery": error_recovery,
            "state_consistency": state_consistency,
            "agent_sequence": agent_sequence,
            "task_success": task_success,
        },
        "trajectory_length": len(trajectory),
        "evaluation_method": (
            "weighted_trajectory_process_evaluation"
        ),
    }


def trajectory_evaluator(
    state: RouteGuardState,
) -> Dict[str, Any]:
    """
    LangGraph evaluator node.

    Adds trajectory evaluation results to the shared state.
    """

    evaluation_results = evaluate_trajectory(state)

    return {
        "evaluation_results": evaluation_results,
    }