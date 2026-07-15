import json
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.workflow import run_workflow


SCENARIO_FILE = (
    PROJECT_ROOT
    / "experiments"
    / "test_scenarios.json"
)

RESULTS_DIRECTORY = (
    PROJECT_ROOT
    / "experiments"
    / "results"
)

BASELINE_RESULTS_FILE = (
    RESULTS_DIRECTORY
    / "baseline_results.json"
)

BASELINE_SUMMARY_FILE = (
    RESULTS_DIRECTORY
    / "baseline_summary.csv"
)


def load_scenarios() -> List[Dict[str, Any]]:
    """
    Load reproducible benchmark scenarios.
    """

    with open(
        SCENARIO_FILE,
        "r",
        encoding="utf-8",
    ) as file:
        data = json.load(file)

    return data["scenarios"]


def validate_expected_output(
    scenario: Dict[str, Any],
    final_state: Dict[str, Any],
) -> Dict[str, bool]:
    """
    Compare workflow outputs against scenario expectations.
    """

    return {
        "incident_type_correct": (
            final_state.get("incident_type")
            == scenario["expected_incident_type"]
        ),
        "severity_correct": (
            final_state.get("severity")
            == scenario["expected_severity"]
        ),
        "autonomous_recovery_success": (
            final_state.get("execution_status")
            == "SUCCESS"
        ),
    }


def build_result_record(
    scenario: Dict[str, Any],
    final_state: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Convert a complete workflow state into a benchmark record.
    """

    evaluation = (
        final_state.get("evaluation_results")
        or {}
    )

    metrics = evaluation.get("metrics", {})

    validation = validate_expected_output(
        scenario=scenario,
        final_state=final_state,
    )

    return {
        "scenario_id": scenario["scenario_id"],
        "scenario_name": scenario["name"],
        "telemetry_alert": (
            scenario["telemetry_alert"]
        ),
        "incident_type": final_state.get(
            "incident_type"
        ),
        "severity": final_state.get("severity"),
        "affected_carrier": final_state.get(
            "affected_carrier"
        ),
        "selected_route": (
            final_state.get("selected_route")
            or {}
        ).get("route_id"),
        "execution_status": final_state.get(
            "execution_status"
        ),
        "retry_count": final_state.get(
            "retry_count",
            0,
        ),
        "trajectory_length": evaluation.get(
            "trajectory_length"
        ),
        "trajectory_score": evaluation.get(
            "trajectory_score"
        ),
        "intermediate_reasoning_score": (
            metrics.get(
                "intermediate_reasoning",
                {},
            ).get("score")
        ),
        "tool_calling_accuracy": (
            metrics.get(
                "tool_calling_accuracy",
                {},
            ).get("score")
        ),
        "error_recovery_score": (
            metrics.get(
                "error_recovery",
                {},
            ).get("score")
        ),
        "state_consistency_score": (
            metrics.get(
                "state_consistency",
                {},
            ).get("score")
        ),
        "agent_sequence_score": (
            metrics.get(
                "agent_sequence",
                {},
            ).get("score")
        ),
        "task_success_score": (
            metrics.get(
                "task_success",
                {},
            ).get("score")
        ),
        "validation": validation,
        "errors": final_state.get("errors", []),
        "trajectory": deepcopy(
            final_state.get("trajectory", [])
        ),
    }


def run_baseline_experiment() -> List[Dict[str, Any]]:
    """
    Execute every benchmark scenario through RouteGuard AI.
    """

    scenarios = load_scenarios()

    experiment_results = []

    for scenario in scenarios:
        print(
            "\n"
            + "=" * 70
        )

        print(
            f"Running {scenario['scenario_id']}: "
            f"{scenario['name']}"
        )

        print("=" * 70)

        final_state = run_workflow(
            telemetry_alert=(
                scenario["telemetry_alert"]
            )
        )

        result = build_result_record(
            scenario=scenario,
            final_state=final_state,
        )

        experiment_results.append(result)

        print(
            "Incident Type:",
            result["incident_type"],
        )

        print(
            "Severity:",
            result["severity"],
        )

        print(
            "Selected Route:",
            result["selected_route"],
        )

        print(
            "Execution Status:",
            result["execution_status"],
        )

        print(
            "Retry Count:",
            result["retry_count"],
        )

        print(
            "Trajectory Score:",
            result["trajectory_score"],
        )

    return experiment_results


def save_json_results(
    results: List[Dict[str, Any]],
) -> None:
    """
    Save complete trajectory records for research analysis.
    """

    RESULTS_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        BASELINE_RESULTS_FILE,
        "w",
        encoding="utf-8",
    ) as file:
        json.dump(
            results,
            file,
            indent=2,
        )


def save_summary_csv(
    results: List[Dict[str, Any]],
) -> pd.DataFrame:
    """
    Save a compact experiment summary.
    """

    summary_records = []

    for result in results:
        summary_records.append(
            {
                "scenario_id": result[
                    "scenario_id"
                ],
                "scenario_name": result[
                    "scenario_name"
                ],
                "incident_type": result[
                    "incident_type"
                ],
                "severity": result["severity"],
                "selected_route": result[
                    "selected_route"
                ],
                "execution_status": result[
                    "execution_status"
                ],
                "retry_count": result[
                    "retry_count"
                ],
                "trajectory_length": result[
                    "trajectory_length"
                ],
                "trajectory_score": result[
                    "trajectory_score"
                ],
                "reasoning_score": result[
                    "intermediate_reasoning_score"
                ],
                "tool_accuracy": result[
                    "tool_calling_accuracy"
                ],
                "recovery_score": result[
                    "error_recovery_score"
                ],
                "state_consistency": result[
                    "state_consistency_score"
                ],
                "task_success": result[
                    "task_success_score"
                ],
            }
        )

    dataframe = pd.DataFrame(summary_records)

    dataframe.to_csv(
        BASELINE_SUMMARY_FILE,
        index=False,
    )

    return dataframe


def print_aggregate_results(
    dataframe: pd.DataFrame,
) -> None:
    """
    Print aggregate baseline metrics.
    """

    print(
        "\n"
        + "=" * 70
    )

    print(
        "ROUTEGUARD AI - BASELINE EXPERIMENT SUMMARY"
    )

    print("=" * 70)

    print(
        dataframe.to_string(
            index=False
        )
    )

    print(
        "\nAggregate Metrics"
    )

    print("-" * 70)

    metric_columns = [
        "trajectory_score",
        "reasoning_score",
        "tool_accuracy",
        "recovery_score",
        "state_consistency",
        "task_success",
    ]

    for column in metric_columns:
        mean_score = dataframe[column].mean()

        print(
            f"{column}: "
            f"{mean_score:.3f}"
        )


def main() -> None:
    """
    Run the complete RouteGuard baseline experiment.
    """

    results = run_baseline_experiment()

    save_json_results(
        results=results
    )

    dataframe = save_summary_csv(
        results=results
    )

    print_aggregate_results(
        dataframe=dataframe
    )

    print(
        "\nResults saved to:"
    )

    print(
        BASELINE_RESULTS_FILE
    )

    print(
        BASELINE_SUMMARY_FILE
    )


if __name__ == "__main__":
    main()