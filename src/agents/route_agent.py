from datetime import datetime, timezone
from typing import Any, Dict, List

from src.state import RouteGuardState


def search_alternative_routes(
    affected_carrier: str,
    incident_type: str,
) -> List[Dict[str, Any]]:
    """
    Simulated logistics routing tool.

    In a production system, this function would call:
    - Carrier management APIs
    - Transportation Management Systems (TMS)
    - GPS/traffic APIs
    - Carrier availability services

    The POC intentionally uses deterministic mock data so the
    workflow is reproducible during evaluation.
    """

    route_database = [
        {
            "route_id": "ALT-101",
            "carrier": "NORTHSTAR-12",
            "estimated_delay_hours": 2.0,
            "additional_cost_usd": 180.0,
            "reliability_score": 0.94,
            "route_status": "AVAILABLE",
            "route_type": "ROAD",
        },
        {
            "route_id": "ALT-202",
            "carrier": "RAPIDLOG-08",
            "estimated_delay_hours": 1.5,
            "additional_cost_usd": 260.0,
            "reliability_score": 0.97,
            "route_status": "AVAILABLE",
            "route_type": "ROAD",
        },
        {
            "route_id": "ALT-303",
            "carrier": "FREIGHTX-31",
            "estimated_delay_hours": 3.0,
            "additional_cost_usd": 90.0,
            "reliability_score": 0.88,
            "route_status": "AVAILABLE",
            "route_type": "ROAD",
        },
        {
            "route_id": "ALT-404",
            "carrier": affected_carrier,
            "estimated_delay_hours": 7.0,
            "additional_cost_usd": 40.0,
            "reliability_score": 0.62,
            "route_status": "DEGRADED",
            "route_type": "ROAD",
        },
    ]

    if incident_type == "WEATHER_DISRUPTION":
        route_database.append(
            {
                "route_id": "ALT-505",
                "carrier": "AIRFREIGHT-09",
                "estimated_delay_hours": 1.0,
                "additional_cost_usd": 620.0,
                "reliability_score": 0.91,
                "route_status": "AVAILABLE",
                "route_type": "AIR",
            }
        )

    return route_database


def _filter_routes(
    routes: List[Dict[str, Any]],
    affected_carrier: str,
) -> List[Dict[str, Any]]:
    """
    Remove degraded, unavailable, and affected-carrier routes.
    """

    return [
        route
        for route in routes
        if route["route_status"] == "AVAILABLE"
        and route["carrier"] != affected_carrier
    ]


def _calculate_route_score(route: Dict[str, Any]) -> float:
    """
    Calculate a normalized route utility score.

    Higher reliability improves the score.
    Higher delay and additional cost reduce the score.

    This scoring function makes the route planning process
    observable and reproducible.
    """

    reliability_component = route["reliability_score"] * 100
    delay_penalty = route["estimated_delay_hours"] * 12
    cost_penalty = route["additional_cost_usd"] / 20

    score = (
        reliability_component
        - delay_penalty
        - cost_penalty
    )

    return round(score, 2)


def route_agent(state: RouteGuardState) -> Dict[str, Any]:
    """
    LangGraph route planning node.

    Responsibilities:
    1. Invoke the route discovery tool.
    2. Filter invalid alternatives.
    3. Score available routes.
    4. Rank routes by operational utility.
    5. Record tool usage in the trajectory.
    """

    affected_carrier = state.get("affected_carrier") or "UNKNOWN"
    incident_type = state.get("incident_type") or "UNKNOWN_DISRUPTION"

    trajectory = list(state.get("trajectory", []))
    errors = list(state.get("errors", []))

    try:
        discovered_routes = search_alternative_routes(
            affected_carrier=affected_carrier,
            incident_type=incident_type,
        )

        valid_routes = _filter_routes(
            routes=discovered_routes,
            affected_carrier=affected_carrier,
        )

        scored_routes = []

        for route in valid_routes:
            scored_route = route.copy()
            scored_route["utility_score"] = _calculate_route_score(route)
            scored_routes.append(scored_route)

        ranked_routes = sorted(
            scored_routes,
            key=lambda route: route["utility_score"],
            reverse=True,
        )

        trajectory.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": "route_agent",
                "action": "search_and_rank_alternative_routes",
                "tool": "search_alternative_routes",
                "tool_input": {
                    "affected_carrier": affected_carrier,
                    "incident_type": incident_type,
                },
                "tool_output_count": len(discovered_routes),
                "output": {
                    "valid_route_count": len(ranked_routes),
                    "ranked_route_ids": [
                        route["route_id"]
                        for route in ranked_routes
                    ],
                },
                "status": "success",
            }
        )

        return {
            "route_options": ranked_routes,
            "trajectory": trajectory,
        }

    except Exception as exc:
        error_message = f"Route planning failed: {str(exc)}"

        errors.append(error_message)

        trajectory.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": "route_agent",
                "action": "search_and_rank_alternative_routes",
                "tool": "search_alternative_routes",
                "tool_input": {
                    "affected_carrier": affected_carrier,
                    "incident_type": incident_type,
                },
                "output": None,
                "status": "error",
                "error": error_message,
            }
        )

        return {
            "route_options": [],
            "errors": errors,
            "trajectory": trajectory,
        }