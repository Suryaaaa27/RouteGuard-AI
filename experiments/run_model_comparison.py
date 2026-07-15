import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.agents.incident_agent import incident_agent
from src.agents.route_agent import route_agent
from src.models.model_adapters import (
    OpenAIModelAdapter,
    QwenModelAdapter,
)
from src.workflow import create_initial_state


RESULTS_DIRECTORY = (
    PROJECT_ROOT
    / "experiments"
    / "results"
)

MODEL_RESULTS_FILE = (
    RESULTS_DIRECTORY
    / "model_comparison_results.json"
)

MODEL_SUMMARY_FILE = (
    RESULTS_DIRECTORY
    / "model_comparison_summary.csv"
)


def prepare_decision_state(
    telemetry_alert: str,
) -> Dict[str, Any]:
    """
    Run deterministic preprocessing so every model receives
    identical incident state and route alternatives.
    """

    state = create_initial_state(
        telemetry_alert=telemetry_alert
    )

    state.update(
        incident_agent(state)
    )

    state.update(
        route_agent(state)
    )

    return state


def validate_model_decision(
    decision: Dict[str, Any],
    route_options: List[Dict[str, Any]],
    severity: str,
) -> Dict[str, Any]:
    """
    Validate model output against available routes and policies.
    """

    selected_route_id = decision.get(
        "selected_route_id"
    )

    selected_route = next(
        (
            route
            for route in route_options
            if route["route_id"] == selected_route_id
        ),
        None,
    )

    if selected_route is None:
        return {
            "valid_route": False,
            "policy_compliant": False,
        }

    delay_limits = {
        "CRITICAL": 2.5,
        "HIGH": 3.0,
        "MEDIUM": 5.0,
        "LOW": 8.0,
    }

    delay_limit = delay_limits.get(
        severity,
        8.0,
    )

    policy_compliant = (
        selected_route["reliability_score"] >= 0.85
        and selected_route[
            "estimated_delay_hours"
        ] <= delay_limit
    )

    return {
        "valid_route": True,
        "policy_compliant": policy_compliant,
    }


def run_adapter(
    adapter,
    state: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Execute and validate one model adapter.
    """

    try:
        result = adapter.generate_decision(
            severity=state["severity"],
            route_options=state["route_options"],
        )

        validation = validate_model_decision(
            decision=result["decision"],
            route_options=state["route_options"],
            severity=state["severity"],
        )

        return {
            **result,
            **validation,
            "status": "success",
        }

    except Exception as exc:
        return {
            "model_family": getattr(
                adapter,
                "model_family",
                "unknown",
            ),
            "model_name": getattr(
                adapter,
                "model_name",
                "unknown",
            ),
            "decision": None,
            "latency_ms": None,
            "valid_route": False,
            "policy_compliant": False,
            "status": "error",
            "error": str(exc),
        }


def main() -> None:
    telemetry_alert = (
        "Carrier TRK-204 delayed by 8 hours due to "
        "highway closure. Shipment priority: HIGH. "
        "Destination: Delhi."
    )

    state = prepare_decision_state(
        telemetry_alert=telemetry_alert
    )

    adapters = []

    try:
        adapters.append(
            OpenAIModelAdapter()
        )
    except Exception as exc:
        print(
            "OpenAI adapter unavailable:",
            str(exc),
        )

    try:
        adapters.append(
            QwenModelAdapter()
        )
    except Exception as exc:
        print(
            "Qwen adapter unavailable:",
            str(exc),
        )

    if not adapters:
        print(
            "No model adapters were available."
        )
        return

    results = []

    for adapter in adapters:
        print(
            f"\nRunning model: "
            f"{adapter.model_name}"
        )

        result = run_adapter(
            adapter=adapter,
            state=state,
        )

        results.append(result)

        print(
            json.dumps(
                result,
                indent=2,
            )
        )

    RESULTS_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        MODEL_RESULTS_FILE,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            results,
            file,
            indent=2,
        )

    summary = pd.DataFrame(
        [
            {
                "model_family": result[
                    "model_family"
                ],
                "model_name": result[
                    "model_name"
                ],
                "status": result["status"],
                "selected_route_id": (
                    result.get("decision")
                    or {}
                ).get("selected_route_id"),
                "valid_route": result[
                    "valid_route"
                ],
                "policy_compliant": result[
                    "policy_compliant"
                ],
                "latency_ms": result[
                    "latency_ms"
                ],
            }
            for result in results
        ]
    )

    summary.to_csv(
        MODEL_SUMMARY_FILE,
        index=False,
    )

    print(
        "\nModel comparison artifacts saved."
    )


if __name__ == "__main__":
    main()