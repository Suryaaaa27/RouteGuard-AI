from datetime import datetime, timezone
from typing import Any, Dict

from src.state import RouteGuardState


MAX_EXECUTION_RETRIES = 2


def execute_carrier_reroute(
    route: Dict[str, Any],
    attempt_number: int,
) -> Dict[str, Any]:
    """
    Simulated carrier rerouting execution tool.

    In a production environment, this function could integrate
    with:
    - Transportation Management Systems (TMS)
    - Carrier booking APIs
    - Dispatch systems
    - Shipment orchestration platforms

    ALT-202 intentionally fails on the first execution attempt.
    This deterministic failure allows the POC to demonstrate
    autonomous error recovery and self-healing behaviour.
    """

    route_id = route["route_id"]

    if route_id == "ALT-202" and attempt_number == 1:
        return {
            "success": False,
            "status": "TEMPORARY_FAILURE",
            "message": (
                "Carrier booking service temporarily unavailable."
            ),
            "booking_reference": None,
            "retryable": True,
        }

    booking_reference = (
        f"RG-{route_id}-{attempt_number:02d}"
    )

    return {
        "success": True,
        "status": "REROUTED",
        "message": (
            f"Shipment successfully rerouted through "
            f"{route['carrier']} using route {route_id}."
        ),
        "booking_reference": booking_reference,
        "retryable": False,
    }


def execution_agent(
    state: RouteGuardState,
) -> Dict[str, Any]:
    """
    LangGraph autonomous execution node.

    Responsibilities:
    1. Read the route selected by the Decision Agent.
    2. Invoke the carrier rerouting tool.
    3. Detect execution failures.
    4. Update retry metadata for workflow recovery.
    5. Record the execution trajectory.

    Retry routing itself is controlled by workflow.py.
    """

    selected_route = state.get("selected_route")

    trajectory = list(state.get("trajectory", []))
    errors = list(state.get("errors", []))
    retry_count = state.get("retry_count", 0)

    if selected_route is None:
        error_message = (
            "Execution skipped because no route was selected."
        )

        errors.append(error_message)

        trajectory.append(
            {
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "agent": "execution_agent",
                "action": "execute_carrier_reroute",
                "tool": "execute_carrier_reroute",
                "tool_input": None,
                "output": None,
                "status": "error",
                "error": error_message,
            }
        )

        return {
            "execution_status": "FAILED",
            "execution_message": error_message,
            "errors": errors,
            "trajectory": trajectory,
        }

    try:
        attempt_number = retry_count + 1

        execution_result = execute_carrier_reroute(
            route=selected_route,
            attempt_number=attempt_number,
        )

        if execution_result["success"]:
            trajectory.append(
                {
                    "timestamp": datetime.now(
                        timezone.utc
                    ).isoformat(),
                    "agent": "execution_agent",
                    "action": "execute_carrier_reroute",
                    "tool": "execute_carrier_reroute",
                    "tool_input": {
                        "route_id": selected_route["route_id"],
                        "carrier": selected_route["carrier"],
                        "attempt_number": attempt_number,
                    },
                    "output": execution_result,
                    "status": "success",
                }
            )

            return {
                "execution_status": "SUCCESS",
                "execution_message": (
                    execution_result["message"]
                ),
                "trajectory": trajectory,
            }

        error_message = execution_result["message"]

        errors.append(error_message)

        trajectory.append(
            {
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "agent": "execution_agent",
                "action": "execute_carrier_reroute",
                "tool": "execute_carrier_reroute",
                "tool_input": {
                    "route_id": selected_route["route_id"],
                    "carrier": selected_route["carrier"],
                    "attempt_number": attempt_number,
                },
                "output": execution_result,
                "status": "error",
                "error": error_message,
                "recovery": {
                    "retryable": execution_result["retryable"],
                    "current_retry_count": retry_count,
                    "maximum_retries": MAX_EXECUTION_RETRIES,
                },
            }
        )

        if (
            execution_result["retryable"]
            and retry_count < MAX_EXECUTION_RETRIES
        ):
            return {
                "execution_status": "RETRY_REQUIRED",
                "execution_message": error_message,
                "retry_count": retry_count + 1,
                "errors": errors,
                "trajectory": trajectory,
            }

        return {
            "execution_status": "FAILED",
            "execution_message": error_message,
            "errors": errors,
            "trajectory": trajectory,
        }

    except Exception as exc:
        error_message = (
            f"Execution process failed: {str(exc)}"
        )

        errors.append(error_message)

        trajectory.append(
            {
                "timestamp": datetime.now(
                    timezone.utc
                ).isoformat(),
                "agent": "execution_agent",
                "action": "execute_carrier_reroute",
                "tool": "execute_carrier_reroute",
                "tool_input": {
                    "route_id": selected_route.get(
                        "route_id"
                    ),
                },
                "output": None,
                "status": "error",
                "error": error_message,
                "recovery": {
                    "retryable": False,
                    "current_retry_count": retry_count,
                    "maximum_retries": MAX_EXECUTION_RETRIES,
                },
            }
        )

        return {
            "execution_status": "FAILED",
            "execution_message": error_message,
            "errors": errors,
            "trajectory": trajectory,
        }