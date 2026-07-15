# RouteGuard AI

### Autonomous Logistics Disruption Recovery with Trajectory-Based Agent Evaluation

RouteGuard AI is a lightweight multi-agent proof-of-concept that detects logistics disruptions, evaluates alternative routes, selects a policy-compliant recovery action, autonomously executes a simulated carrier reroute, and recovers from transient execution failures.

The project also implements a trajectory-based agent evaluation framework that evaluates intermediate workflow behaviour rather than relying only on final task success.

---

## Overview

Traditional logistics recovery workflows often require a human operator to:

1. inspect a telemetry alert,
2. identify the disruption,
3. search for alternative carriers,
4. compare delay, cost, and reliability,
5. select a recovery route,
6. execute the reroute.

RouteGuard AI models this process as a stateful multi-agent workflow.

```text
Telemetry Alert
       |
       v
Incident Agent
       |
       v
Route Agent
       |
       v
Decision Agent
       |
       v
Execution Agent
       |
       +------ Retryable Failure ------+
       |                               |
       |                               v
       +---------------------- Execution Agent
       |
       v
Trajectory Evaluator
       |
       v
END
```

The workflow is implemented using LangGraph.

---

## Key Features

* Stateful multi-agent orchestration
* Telemetry alert analysis
* Logistics disruption classification
* Alternative route discovery
* Route utility scoring
* Deterministic policy enforcement
* Autonomous reroute execution
* Conditional retry and error recovery
* Complete agent trajectory logging
* Tool-calling evaluation
* Intermediate reasoning artifact evaluation
* State consistency checks
* Reproducible benchmark scenarios

---

## Business Problem

Logistics networks continuously receive operational telemetry from carriers, vehicles, warehouses, and transportation systems.

Common disruptions include:

* highway closures,
* vehicle failures,
* weather disruptions,
* carrier delays,
* dispatch failures.

Human intervention introduces recovery latency and creates an operational bottleneck during high-volume disruptions.

RouteGuard AI explores whether a constrained autonomous agent workflow can identify a disruption and execute a recovery action without human intervention.

The current proof-of-concept uses simulated carrier and execution tools to make experiments deterministic and reproducible.

---

## Multi-Agent Architecture

RouteGuard AI contains five specialized workflow nodes.

### 1. Incident Agent

The Incident Agent analyzes raw telemetry alerts.

Responsibilities:

* extract carrier identifiers,
* detect estimated delay,
* classify the incident,
* calculate operational severity.

Supported incident categories include:

* `ROAD_CLOSURE`
* `VEHICLE_FAILURE`
* `WEATHER_DISRUPTION`
* `CARRIER_DELAY`
* `UNKNOWN_DISRUPTION`

The current POC uses deterministic parsing because telemetry extraction is a constrained problem.

---

### 2. Route Agent

The Route Agent discovers and ranks alternative recovery routes.

Responsibilities:

* invoke the route discovery tool,
* remove unavailable routes,
* remove the affected carrier,
* calculate route utility,
* rank available alternatives.

The simulated tool is:

```python
search_alternative_routes()
```

Route utility is calculated using:

```text
Utility Score
=
Reliability × 100
- Estimated Delay × 12
- Additional Cost / 20
```

The deterministic scoring function provides an auditable reference for the experiment.

---

### 3. Decision Agent

The Decision Agent selects a recovery route.

Before selection, deterministic operational policies are enforced.

Current policy constraints include:

| Incident Severity | Maximum Reroute Delay |
| ----------------- | --------------------: |
| Critical          |             2.5 hours |
| High              |               3 hours |
| Medium            |               5 hours |
| Low / Default     |               8 hours |

Minimum route reliability:

```text
0.85
```

The highest-utility policy-compliant route is selected.

Language-model reasoning is intentionally prevented from directly overriding hard operational policies.

---

### 4. Execution Agent

The Execution Agent autonomously executes the selected reroute.

The simulated execution tool is:

```python
execute_carrier_reroute()
```

For experimental purposes, route `ALT-202` produces a deterministic temporary failure on the first execution attempt.

The tool returns:

```text
TEMPORARY_FAILURE
```

and marks the error as retryable.

The workflow updates its execution state to:

```text
RETRY_REQUIRED
```

LangGraph then routes execution back to the Execution Agent.

The second execution attempt succeeds.

This controlled failure injection creates a reproducible self-healing trajectory.

---

### 5. Trajectory Evaluator

The Trajectory Evaluator analyzes the complete workflow process.

It evaluates:

* intermediate reasoning artifacts,
* tool-calling accuracy,
* error recovery,
* state consistency,
* agent sequence coverage,
* final task success.

The evaluator focuses on observable workflow behaviour and does not inspect hidden model chain-of-thought.

---

## Why Trajectory-Based Evaluation?

Traditional model evaluation commonly follows:

```text
Prompt
   |
   v
Model
   |
   v
Final Answer
   |
   v
Correct / Incorrect
```

This is insufficient for autonomous agents.

Two agents may reach the same final result while following completely different operational processes.

For example:

```text
Agent A

Correct Classification
        |
Correct Tool
        |
Valid Tool Arguments
        |
Policy-Compliant Decision
        |
Temporary Failure
        |
Correct Retry
        |
SUCCESS
```

Another agent may perform:

```text
Agent B

Incorrect Classification
        |
Invalid Tool Calls
        |
Policy Violation
        |
Repeated Errors
        |
Eventually Returns SUCCESS
```

A final-answer benchmark may incorrectly treat both systems as equivalent.

RouteGuard AI therefore evaluates the complete agent trajectory.

---

## Trajectory Evaluation Metrics

The weighted evaluation rubric is:

| Metric                  | Weight |
| ----------------------- | -----: |
| Intermediate Reasoning  |    25% |
| Tool-Calling Accuracy   |    20% |
| Error Recovery          |    20% |
| State Consistency       |    15% |
| Agent Sequence Coverage |    10% |
| Final Task Success      |    10% |

The trajectory score is:

```text
Trajectory Score =

0.25 × Intermediate Reasoning
+
0.20 × Tool Accuracy
+
0.20 × Error Recovery
+
0.15 × State Consistency
+
0.10 × Agent Sequence
+
0.10 × Task Success
```

Process-level behaviour contributes 90% of the total evaluation score.

Only 10% is assigned to final task success.

---

## Self-Healing Workflow

RouteGuard AI uses a conditional LangGraph edge.

```text
Execution Agent
       |
       v
Execution Status
       |
       +---- RETRY_REQUIRED ----+
       |                        |
       |                        v
       +--------------- Execution Agent
       |
       v
Trajectory Evaluator
```

The routing logic checks:

```python
if (
    execution_status == "RETRY_REQUIRED"
    and retry_count <= MAX_EXECUTION_RETRIES
):
    return "retry_execution"
```

This allows the workflow to recover from retryable tool failures without human intervention.

The retry budget prevents infinite execution loops.

---

## Shared Agent State

Agents communicate through `RouteGuardState`.

The state contains:

```text
telemetry_alert
incident_type
severity
affected_carrier
estimated_delay_hours
route_options
selected_route
decision_reason
execution_status
execution_message
retry_count
errors
trajectory
evaluation_results
```

Each LangGraph node reads from and updates this shared state.

The complete trajectory is preserved throughout execution.

---

## Project Structure

```text
RouteGuard-AI/
|
|-- README.md
|-- requirements.txt
|-- .env.example
|
|-- src/
|   |-- __init__.py
|   |-- state.py
|   |-- workflow.py
|   |
|   |-- agents/
|   |   |-- __init__.py
|   |   |-- incident_agent.py
|   |   |-- route_agent.py
|   |   |-- decision_agent.py
|   |   `-- execution_agent.py
|   |
|   `-- evaluation/
|       |-- __init__.py
|       `-- trajectory_evaluator.py
|
|-- experiments/
|   |-- test_scenarios.json
|   |-- run_comparison.py
|   |
|   `-- results/
|       |-- baseline_results.json
|       `-- baseline_summary.csv
|
|-- reports/
|   `-- research_report.md
|
`-- presentation/
    `-- presentation_content.md
```

---

## Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd RouteGuard-AI
```

### 2. Create a Virtual Environment

Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

macOS or Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

---

## Environment Configuration

Copy the environment template.

Windows:

```bash
copy .env.example .env
```

macOS or Linux:

```bash
cp .env.example .env
```

Update `.env` if model adapters are enabled.

Example:

```text
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini

OPEN_SOURCE_MODEL=Qwen/Qwen3-4B

APP_ENV=development
LOG_LEVEL=INFO

ENABLE_TRAJECTORY_EVALUATION=true
MAX_AGENT_RETRIES=2
```

The deterministic reference workflow does not require an API key.

---

## Running the Experiment

From the repository root, run:

```bash
python -m experiments.run_comparison
```

The benchmark executes five logistics disruption scenarios.

The current scenarios include:

| Scenario | Disruption               |
| -------- | ------------------------ |
| RG-001   | Critical Highway Closure |
| RG-002   | Vehicle Breakdown        |
| RG-003   | Weather Disruption       |
| RG-004   | Medium Carrier Delay     |
| RG-005   | Low Impact Disruption    |

---

## Experiment Results

The deterministic reference workflow produced:

| Scenario | Selected Route | Retry Count | Trajectory Length | Score |
| -------- | -------------- | ----------: | ----------------: | ----: |
| RG-001   | ALT-202        |           1 |                 5 | 100.0 |
| RG-002   | ALT-202        |           1 |                 5 | 100.0 |
| RG-003   | ALT-202        |           1 |                 5 | 100.0 |
| RG-004   | ALT-202        |           1 |                 5 | 100.0 |
| RG-005   | ALT-202        |           1 |                 5 | 100.0 |

Aggregate results:

```text
trajectory_score: 100.000
reasoning_score: 1.000
tool_accuracy: 1.000
recovery_score: 1.000
state_consistency: 1.000
task_success: 1.000
```

Every scenario autonomously recovered from the injected temporary carrier-booking failure.

### Important Result Interpretation

The 100/100 score is a deterministic reference workflow score.

It demonstrates that the reference implementation conforms to the structural trajectory evaluation rubric.

It is not a GPT-4.1 benchmark score.

It is not a Qwen3 benchmark score.

It should not be interpreted as 100% real-world logistics reliability.

The reference trajectory establishes an expected workflow process against which model-driven agents can be evaluated.

---

## Model Evaluation Research

The research component compares two model families:

### Closed-Source Frontier Model

OpenAI GPT-4.1 family

Expected strengths:

* instruction adherence,
* structured outputs,
* ambiguous reasoning,
* hosted infrastructure,
* mature tool-use workflows.

Trade-offs:

* API cost,
* external dependency,
* data governance considerations,
* vendor dependency.

### Open-Source Model

Qwen3 family

Expected strengths:

* self-hosting,
* model customization,
* data residency,
* fine-tuning,
* infrastructure control.

Trade-offs:

* GPU requirements,
* serving complexity,
* observability responsibility,
* additional reliability engineering.

---

## Proposed GPT-4.1 vs Qwen3 Experiment

The deterministic workflow establishes the reference trajectory.

The next experiment replaces selected reasoning nodes with model adapters.

Both models should receive identical:

* telemetry alerts,
* route options,
* tool definitions,
* business policies,
* structured output schemas,
* retry budgets.

Recommended benchmark design:

```text
25-50 disruption scenarios
        |
        v
5 trials per scenario
        |
        +---------------------+
        |                     |
        v                     v
     GPT-4.1                Qwen3
        |                     |
        v                     v
Agent Trajectory        Agent Trajectory
        |                     |
        +----------+----------+
                   |
                   v
         Trajectory Evaluator
```

The comparison should measure:

* incident interpretation accuracy,
* tool selection accuracy,
* tool argument accuracy,
* policy compliance,
* autonomous recovery rate,
* mean trajectory score,
* P95 latency,
* cost per workflow.

Real model-specific numerical results are not claimed in the current POC because comparative model inference was not executed during the implementation window.

Synthetic benchmark numbers were intentionally rejected.

---

## Product Recommendation

Immediate replacement of the frontier model with an open-source model across the complete autonomous workflow is not recommended without trajectory-level comparative testing.

The recommended production architecture is hybrid.

Use deterministic components for:

* business policy enforcement,
* numerical scoring,
* retry limits,
* execution authorization,
* state validation.

Use language models for:

* ambiguous telemetry interpretation,
* complex exception analysis,
* recovery plan generation,
* operational explanations.

A recommended migration strategy is:

```text
Frontier Model in Production
            |
            v
Qwen3 Shadow Evaluation
            |
            v
Trajectory Comparison
            |
            v
Low-Risk Qwen3 Execution
            |
            v
Progressive Workload Migration
```

Qwen3 should first operate in shadow mode.

The open-source model receives identical workflow states but does not control production execution.

Its trajectory is compared against the frontier model and deterministic policy expectations.

Individual reasoning nodes can migrate after demonstrating acceptable tool accuracy, policy compliance, and recovery performance.

---

## Limitations

The current POC has the following limitations:

* route data is simulated,
* carrier execution is simulated,
* telemetry parsing supports a constrained vocabulary,
* the benchmark contains five scenarios,
* the evaluator primarily measures structural process completeness,
* real GPT-4.1 and Qwen3 comparative inference has not yet been executed,
* all current scenarios select ALT-202 under the deterministic utility function.

These limitations are intentionally documented.

The project prioritizes evaluation methodology and workflow architecture over model complexity.

---

## Future Work

Future development should include:

* GPT-4.1 model adapter
* Qwen3 model adapter
* structured model output validation
* real transportation APIs
* larger disruption benchmark
* repeated stochastic trials
* latency measurement
* token and cost tracking
* independent evaluator agent
* process mining over agent trajectories
* failure-aware operational memory
* persistent LangGraph checkpoints
* human escalation policies
* action budgets and execution allowlists

---

## AI Tool Decision Log

AI coding assistance was used during the implementation of this assessment.

The following section documents how AI assistance influenced the project and which architectural decisions were retained or rejected.

### AI Assistance Used

AI assistance was used for:

* brainstorming the initial logistics use case,
* reviewing repository structure,
* generating implementation scaffolding,
* reviewing Python function organization,
* identifying potential trajectory evaluation dimensions,
* improving documentation clarity.

### AI-Generated Suggestions Accepted

The following suggestions were accepted after review:

#### Graph-Based Workflow Orchestration

A graph-based architecture was selected because the workflow requires conditional execution and cyclic retry behaviour.

The retry path:

```text
Execution Agent
      |
RETRY_REQUIRED
      |
Execution Agent
```

is more naturally represented as a state transition than as a linear chain.

#### Specialized Agent Nodes

The workflow was separated into:

* incident analysis,
* route planning,
* decision,
* execution,
* evaluation.

This improved observability and allowed failures to be attributed to individual workflow stages.

#### Explicit Trajectory Events

Each agent records structured events containing its action, status, tool information, and output.

This was accepted because the research task explicitly requires process-level evaluation.

#### Deterministic Failure Injection

A transient carrier-booking failure was intentionally introduced.

This suggestion was accepted because a happy-path-only benchmark cannot meaningfully evaluate error recovery.

### AI-Generated Suggestions Rejected or Modified

#### Direct LLM Control of Carrier Execution

A design in which an LLM directly selects and executes arbitrary carrier actions was rejected.

Reason:

Operational execution should remain behind deterministic tools and policy boundaries.

#### Using an LLM for Every Agent

Using GPT or Qwen for telemetry parsing, numerical scoring, policy enforcement, and execution was rejected.

Reason:

Constrained deterministic tasks do not require an LLM and are easier to reproduce and audit with standard code.

#### Reporting Synthetic GPT-4.1 vs Qwen3 Scores

Fabricated or estimated model benchmark scores were rejected.

Reason:

The current implementation did not execute comparative model inference.

The report therefore distinguishes reference workflow results from future model benchmark results.

#### Evaluating Hidden Chain-of-Thought

Direct chain-of-thought evaluation was rejected.

Reason:

The evaluation should operate on observable system artifacts.

The POC evaluates structured decision metadata, tool calls, state transitions, and recovery events.

### Architectural Decisions Made Manually

The following decisions were made as part of the system design process:

* keep operational policies deterministic,
* limit final task success to 10% of the trajectory score,
* assign higher evaluation weight to process behaviour,
* use a deterministic reference workflow before introducing model variability,
* separate model reasoning from execution authorization,
* explicitly document experimental limitations,
* recommend shadow evaluation before open-source model migration.

AI assistance was treated as an implementation and review tool.

Final architectural trade-offs, evaluation interpretation, and product recommendations were reviewed as explicit design decisions rather than automatically accepting generated suggestions.

---

## Research Report

The complete research methodology, technical trade-offs, emerging agent techniques, and product recommendation are documented in:

```text
reports/research_report.md
```

---

## Author

**Surya Kumar Srivastava**

B.Tech Computer Science Engineering
Artificial Intelligence and Machine Learning

---

## Final Note

RouteGuard AI is a research proof-of-concept.

Its primary contribution is not the simulated logistics routing logic.

The central contribution is an observable evaluation framework for autonomous agent workflows in which tool use, state consistency, policy compliance, and error recovery are treated as first-class evaluation dimensions.
