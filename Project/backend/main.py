from __future__ import annotations

from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from agents.flow_discovery import FlowDiscoveryAgent
from agents.script_generator import ScriptGeneratorAgent
from agents.execution_agent import ExecutionAgent
from agents.error_diagnosis import ErrorDiagnosisAgent
from agents.adaptive_repair import AdaptiveRepairAgent
from memory.repository import SQLiteRepository

app = FastAPI(title="Browser Automation API")


class RunRequest(BaseModel):
    url: str = Field(..., min_length=1)


class RepairRequest(BaseModel):
    script: str = Field(..., min_length=1)
    diagnosis: dict[str, Any] = Field(default_factory=dict)


class HistoryItem(BaseModel):
    id: int
    url: str
    status: str


class RunResponse(BaseModel):
    status: str
    flow: str
    execution_report: dict[str, Any]


class RepairResponse(BaseModel):
    status: str
    updated_script: str
    repair_report: dict[str, Any]


class ReportResponse(BaseModel):
    id: int
    url: str
    report: dict[str, Any]


class DependencyContainer:
    def __init__(self) -> None:
        self.repository = SQLiteRepository("memory/app.db")
        self.flow_discovery_agent = FlowDiscoveryAgent()
        self.script_generator_agent = ScriptGeneratorAgent()
        self.execution_agent = ExecutionAgent(workspace_dir=".")
        self.diagnosis_agent = ErrorDiagnosisAgent()
        self.repair_agent = AdaptiveRepairAgent()


container = DependencyContainer()


def get_container() -> DependencyContainer:
    return container


@app.get("/favicon.ico", status_code=204)
def favicon() -> None:
    return None


@app.post("/run", response_model=RunResponse)
def run_flow(request: RunRequest, container: Annotated[DependencyContainer, Depends(get_container)]) -> RunResponse:
    discovery = container.flow_discovery_agent.discover_flows(request.url, None)
    flow_name = discovery["flows"][0]["name"] if discovery.get("flows") else "Unknown"
    script_text = container.script_generator_agent.generate_script(flow_name)

    script_path = "reports/generated_script.py"
    with open(script_path, "w", encoding="utf-8") as handle:
        handle.write(script_text)

    report = container.execution_agent.execute(script_path)
    container.repository.create_website(request.url)
    container.repository.create_successful_script(request.url, script_text) if report.success else container.repository.create_failure(request.url, report.stderr or report.stdout)

    return RunResponse(
        status="passed" if report.success else "failed",
        flow=flow_name,
        execution_report=report.to_dict(),
    )


@app.post("/repair", response_model=RepairResponse)
def repair_script(request: RepairRequest, container: Annotated[DependencyContainer, Depends(get_container)]) -> RepairResponse:
    repair_result = container.repair_agent.repair(request.script, request.diagnosis)
    return RepairResponse(
        status=repair_result["repair_report"].get("status", "unknown"),
        updated_script=repair_result["updated_script"],
        repair_report=repair_result["repair_report"],
    )


@app.get("/history", response_model=list[HistoryItem])
def history(container: Annotated[DependencyContainer, Depends(get_container)]) -> list[HistoryItem]:
    websites = container.repository.list_websites()
    return [HistoryItem(id=item["id"], url=item["url"], status="stored") for item in websites]


@app.get("/report/{report_id}", response_model=ReportResponse)
def get_report(report_id: int, container: Annotated[DependencyContainer, Depends(get_container)]) -> ReportResponse:
    raise HTTPException(status_code=404, detail="Report storage is not implemented for this minimal backend.")
