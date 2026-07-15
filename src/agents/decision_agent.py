from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.state import RouteGuardState


CRITICAL_MAX_DELAY_HOURS = 2.5
HIGH_MAX_DELAY_HOURS = 3.0
MEDIUM_MAX_DELAY_HOURS = 5.0

MIN_RELIABILITY_SCORE = 0.85


def _get_delay_limit(severity: str) -> float:
    """
    Return the maximum acceptable reroute delay based
    on incident severity.

    Higher-severity incidents use stricter recovery targets.
    """

    severity_limits = {
        "CRITICAL": CRITICAL_MAX_DELAY_HOURS,
        "HIGH": HIGH_MAX_DELAY_HOURS,
        "MEDIUM": MEDIUM_MAX_DELAY_HOURS,
    }

    return severity_limits.get(severity, 8.0)


def _filter_policy_compliant_routes(
    routes: List[Dict[str, Any]],
    severity: str,
) -> List[Dict[str, Any]]:
    """
    Apply deterministic business policy constraints before
    a route can be selected.

    A route must:
    1. Meet the minimum reliability requirement.
    2. Stay within the severity-specific delay threshold.
    """

    delay_limit = _get_delay_limit(severity)

    return [
        route
        for route in routes
        if route["reliability_score"] >= MIN_RELIABILITY_SCORE
        and route["estimated_delay_hours"] <= delay_limit
    ]


def _select_best_route(
    routes: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """
    Select the highest-ranked policy-compliant route.

    route_agent already sorts routes by utility score,
    but max() protects this node from relying on upstream
    ordering assumptions.
    """

    if not routes:
        return None

    return max(
        routes,
        key=lambda route: route["utility_score"],
    )


def _build_decision_reason(
    selected_route: Dict[str, Any],
    severity: str,
    candidate_count: int,
) -> str:
    """
    Build an auditable decision explanation.
    """

    return (
        f"Selected route {selected_route['route_id']} from "
        f"{candidate_count} policy-compliant alternatives for a "
        f"{severity} incident. The route provides a utility score of "
        f"{selected_route['utility_score']}, an estimated delay of "
        f"{selected_route['estimated_delay_hours']} hours, and a "
        f"reliability score of {selected_route['reliability_score']}."
    )


def decision_agent(state: RouteGuardState) -> Dict[str, Any]:
    """
    LangGraph decision node.

    Responsibilities:
    1. Inspect ranked route alternatives.
    2. Apply operational policy constraints.
    3. Select the highest-utility valid route.
    4. Produce an auditable decision reason.
    5. Record intermediate decision reasoning.

    The POC uses deterministic policy enforcement so execution
    remains reproducible. The same trajectory can later be given
    to GPT or Qwen for model-based reasoning evaluation.
    """

    severity = state.get("severity") or "UNKNOWN"
    route_options = list(state.get("route_options", []))

    trajectory = list(state.get("trajectory", []))
    errors = list(state.get("errors", []))

    try:
        policy_routes = _filter_policy_compliant_routes(
            routes=route_options,
            severity=severity,
        )

        selected_route = _select_best_route(policy_routes)

        if selected_route is None:
            error_message = (
                "Decision agent found no policy-compliant route."
            )

            errors.append(error_message)

            trajectory.append(
                {
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "agent": "decision_agent",
                    "action": "select_recovery_route",
                    "input": {
                        "severity": severity,
                        "route_count": len(route_options),
                    },
                    "reasoning": {
                        "delay_limit_hours": _get_delay_limit(
                            severity
                        ),
                        "minimum_reliability": (
                            MIN_RELIABILITY_SCORE
                        ),
                        "policy_compliant_routes": [],
                    },
                    "output": None,
                    "status": "error",
                    "error": error_message,
                }
            )

            return {
                "selected_route": None,
                "decision_reason": error_message,
                "errors": errors,
                "trajectory": trajectory,
            }

        decision_reason = _build_decision_reason(
            selected_route=selected_route,
            severity=severity,
            candidate_count=len(policy_routes),
        )

        trajectory.append(
            {
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "agent": "decision_agent",
                "action": "select_recovery_route",
                "input": {
                    "severity": severity,
                    "route_count": len(route_options),
                },
                "reasoning": {
                    "delay_limit_hours": _get_delay_limit(
                        severity
                    ),
                    "minimum_reliability": (
                        MIN_RELIABILITY_SCORE
                    ),
                    "policy_compliant_routes": [
                        route["route_id"]
                        for route in policy_routes
                    ],
                    "selection_strategy": (
                        "maximum_utility_score"
                    ),
                },
                "output": {
                    "selected_route_id": (
                        selected_route["route_id"]
                    ),
                    "selected_carrier": (
                        selected_route["carrier"]
                    ),
                    "utility_score": (
                        selected_route["utility_score"]
                    ),
                },
                "status": "success",
            }
        )

        return {
            "selected_route": selected_route,
            "decision_reason": decision_reason,
            "trajectory": trajectory,
        }

    except Exception as exc:
        error_message = (
            f"Decision process failed: {str(exc)}"
        )

        errors.append(error_message)

        trajectory.append(
            {
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "agent": "decision_agent",
                "action": "select_recovery_route",
                "input": {
                    "severity": severity,
                    "route_count": len(route_options),
                },
                "output": None,
                "status": "error",
                "error": error_message,
            }
        )

        return {
            "selected_route": None,
            "decision_reason": error_message,
            "errors": errors,
            "trajectory": trajectory,
        }