from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any, TypedDict

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from agents.flow_discovery import FlowDiscoveryAgent
from agents.script_generator import ScriptGeneratorAgent
from agents.execution_agent import ExecutionAgent
from agents.error_diagnosis import ErrorDiagnosisAgent
from agents.adaptive_repair import AdaptiveRepairAgent


class WorkflowState(TypedDict, total=False):
    """State for the browser automation workflow."""

    url: str
    flow: str
    discovery_result: dict[str, Any]
    script_text: str
    execution_report: dict[str, Any]
    diagnosis_report: dict[str, Any]
    repair_result: dict[str, Any]
    final_status: str
    messages: Annotated[list[Any], add_messages]


def flow_discovery_node(state: WorkflowState) -> WorkflowState:
    agent = FlowDiscoveryAgent()
    discovery_result = agent.discover_flows(state["url"], state.get("flow"))
    return {"discovery_result": discovery_result, "flow": discovery_result["flows"][0]["name"] if discovery_result.get("flows") else "Unknown"}


def script_generator_node(state: WorkflowState) -> WorkflowState:
    agent = ScriptGeneratorAgent()
    flow_name = state.get("flow", "Unknown")
    script_text = agent.generate_script(flow_name)
    return {"script_text": script_text}


def execution_node(state: WorkflowState) -> WorkflowState:
    agent = ExecutionAgent(workspace_dir=".")
    script_path = "reports/generated_script.py"
    Path(script_path).write_text(state["script_text"], encoding="utf-8")
    report = agent.execute(script_path)
    return {"execution_report": report.to_dict()}


def decision_node(state: WorkflowState) -> WorkflowState:
    report = state.get("execution_report", {})
    if report.get("success"):
        return {"final_status": "passed"}
    return {"final_status": "failed"}


def diagnosis_node(state: WorkflowState) -> WorkflowState:
    agent = ErrorDiagnosisAgent()
    report = state.get("execution_report", {})
    diagnosis_report = agent.diagnose(
        exception=report.get("stderr", ""),
        logs=report.get("stdout", ""),
        screenshot_path=(report.get("screenshots") or [None])[0],
    )
    return {"diagnosis_report": diagnosis_report}


def repair_node(state: WorkflowState) -> WorkflowState:
    agent = AdaptiveRepairAgent()
    script_text = state.get("script_text", "")
    diagnosis_report = state.get("diagnosis_report", {})
    repair_result = agent.repair(script_text, diagnosis_report)
    return {"repair_result": repair_result}


def execute_again_node(state: WorkflowState) -> WorkflowState:
    agent = ExecutionAgent(workspace_dir=".")
    updated_script_path = "reports/updated_script.py"
    updated_script = state.get("repair_result", {}).get("updated_script", "")
    Path(updated_script_path).write_text(updated_script, encoding="utf-8")
    report = agent.execute(updated_script_path)
    return {"execution_report": report.to_dict(), "final_status": "passed" if report.to_dict().get("success") else "failed"}


def build_graph() -> StateGraph:
    """Build the LangGraph workflow."""
    workflow = StateGraph(WorkflowState)

    workflow.add_node("flow_discovery", flow_discovery_node)
    workflow.add_node("script_generator", script_generator_node)
    workflow.add_node("execution", execution_node)
    workflow.add_node("decision", decision_node)
    workflow.add_node("diagnosis", diagnosis_node)
    workflow.add_node("repair", repair_node)
    workflow.add_node("execute_again", execute_again_node)

    workflow.set_entry_point("flow_discovery")
    workflow.add_edge("flow_discovery", "script_generator")
    workflow.add_edge("script_generator", "execution")
    workflow.add_edge("execution", "decision")

    workflow.add_conditional_edges(
        "decision",
        lambda state: "diagnosis" if state.get("final_status") == "failed" else END,
        {
            "diagnosis": "diagnosis",
            END: END,
        },
    )

    workflow.add_edge("diagnosis", "repair")
    workflow.add_edge("repair", "execute_again")
    workflow.add_edge("execute_again", END)

    return workflow.compile()


def run_workflow(url: str) -> dict[str, Any]:
    """Run the workflow for a given URL."""
    graph = build_graph()
    initial_state: WorkflowState = {"url": url}
    return graph.invoke(initial_state)
