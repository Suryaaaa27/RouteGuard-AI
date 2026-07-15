from typing import Literal

from langgraph.graph import END, START, StateGraph

from src.agents.incident_agent import incident_agent
from src.agents.route_agent import route_agent
from src.agents.decision_agent import decision_agent
from src.agents.execution_agent import (
    MAX_EXECUTION_RETRIES,
    execution_agent,
)
from src.evaluation.trajectory_evaluator import (
    trajectory_evaluator,
)
from src.state import RouteGuardState


def execution_router(
    state: RouteGuardState,
) -> Literal["retry_execution", "evaluate"]:
    """
    Conditional routing function for autonomous recovery.

    If the execution tool reports a retryable failure and the
    retry budget has not been exhausted, LangGraph routes the
    workflow back to execution_agent.

    Otherwise, the workflow proceeds to trajectory evaluation.
    """

    execution_status = state.get("execution_status")

    retry_count = state.get("retry_count", 0)

    if (
        execution_status == "RETRY_REQUIRED"
        and retry_count <= MAX_EXECUTION_RETRIES
    ):
        return "retry_execution"

    return "evaluate"


def build_workflow():
    """
    Construct and compile the RouteGuard AI LangGraph workflow.

    Workflow:

    START
      |
      v
    incident_agent
      |
      v
    route_agent
      |
      v
    decision_agent
      |
      v
    execution_agent
      |
      +---- RETRY_REQUIRED ----+
      |                        |
      |                        v
      |                 execution_agent
      |                        |
      +------------------------+
      |
      v
    trajectory_evaluator
      |
      v
    END
    """

    workflow = StateGraph(RouteGuardState)

    workflow.add_node(
        "incident_agent",
        incident_agent,
    )

    workflow.add_node(
        "route_agent",
        route_agent,
    )

    workflow.add_node(
        "decision_agent",
        decision_agent,
    )

    workflow.add_node(
        "execution_agent",
        execution_agent,
    )

    workflow.add_node(
        "trajectory_evaluator",
        trajectory_evaluator,
    )

    workflow.add_edge(
        START,
        "incident_agent",
    )

    workflow.add_edge(
        "incident_agent",
        "route_agent",
    )

    workflow.add_edge(
        "route_agent",
        "decision_agent",
    )

    workflow.add_edge(
        "decision_agent",
        "execution_agent",
    )

    workflow.add_conditional_edges(
        "execution_agent",
        execution_router,
        {
            "retry_execution": "execution_agent",
            "evaluate": "trajectory_evaluator",
        },
    )

    workflow.add_edge(
        "trajectory_evaluator",
        END,
    )

    return workflow.compile()


routeguard_workflow = build_workflow()


def create_initial_state(
    telemetry_alert: str,
) -> RouteGuardState:
    """
    Create the initial shared workflow state.

    Explicit initialization keeps experiments reproducible and
    avoids hidden state between scenario runs.
    """

    return {
        "telemetry_alert": telemetry_alert,
        "incident_type": None,
        "severity": None,
        "affected_carrier": None,
        "estimated_delay_hours": None,
        "route_options": [],
        "selected_route": None,
        "decision_reason": None,
        "execution_status": None,
        "execution_message": None,
        "retry_count": 0,
        "errors": [],
        "trajectory": [],
        "evaluation_results": None,
    }


def run_workflow(
    telemetry_alert: str,
) -> RouteGuardState:
    """
    Execute RouteGuard AI for one telemetry alert.
    """

    initial_state = create_initial_state(
        telemetry_alert=telemetry_alert,
    )

    final_state = routeguard_workflow.invoke(
        initial_state
    )

    return final_state