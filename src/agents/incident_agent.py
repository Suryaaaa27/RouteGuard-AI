import re
from datetime import datetime, timezone
from typing import Any, Dict

from src.state import RouteGuardState


def _extract_delay_hours(alert: str) -> float:
    """
    Extract a delay duration from the telemetry alert.

    Supported examples:
    - delayed by 8 hours
    - 90 minute delay
    - delay of 2 hrs
    """

    hour_match = re.search(
        r"(?:delay(?:ed)?(?:\s+by|\s+of)?\s*)?(\d+(?:\.\d+)?)\s*(?:hours?|hrs?)",
        alert,
        re.IGNORECASE,
    )

    if hour_match:
        return float(hour_match.group(1))

    minute_match = re.search(
        r"(?:delay(?:ed)?(?:\s+by|\s+of)?\s*)?(\d+(?:\.\d+)?)\s*(?:minutes?|mins?)",
        alert,
        re.IGNORECASE,
    )

    if minute_match:
        return round(float(minute_match.group(1)) / 60, 2)

    return 0.0


def _extract_carrier(alert: str) -> str:
    """
    Extract a carrier or shipment identifier from the alert.
    """

    patterns = [
        r"\b(?:carrier|shipment|truck|vehicle)\s+([A-Z]{2,10}-\d{2,10})\b",
        r"\b([A-Z]{2,10}-\d{2,10})\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, alert, re.IGNORECASE)

        if match:
            return match.group(1).upper()

    return "UNKNOWN"


def _classify_incident(alert: str) -> str:
    """
    Classify the disruption using telemetry keywords.
    """

    alert_lower = alert.lower()

    incident_rules = {
        "ROAD_CLOSURE": [
            "highway closure",
            "road closure",
            "road closed",
            "route blocked",
        ],
        "VEHICLE_FAILURE": [
            "vehicle failure",
            "truck failure",
            "breakdown",
            "engine failure",
        ],
        "WEATHER_DISRUPTION": [
            "storm",
            "flood",
            "heavy rain",
            "snow",
            "weather",
        ],
        "CARRIER_DELAY": [
            "carrier delay",
            "delayed",
            "delay",
        ],
    }

    for incident_type, keywords in incident_rules.items():
        if any(keyword in alert_lower for keyword in keywords):
            return incident_type

    return "UNKNOWN_DISRUPTION"


def _calculate_severity(
    incident_type: str,
    delay_hours: float,
    alert: str,
) -> str:
    """
    Calculate operational severity from delay, incident type,
    and shipment priority.
    """

    alert_lower = alert.lower()

    high_priority = any(
        keyword in alert_lower
        for keyword in [
            "priority: high",
            "high priority",
            "critical shipment",
            "urgent shipment",
        ]
    )

    critical_incidents = {
        "ROAD_CLOSURE",
        "VEHICLE_FAILURE",
        "WEATHER_DISRUPTION",
    }

    if delay_hours >= 8:
        return "CRITICAL"

    if high_priority and delay_hours >= 4:
        return "CRITICAL"

    if incident_type in critical_incidents and delay_hours >= 4:
        return "HIGH"

    if delay_hours >= 4 or high_priority:
        return "HIGH"

    if delay_hours >= 1:
        return "MEDIUM"

    return "LOW"


def incident_agent(state: RouteGuardState) -> Dict[str, Any]:
    """
    LangGraph node responsible for analyzing telemetry alerts.

    The agent:
    1. Reads the raw telemetry alert.
    2. Extracts operational signals.
    3. Classifies the disruption.
    4. Calculates incident severity.
    5. Records its action in the trajectory.
    """

    alert = state["telemetry_alert"]

    try:
        delay_hours = _extract_delay_hours(alert)
        carrier = _extract_carrier(alert)
        incident_type = _classify_incident(alert)

        severity = _calculate_severity(
            incident_type=incident_type,
            delay_hours=delay_hours,
            alert=alert,
        )

        trajectory = list(state.get("trajectory", []))

        trajectory.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": "incident_agent",
                "action": "analyze_telemetry_alert",
                "input": {
                    "telemetry_alert": alert,
                },
                "output": {
                    "incident_type": incident_type,
                    "severity": severity,
                    "affected_carrier": carrier,
                    "estimated_delay_hours": delay_hours,
                },
                "status": "success",
            }
        )

        return {
            "incident_type": incident_type,
            "severity": severity,
            "affected_carrier": carrier,
            "estimated_delay_hours": delay_hours,
            "trajectory": trajectory,
        }

    except Exception as exc:
        errors = list(state.get("errors", []))
        trajectory = list(state.get("trajectory", []))

        error_message = f"Incident analysis failed: {str(exc)}"

        errors.append(error_message)

        trajectory.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent": "incident_agent",
                "action": "analyze_telemetry_alert",
                "input": {
                    "telemetry_alert": alert,
                },
                "output": None,
                "status": "error",
                "error": error_message,
            }
        )

        return {
            "incident_type": "UNKNOWN_DISRUPTION",
            "severity": "UNKNOWN",
            "affected_carrier": "UNKNOWN",
            "estimated_delay_hours": 0.0,
            "errors": errors,
            "trajectory": trajectory,
        }