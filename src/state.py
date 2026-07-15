from typing import TypedDict, List, Dict, Any, Optional


class RouteGuardState(TypedDict):
    """
    Shared state object passed between all RouteGuard AI agents.

    LangGraph nodes read from and update this state throughout
    the autonomous disruption recovery workflow.
    """

    # Raw telemetry input
    telemetry_alert: str

    # Incident analysis
    incident_type: Optional[str]
    severity: Optional[str]
    affected_carrier: Optional[str]
    estimated_delay_hours: Optional[float]

    # Alternative routes discovered by the Route Agent
    route_options: List[Dict[str, Any]]

    # Decision Agent output
    selected_route: Optional[Dict[str, Any]]
    decision_reason: Optional[str]

    # Execution Agent output
    execution_status: Optional[str]
    execution_message: Optional[str]

    # Self-healing workflow information
    retry_count: int
    errors: List[str]

    # Complete agent trajectory used for process evaluation
    trajectory: List[Dict[str, Any]]

    # Evaluation metrics
    evaluation_results: Optional[Dict[str, Any]]