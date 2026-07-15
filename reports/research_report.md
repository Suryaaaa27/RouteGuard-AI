# RouteGuard AI: Trajectory-Based Evaluation of Frontier and Open-Source Models for Autonomous Logistics Recovery

## 1. Executive Summary

RouteGuard AI is a lightweight multi-agent proof-of-concept designed to autonomously respond to logistics disruptions. The system ingests telemetry alerts, classifies operational incidents, discovers alternative routes, applies business constraints, executes a simulated carrier reroute, and autonomously recovers from transient execution failures.

The primary research objective is to investigate how closed-source frontier models and open-source language models should be evaluated when used inside agentic systems.

Traditional language-model benchmarks commonly focus on final-answer correctness. This approach is insufficient for autonomous agents because two systems may reach the same final result while following significantly different operational trajectories. One agent may correctly select tools, maintain state consistency, and recover from failures, while another may reach the same result through invalid actions or repeated errors.

This research therefore proposes a weighted trajectory-based evaluation methodology that evaluates observable process behaviour rather than hidden chain-of-thought.

The selected model families are:

* Closed-source frontier model: OpenAI GPT-4.1 family
* Open-source model: Qwen3 family

The RouteGuard POC establishes a deterministic reference workflow and evaluation harness. Five logistics disruption scenarios were executed against the reference workflow. All five completed successfully and autonomously recovered from a deterministic transient carrier-booking failure.

The experiment produced a 100/100 reference trajectory score across all five scenarios. This result represents conformance of the deterministic reference workflow to the structural evaluation rubric. It must not be interpreted as a GPT-4.1 or Qwen3 benchmark result.

The main product recommendation is a hybrid architecture. Deterministic policy enforcement and execution boundaries should remain outside the language model, while language models should be used for ambiguous incident interpretation, planning, exception analysis, and structured decision proposals.

---

## 2. Problem Statement

Modern logistics systems continuously receive telemetry from carriers, vehicles, traffic systems, warehouses, and transportation management platforms.

Operational disruptions include:

* highway closures,
* vehicle breakdowns,
* severe weather,
* carrier delays,
* capacity failures, and
* dispatch service outages.

A traditional logistics workflow often requires a human operator to inspect an alert, understand the disruption, search for alternatives, compare cost and delay, select a carrier, and execute a reroute.

This creates three problems.

First, human intervention introduces recovery latency.

Second, disruption volume can exceed the capacity of operational teams during large regional incidents.

Third, static automation rules become difficult to maintain when operational situations contain ambiguous or incomplete information.

RouteGuard AI explores an agentic recovery architecture in which specialized workflow nodes collaborate through shared state and autonomously execute a recovery action within deterministic policy boundaries.

The target workflow is:

Telemetry Alert
→ Incident Analysis
→ Alternative Route Discovery
→ Policy-Constrained Decision
→ Autonomous Reroute Execution
→ Error Recovery
→ Trajectory Evaluation

---

## 3. Research Question

The primary research question is:

> Is a leading open-source model sufficiently mature to replace a closed-source frontier model within an autonomous logistics disruption recovery workflow?

A secondary research question is:

> How should models be evaluated when final-answer correctness does not fully represent agent reliability?

The research hypothesis is that open-source models may be suitable for constrained, structured agent nodes when tool schemas, policy boundaries, and state transitions are explicitly defined.

However, frontier closed-source models may retain an advantage in ambiguous reasoning, instruction adherence, complex tool selection, and recovery from previously unseen operational conditions.

---

## 4. Model Selection

### 4.1 Closed-Source Model: OpenAI GPT-4.1 Family

The GPT-4.1 family was selected as the representative closed-source frontier model.

The expected advantages of a frontier hosted model include:

* strong instruction following,
* reliable structured output generation,
* mature tool-use capabilities,
* reduced infrastructure management,
* strong performance on ambiguous reasoning tasks.

Potential disadvantages include:

* API dependency,
* usage-based operational cost,
* external data processing concerns,
* vendor dependency,
* reduced control over model internals.

For RouteGuard AI, a frontier model is most relevant to ambiguous incident interpretation and complex recovery planning.

### 4.2 Open-Source Model: Qwen3 Family

Qwen3 was selected as the representative open-source model family.

The expected advantages include:

* self-hosting capability,
* infrastructure and deployment control,
* potential data residency benefits,
* model customization,
* fine-tuning opportunities,
* predictable infrastructure-based cost at sufficient scale.

Potential disadvantages include:

* GPU infrastructure requirements,
* model serving complexity,
* monitoring responsibility,
* potentially weaker instruction adherence for smaller variants,
* additional work required for reliable structured tool interaction.

For RouteGuard AI, Qwen3 is particularly interesting for enterprise deployments in which operational telemetry must remain within controlled infrastructure.

---

## 5. Why Final-Answer Evaluation Is Insufficient

Consider two autonomous agents.

Agent A performs the following trajectory:

Alert
→ Correct incident classification
→ Correct route search tool
→ Valid tool arguments
→ Policy-compliant route selection
→ Temporary execution failure
→ Correct retry
→ Successful reroute

Agent B performs the following trajectory:

Alert
→ Incorrect incident classification
→ Repeated invalid tool calls
→ Selects a non-compliant route
→ Encounters multiple errors
→ Eventually returns “reroute successful”

A final-answer benchmark may mark both agents as successful.

Operationally, these systems are not equally reliable.

For autonomous systems, evaluation should therefore inspect observable intermediate behaviour.

RouteGuard AI evaluates:

1. Intermediate reasoning artifacts
2. Tool-calling accuracy
3. Error recovery
4. State consistency
5. Agent sequence coverage
6. Final task success

The methodology deliberately avoids evaluating private or hidden chain-of-thought. Instead, it evaluates structured reasoning fields, tool events, state transitions, and recovery actions recorded by the workflow.

---

## 6. Trajectory-Based Evaluation Methodology

Each RouteGuard agent appends an observable event to a shared trajectory.

A trajectory event may contain:

* timestamp,
* agent identity,
* action,
* input,
* tool name,
* tool input,
* structured reasoning metadata,
* output,
* execution status,
* error information,
* recovery metadata.

An example execution event is conceptually represented as:

```json
{
  "agent": "execution_agent",
  "action": "execute_carrier_reroute",
  "tool": "execute_carrier_reroute",
  "tool_input": {
    "route_id": "ALT-202",
    "attempt_number": 1
  },
  "status": "error",
  "recovery": {
    "retryable": true
  }
}
```

The next event records the autonomous retry and successful execution.

### 6.1 Evaluation Metrics

The evaluation uses the following weights:

| Metric                  | Weight |
| ----------------------- | -----: |
| Intermediate reasoning  |    25% |
| Tool-calling accuracy   |    20% |
| Error recovery          |    20% |
| State consistency       |    15% |
| Agent sequence coverage |    10% |
| Final task success      |    10% |

The trajectory score is calculated as:

Trajectory Score =
0.25 × Intermediate Reasoning

* 0.20 × Tool Accuracy
* 0.20 × Error Recovery
* 0.15 × State Consistency
* 0.10 × Agent Sequence
* 0.10 × Task Success

Process-level metrics therefore represent 90% of the total score.

This weighting is intentional. A system should not receive a high reliability score solely because it eventually completed the task.

### 6.2 Intermediate Reasoning Evaluation

The POC evaluates observable decision completeness.

The Decision Agent must expose:

* delay limit,
* minimum reliability threshold,
* policy-compliant route candidates,
* route selection strategy.

This metric is a process-completeness proxy.

A future model-based evaluator could additionally score semantic justification quality using an independent judge model or a human-reviewed rubric.

### 6.3 Tool-Calling Accuracy

Tool-enabled agents are evaluated against expected tool mappings.

The Route Agent must invoke:

`search_alternative_routes`

The Execution Agent must invoke:

`execute_carrier_reroute`

The evaluator verifies that the expected tools appear in the trajectory.

A production benchmark should extend this metric to evaluate:

* tool selection,
* argument completeness,
* argument semantic correctness,
* unnecessary tool calls,
* repeated tool calls,
* unsafe tool calls.

### 6.4 Error Recovery

A deterministic transient failure was intentionally introduced into the carrier booking tool.

The first execution attempt for route ALT-202 returns:

`TEMPORARY_FAILURE`

The tool marks the failure as retryable.

The Execution Agent updates shared state with:

`RETRY_REQUIRED`

LangGraph evaluates the state through a conditional edge and routes the workflow back to the Execution Agent.

The second execution attempt succeeds.

This creates a reproducible recovery trajectory and allows error recovery to be evaluated directly.

### 6.5 State Consistency

The evaluator verifies consistency between agent decisions and execution behaviour.

For example, if the Decision Agent selects ALT-202, all Execution Agent tool calls must reference ALT-202.

A workflow that reports successful execution without a selected route fails the consistency check.

---

## 7. Multi-Agent Architecture

RouteGuard AI uses LangGraph as the workflow orchestration layer.

The graph contains five primary nodes.

### Incident Agent

Responsibilities:

* ingest telemetry alerts,
* extract carrier identifiers,
* identify estimated delay,
* classify disruption type,
* calculate operational severity.

The POC uses deterministic parsing for constrained telemetry fields.

This is a deliberate architecture decision. High-confidence structured extraction does not always require an LLM.

### Route Agent

Responsibilities:

* invoke the route discovery tool,
* retrieve alternative carriers,
* remove degraded routes,
* remove the affected carrier,
* calculate route utility,
* rank alternatives.

The route utility function combines:

* reliability,
* estimated delay,
* additional cost.

The POC uses deterministic route data to make experiments reproducible.

### Decision Agent

Responsibilities:

* inspect ranked alternatives,
* enforce business policies,
* select the highest-utility compliant route,
* expose structured decision metadata.

The Decision Agent applies hard operational constraints before execution.

For example:

* minimum reliability score: 0.85,
* critical incident maximum delay: 2.5 hours,
* high incident maximum delay: 3 hours,
* medium incident maximum delay: 5 hours.

This prevents unconstrained language-model reasoning from directly overriding business safety policies.

### Execution Agent

Responsibilities:

* invoke the carrier rerouting tool,
* inspect tool responses,
* identify retryable failures,
* update recovery state,
* record execution events.

The current implementation uses a simulated execution tool.

In production, this node could integrate with:

* transportation management systems,
* carrier booking APIs,
* dispatch platforms,
* shipment orchestration services.

### Trajectory Evaluator

Responsibilities:

* inspect the complete workflow history,
* calculate process-level metrics,
* evaluate recovery,
* verify state consistency,
* produce a weighted trajectory score.

---

## 8. Graph-Based State Management

A key architecture decision was using LangGraph rather than implementing the workflow as a linear LLM chain.

RouteGuard contains a cyclic transition:

Execution Agent
→ Retry Required
→ Execution Agent

A linear chain does not naturally represent this recovery behaviour.

LangGraph allows the workflow to maintain shared state containing:

* incident metadata,
* route alternatives,
* selected route,
* execution status,
* retry count,
* errors,
* trajectory history,
* evaluation results.

Conditional edges inspect execution state and determine the next workflow node.

This architecture is suitable for proactive and self-healing systems because failures become explicit state transitions rather than unstructured exceptions.

---

## 9. Experimental Setup

Five telemetry scenarios were created.

| Scenario | Incident                 |
| -------- | ------------------------ |
| RG-001   | Critical highway closure |
| RG-002   | Vehicle breakdown        |
| RG-003   | Weather disruption       |
| RG-004   | Medium carrier delay     |
| RG-005   | Low-impact disruption    |

Each scenario was executed through the same deterministic reference workflow.

The experiment captured:

* incident classification,
* severity,
* selected route,
* execution status,
* retry count,
* trajectory length,
* trajectory score,
* reasoning score,
* tool accuracy,
* recovery score,
* state consistency,
* task success.

Results were exported to:

`experiments/results/baseline_results.json`

and:

`experiments/results/baseline_summary.csv`

---

## 10. Reference Workflow Results

The reference workflow produced the following results:

| Scenario | Selected Route | Retry Count | Trajectory Length | Trajectory Score |
| -------- | -------------- | ----------: | ----------------: | ---------------: |
| RG-001   | ALT-202        |           1 |                 5 |            100.0 |
| RG-002   | ALT-202        |           1 |                 5 |            100.0 |
| RG-003   | ALT-202        |           1 |                 5 |            100.0 |
| RG-004   | ALT-202        |           1 |                 5 |            100.0 |
| RG-005   | ALT-202        |           1 |                 5 |            100.0 |

Aggregate reference metrics:

| Metric                 |  Result |
| ---------------------- | ------: |
| Trajectory score       | 100.000 |
| Intermediate reasoning |   1.000 |
| Tool accuracy          |   1.000 |
| Error recovery         |   1.000 |
| State consistency      |   1.000 |
| Task success           |   1.000 |

All scenarios autonomously recovered from the deterministic transient execution failure.

### Interpretation

The 100/100 result represents reference-workflow conformance to the structural trajectory rubric.

It is not evidence that the business problem has been solved with 100% real-world reliability.

It is also not a GPT-4.1 versus Qwen3 performance result.

The baseline establishes an expected reference trajectory that model-driven agents can be compared against.

---

## 11. Proposed GPT-4.1 vs Qwen3 Benchmark

The next experimental phase would replace selected deterministic reasoning nodes with model adapters.

Both models would receive identical:

* telemetry alerts,
* route alternatives,
* tool schemas,
* policy constraints,
* retry budgets,
* structured output schemas.

The benchmark should use the same scenario suite and evaluation code.

For each model and scenario, the experiment should run multiple trials to account for stochastic output variation.

A recommended configuration is:

* 25 to 50 disruption scenarios,
* 5 trials per scenario,
* temperature fixed across model adapters where supported,
* identical tool descriptions,
* identical structured response schema.

The comparison table should include:

| Metric                           | GPT-4.1  | Qwen3                  |
| -------------------------------- | -------- | ---------------------- |
| Incident interpretation accuracy | Measured | Measured               |
| Tool selection accuracy          | Measured | Measured               |
| Tool argument accuracy           | Measured | Measured               |
| Policy compliance                | Measured | Measured               |
| Recovery success                 | Measured | Measured               |
| Mean trajectory score            | Measured | Measured               |
| P95 latency                      | Measured | Measured               |
| Cost per workflow                | Measured | Infrastructure-derived |

No model-specific numerical results are claimed in the current POC because real comparative inference was not executed within the assessment implementation window.

This limitation is intentionally documented rather than replaced with synthetic benchmark numbers.

---

## 12. Technical Trade-Offs

### Closed-Source Frontier Model

Advantages:

* stronger expected performance on ambiguous situations,
* mature hosted infrastructure,
* reduced deployment complexity,
* strong instruction adherence,
* rapid experimentation.

Disadvantages:

* API cost,
* external dependency,
* vendor lock-in,
* data governance considerations,
* limited model-level customization.

### Open-Source Model

Advantages:

* self-hosting,
* deployment control,
* fine-tuning capability,
* data residency,
* infrastructure optimization at scale.

Disadvantages:

* GPU cost,
* serving complexity,
* observability responsibility,
* model upgrade responsibility,
* additional reliability engineering.

### Deterministic Policy Layer

Advantages:

* auditable decisions,
* reproducibility,
* predictable execution boundaries,
* easier compliance review.

Disadvantages:

* policy maintenance,
* reduced flexibility,
* inability to independently reason about unseen policy situations.

The recommended architecture combines these approaches.

---

## 13. Emerging Techniques for Proactive and Self-Healing Agents

### 13.1 Graph-Based State Machines

Graph-based agent orchestration represents workflow stages as nodes and recovery logic as explicit edges.

This improves:

* observability,
* deterministic routing,
* cyclic recovery,
* state persistence.

RouteGuard demonstrates this technique using LangGraph.

### 13.2 Process Mining for Agent Trajectories

Agent trajectories can be treated as event logs.

Each event contains:

* agent,
* action,
* tool,
* status,
* timestamp.

Process-mining techniques could identify:

* repeated failure loops,
* unexpected node transitions,
* inefficient tool sequences,
* common recovery patterns.

Instead of only monitoring model latency, an organization could monitor the operational behaviour of entire agent workflows.

### 13.3 Multi-Agent Specialization

RouteGuard separates incident interpretation, route planning, policy decision, execution, and evaluation.

Specialization reduces prompt complexity and creates clearer evaluation boundaries.

A failure can be attributed to a specific workflow stage rather than to one large general-purpose agent.

### 13.4 Independent Evaluator Agents

A production implementation could introduce a separate evaluator model.

The executor model would propose an action.

The evaluator would inspect:

* policy compliance,
* evidence,
* tool selection,
* route justification.

High-risk actions could require evaluator approval before execution.

The evaluator should ideally use a different model configuration or evaluation rubric to reduce correlated failures.

### 13.5 Specialized Skills

Reusable operational capabilities can be represented as constrained skills.

Examples include:

* inspect telemetry,
* search carriers,
* calculate route utility,
* validate policy,
* reroute shipment.

A skill-oriented architecture reduces the action space available to the model and improves auditability.

### 13.6 Failure-Aware Memory

Recovery outcomes can be stored as operational memory.

For example:

“Carrier booking API produced temporary failures during regional outage.”

Future workflow runs could use this information to adjust retry timing or prefer an alternative booking service.

Memory should contain validated operational facts rather than unrestricted model-generated assumptions.

---

## 14. Product Recommendation

The open-source model should not immediately replace the closed-source frontier model across the entire autonomous workflow without comparative trajectory testing.

A hybrid deployment is recommended.

Use deterministic components for:

* policy enforcement,
* numerical scoring,
* retry limits,
* execution authorization,
* state validation.

Use a language model for:

* ambiguous alert interpretation,
* complex exception analysis,
* recovery-plan generation,
* explanation generation.

For an initial production deployment, a frontier hosted model can be used for high-ambiguity reasoning nodes while the open-source model is shadow-tested on identical workflow states.

The open-source model should receive the same inputs without controlling production execution.

Its trajectory can then be compared against:

* the production model,
* deterministic policy expectations,
* human-reviewed outcomes.

If Qwen3 demonstrates comparable tool accuracy, policy compliance, and recovery performance across representative disruption scenarios, individual reasoning nodes can progressively migrate to the self-hosted model.

The recommended migration strategy is:

Frontier Model in Production
→ Qwen3 Shadow Evaluation
→ Node-Level Trajectory Comparison
→ Limited Low-Risk Qwen3 Execution
→ Progressive Workload Migration

This is safer than a complete model replacement.

---

## 15. Production Roadmap

### Phase 1: POC

Current implementation:

* deterministic telemetry parsing,
* simulated route tool,
* policy-constrained decision,
* simulated execution,
* deterministic failure injection,
* autonomous retry,
* trajectory evaluation.

### Phase 2: Model Benchmark

Add:

* GPT-4.1 model adapter,
* Qwen3 model adapter,
* structured model outputs,
* repeated trials,
* latency measurement,
* token and cost tracking.

### Phase 3: Shadow Deployment

Integrate real telemetry and route data.

The production decision remains human-controlled or frontier-model-controlled.

Qwen3 independently generates proposed trajectories for comparison.

### Phase 4: Limited Autonomy

Allow autonomous execution for low-risk disruptions.

Introduce:

* execution budgets,
* action allowlists,
* rollback procedures,
* human escalation thresholds.

### Phase 5: Adaptive Recovery Platform

Add:

* process-mining analytics,
* failure-aware operational memory,
* dynamic skill selection,
* multi-agent evaluation,
* continuous trajectory regression testing.

---

## 16. Limitations

The current POC has several limitations.

First, route data is simulated.

Second, carrier execution is simulated.

Third, the incident parser is deterministic and supports a constrained telemetry vocabulary.

Fourth, the five-scenario suite is too small to establish production reliability.

Fifth, the reference trajectory evaluator currently focuses on structural and process completeness.

Sixth, real GPT-4.1 and Qwen3 comparative inference was not executed in the current experiment.

Seventh, all scenarios currently select ALT-202 because the deterministic utility function ranks it highest under the configured policies.

These limitations are acceptable for a lightweight proof-of-concept but should be addressed before production deployment.

---

## 17. Conclusion

RouteGuard AI demonstrates that autonomous logistics recovery should be designed as an observable stateful process rather than as a single language-model prompt.

The POC successfully:

* ingests telemetry alerts,
* classifies logistics disruptions,
* discovers route alternatives,
* enforces operational policies,
* selects a recovery route,
* executes a simulated reroute,
* detects a transient failure,
* autonomously retries execution,
* records the complete agent trajectory,
* evaluates process-level behaviour.

The central research finding is methodological: final task success is insufficient for evaluating autonomous agents.

Tool use, state consistency, decision artifacts, and recovery behaviour must be evaluated as first-class metrics.

For the closed-source versus open-source decision, the recommended strategy is not immediate full replacement. Qwen3 should first be evaluated against GPT-4.1 using identical workflow states and the same trajectory rubric.

A hybrid architecture combining language-model reasoning with deterministic policy and execution boundaries provides the strongest path toward a reliable, auditable, and progressively self-healing logistics automation system.
