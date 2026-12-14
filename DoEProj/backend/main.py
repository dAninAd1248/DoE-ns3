
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4
import subprocess
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import threading
from textwrap import dedent

app = FastAPI(
    title="Adversarial Attack Orchestration API",
    description="API for configuring and managing ns-3 cyberattack orchestration simulations.",
    version="0.1.0",
)


# ---------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------

class TestStatus(str, Enum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    PREPARING = "PREPARING"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    CLEANING_UP = "CLEANING_UP"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


class NetworkConfiguration(BaseModel):
    # latency_ms: float = Field(default=50, ge=0)
    # jitter_ms: float = Field(default=5, ge=0)
    # packet_loss_percent: float = Field(default=1, ge=0, le=100)
    # bandwidth_mbps: float = Field(default=100, gt=0)
    latency_ms: float = Field(default=50, ge=0)
    Delay_ms: int = Field(default=50, ge=0)
    jitter_ms: int = Field(default=5, ge=0)
    dataRate_Mbps: int = Field(default=5, ge=0)
    packet_loss_percent: float = Field(default=0.05, ge=0, le=100)
    bandwidth_mbps: int = Field(default=100, gt=0)
    SimTime: int = Field(default=40, gt=5)
    # ReplayAttack: bool = Field(default=True)
    # BytefillAttack: bool = Field(default=True)


# parser.add_argument("--ReplayAttack", type=bool, default=False)
# parser.add_argument("--ReplayAmount", type=int, default=9)
# parser.add_argument("--BytefillAttack", type=bool, default=False)

class ApplicationConfiguration(BaseModel):
    ReplayAttack: bool = Field(default=True)
    BytefillAttack: bool = Field(default=True)
    MaxBytes : int = Field(default=200, ge=0)
    switchTimerSec : int = Field(default=5,gt=0)
    ReplayAmount: int = Field(default=9, gt=0)
    MessageCount: int = Field(default=20, gt=0)
    MessageIntervalSec: int = Field(default=1, gt=0)



class TestConfiguration(BaseModel):
    duration_seconds: int = Field(default=300, gt=0)
    network: NetworkConfiguration = Field(
        default_factory=NetworkConfiguration
    )
    # applications: dict[str, Any] = Field(default_factory=dict)
    applications: ApplicationConfiguration = Field(
        default_factory=ApplicationConfiguration
    )


class TestCreate(BaseModel):
    name: str = Field(min_length=1)
    description: str = ""
    configuration: TestConfiguration = Field(
        default_factory=TestConfiguration
    )


# ---------------------------------------------------------------------
# Dummy in-memory data
# ---------------------------------------------------------------------

tests: dict[str, dict] = {}

resources = {
    "physical-testbed-001": {
        "id": "physical-testbed-001",
        "type": "ns3-simulation-testbed",
        "status": "AVAILABLE",
        "allocated_to": None,
        "health": "HEALTHY",
    }
}

# Simulated worker state
worker = {
    "status": "IDLE",
    "active_test": None,
}

running_processes: dict[str, subprocess.Popen] = {}


# ---------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------

def now():
    return datetime.now(timezone.utc).isoformat()

def monitorProcess(process, test_id, test, resource, worker, processes=None):

    return_code = process.wait()

    if test["status"] != TestStatus.CANCELLED:
        if return_code == 0:
            test["status"] = TestStatus.COMPLETED
            print(f"Test {test_id} completed successfully.")
        else:
            test["status"] = TestStatus.FAILED
            print(f"Test {test_id} failed. Exit code: {return_code}")

        test["completed_at"] = now()

    test["return_code"] = return_code

    if processes is not None:
        processes.pop(test_id, None)

    resource["status"] = "AVAILABLE"
    resource["allocated_to"] = None

    worker["status"] = "IDLE"
    worker["active_test"] = None


def get_test(test_id: str) -> dict:
    test = tests.get(test_id)

    if test is None:
        raise HTTPException(
            status_code=404,
            detail="Test not found",
        )

    return test


def get_queue_position(test_id: str):
    queued = [
        test_id
        for test_id, test in tests.items()
        if tests[test_id]["status"] == TestStatus.QUEUED
    ]

    try:
        return queued.index(test_id) + 1
    except ValueError:
        return None


# ---------------------------------------------------------------------
# 1. Create test
# POST /api/v1/tests
# ---------------------------------------------------------------------

@app.post(
    "/api/v1/tests",
    status_code=status.HTTP_201_CREATED,
)
def create_test(request: TestCreate):

    test_id = f"test-{uuid4().hex[:8]}"

    test = {
        "id": test_id,
        "name": request.name,
        "description": request.description,
        "configuration": request.configuration.model_dump(),
        "status": TestStatus.CREATED,
        "created_at": now(),
        "started_at": None,
        "completed_at": None,
        "resource_id": None,
        "logs": [],
        "components": {},
    }

    tests[test_id] = test

    return {
        "id": test_id,
        "name": test["name"],
        "status": test["status"],
        "created_at": test["created_at"],
        "result_File_Destination" : "contrib/doe/capstone"
    }



# ---------------------------------------------------------------------
# 2. List tests
# GET /api/v1/tests
# ---------------------------------------------------------------------

@app.get("/api/v1/tests")
def list_tests():

    return {
        "tests": [
            {
                "id": test["id"],
                "name": test["name"],
                "status": test["status"],
                "created_at": test["created_at"],
            }
            for test in tests.values()
        ],
        "total": len(tests),
    }


# ---------------------------------------------------------------------
# 3. Get test details
# GET /api/v1/tests/{id}
# ---------------------------------------------------------------------

@app.get("/api/v1/tests/{test_id}")
def get_test_details(test_id: str):

    test = get_test(test_id)

    return test


# ---------------------------------------------------------------------
# 4. Start test
# POST /api/v1/tests/{id}/start
# ---------------------------------------------------------------------

# def test_checker(test_id: str):
#     test = get_test(test_id)
#     if(test["status"] != TestStatus.COMPLETED):
#         repo_root = Path(__file__).resolve().parents[2]
#         file_path = Path(test["result_File_Destination"])
#         if not file_path.is_absolute():
#             file_path = repo_root / file_path


#         print(file_path, flush=True)

#         if file_path.exists():
#             # print(f"\nFile path: {file_path}\n")
#             test["status"] = TestStatus.COMPLETED
#             log = ""
#             with open(file_path, "r") as file:
#                 log = file.read()
                
#             test["logs"].append({
#                         "timestamp": now(),
#                         "message": log,
#                     })

#         else:
#             print("File does not exist")
#             return {"Message":"Results not ready yet",
#                     "Job status": test["status"]}




@app.post(
    "/api/v1/tests/{test_id}/start",
    status_code=status.HTTP_202_ACCEPTED,
)
def start_test(test_id: str):

    test = get_test(test_id)

    if test["status"] != TestStatus.CREATED:
        raise HTTPException(
            status_code=409,
            detail="Test cannot be started in its current state",
        )

    test["status"] = TestStatus.QUEUED

    # Dummy FIFO scheduler: start immediately if resource is available.
    resource = resources["physical-testbed-001"]
    fileName = f"DoEProj/appFileExecutionTestLogs/{test["id"]}APITest.txt"
    test["result_File_Destination"] = fileName
    # subProcessFilePath = f"DoEProj/SubProcessLogs/{test["id"]}ProcessLogs.txt"

    if (
        resource["status"] == "AVAILABLE"
        and worker["status"] == "IDLE"
    ):
        resource["status"] = "BUSY"
        resource["allocated_to"] = test_id

        worker["status"] = "RUNNING"
        worker["active_test"] = test_id

        test["status"] = TestStatus.RUNNING
           #Ill fix the cppyy uncaught thing later on
        # message = ""
        # for key,value in test.items():
        #     message += f"{key}: {value}\n"

        network = test["configuration"]["network"]
        applications = test["configuration"]["applications"]
    # Delay_ms: int = Field(default=50, ge=0)
    # jitter_ms: int = Field(default=5, ge=0)
    # dataRate_Mbps: int = Field(default=5, ge=0)
    # packet_loss_percent: float = Field(default=0.05, ge=0, le=100)
    # bandwidth_mbps: int = Field(default=100, gt=0)
        message = f"Yo. I'm {test["id"]}"
        
        report = dedent(f"""
        ==================================================
                    ATTACK ORCHESTRATION TEST REPORT
        ==================================================

        TEST INFORMATION
        --------------------------------------------------
        Test ID      : {test["id"]}
        Test Name    : {test["name"]}
        Description  : {test["description"]}
        Status       : {test["status"].value}
        Created At   : {test["created_at"]}

        NETWORK CONFIGURATION
        --------------------------------------------------
        Latency      : {network["latency_ms"]} ms
        Delay        : {network["Delay_ms"]} ms
        Data Rate    : {network["dataRate_Mbps"]} Mbps
        Jitter       : {network["jitter_ms"]} ms
        Packet Loss  : {round((network["packet_loss_percent"] * 100),2)} %
        Bandwidth    : {network["bandwidth_mbps"]} Mbps
        Duration     : {network["SimTime"]} s 

        APPLICATION CONFIGURATION
        --------------------------------------------------
        Replay Attack : {"ENABLED" if applications["ReplayAttack"] else "DISABLED"}
        Payload Modification : {"ENABLED" if applications["BytefillAttack"] else "DISABLED"}
        Dual attack path traffic limit: {applications["MaxBytes"]} Mbs
        Switch timer (seconds): {applications["switchTimerSec"]}
        Sender message count: {applications["MessageCount"]}
        Message interval (seconds): {applications["MessageIntervalSec"]}
        """).strip() + "\n\n" #Duration is hardcoded for now
    # MessageCount: int = Field(default=20, gt=0)
    # MessageIntervalSec: int = Field(default=1, gt=0)


    
        env = os.environ.copy()
    
        env["CPPYY_UNCAUGHT_QUIET"] = "1"
        env["NS_LOG"] = (
            "LoggingPacketSink="
            "level_all|prefix_time|prefix_node|prefix_func|prefix_level"
        )
        repo_root = Path(__file__).resolve().parents[2]
        subProcessFilePath = (
            repo_root
            / "DoEProj"
            / "SubProcessLogs"
            / f"{test['id']}ProcessLogs.txt"
        )
        subProcessFilePath.parent.mkdir(parents=True, exist_ok=True)
        try:
            final_log_path = Path(repo_root) / fileName

            # Create missing parent directories
            final_log_path.parent.mkdir(parents=True, exist_ok=True)

            with open(final_log_path, "w", encoding="utf-8") as file:
                file.write(report)

            with open(subProcessFilePath, "w", encoding="utf-8") as log_file:
                process = subprocess.Popen(
                    [
                        "./ns3",
                        "run",
                        "DoEProj/Attacker_Controller_Test_Final.py",
                        "--",
                        f"--testArgs={message}",
                        f"--FilePath={fileName}",
                        f"--Latency={network["latency_ms"]}",
                        f"--Jitter={network["jitter_ms"]}",
                        f"--PacketLoss={network["packet_loss_percent"]}",
                        f"--Bandwidth={network["bandwidth_mbps"]}",
                        f"--DataRate={network["dataRate_Mbps"]}",
                        f"--Delay={network["Delay_ms"]}",
                        f"--ReplayAttack={str(applications['ReplayAttack']).lower()}",
                        f"--ReplayAmount={applications['ReplayAmount']}",
                        f"--BytefillAttack={str(applications['BytefillAttack']).lower()}",
                        f"--MaxData_MB={applications["MaxBytes"]}",
                        f"--SwitchTimerSec={applications["switchTimerSec"]}",
                        f"--MessageCount={applications["MessageCount"]}",
                        f"--MessageIntervalSec={applications["MessageIntervalSec"]}",
                        f"--SimTime={network["SimTime"]}"
                    ],
                    cwd=repo_root,
                    env=env,
                    stdout=log_file,
                    text=True,
                    stderr=subprocess.STDOUT,
                    start_new_session=True
                )
            running_processes[test_id] = process
            print(f"Started job: {test_id} process with PID: {process.pid}")
            monitor = threading.Thread(
                target=monitorProcess,
                args=(process, test_id, test, resource, worker, running_processes),
                daemon=True,
            )
            monitor.start()

            print(f"Monitoring thread active: {monitor.is_alive()}",flush=True)

        except Exception as e:
            print(
                "Failed to launch ns-3:",
                repr(e),
                flush=True
            )

            test["status"] = TestStatus.FAILED

            resource["status"] = "AVAILABLE"
            resource["allocated_to"] = None

            worker["status"] = "IDLE"
            worker["active_test"] = None

            return {
                "id": test_id,
                "status": test["status"],
                "error": str(e),
            }
        
        test["started_at"] = now()
        test["resource_id"] = resource["id"]

        test["components"] = {
            "ns3": "RUNNING",
            "ai_controller": "RUNNING",
            "physical_twin": "RUNNING",
            "digital_twin": "RUNNING",
        }

        test["logs"].append({
            "timestamp": now(),
            "message": "Test started (simulated).",
        })

        return {
            "id": test_id,
            "status": test["status"],
            "position_in_queue": get_queue_position(test_id),
        }
    else:
        print("Resources not available", flush=True)
        raise HTTPException(
            status_code=409,
            detail="Resources not available",
        )


# ---------------------------------------------------------------------
# 5. Cancel test
# POST /api/v1/tests/{id}/cancel
# ---------------------------------------------------------------------

@app.post("/api/v1/tests/{test_id}/cancel")
def cancel_test(test_id: str):

    test = get_test(test_id)

    if test["status"] in (
        TestStatus.COMPLETED,
        TestStatus.CANCELLED,
        TestStatus.FAILED,
    ):
        raise HTTPException(
            status_code=409,
            detail="Test is already in a terminal state",
        )

    test["status"] = TestStatus.CANCELLED
    test["completed_at"] = now()

    process = running_processes.get(test_id)
    if process is not None and process.poll() is None:
        process.terminate()

    # Release resource if this test owns it.
    resource = resources["physical-testbed-001"]

    if resource["allocated_to"] == test_id:
        resource["status"] = "AVAILABLE"
        resource["allocated_to"] = None

        worker["status"] = "IDLE"
        worker["active_test"] = None

    test["components"] = {
        component: "STOPPED"
        for component in test["components"]
    }

    test["logs"].append({
        "timestamp": now(),
        "message": "Test cancelled (simulated).",
    })

    return {
        "id": test_id,
        "status": test["status"],
    }


# ---------------------------------------------------------------------
# 6. Get test logs
# GET /api/v1/tests/{id}/logs
# ---------------------------------------------------------------------

@app.get("/api/v1/tests/{test_id}/logs")
def get_test_logs(test_id: str):
    test = get_test(test_id)
    repo_root = Path(__file__).resolve().parents[2]
    destination = test.get("result_File_Destination")
    if destination is None:
        return {
            "test_id": test_id,
            "status": test["status"],
            "logs": test["logs"],
            "message": "Results not ready yet",
        }

    file_path = Path(destination)
    if not file_path.is_absolute():
        file_path = repo_root / file_path

    if file_path.exists():
        with open(file_path, "r", encoding="utf-8") as file:
            log = file.read()

        if not any(entry["message"] == log for entry in test["logs"]):
            test["logs"].append({
                "timestamp": now(),
                "message": log,
            })
    else:
        return {
            "test_id": test_id,
            "status": test["status"],
            "logs": test["logs"],
            "message": "Results not ready yet",
        }

    return {
        "test_id": test_id,
        "status": test["status"],
        "logs": test["logs"],
    }


# ---------------------------------------------------------------------
# 7. List physical resources
# GET /api/v1/resources
# ---------------------------------------------------------------------

@app.get("/api/v1/resources")
def list_resources():

    return {
        "resources": list(resources.values()),
        "total": len(resources),
    }


# ---------------------------------------------------------------------
# 8. System health
# GET /api/v1/system/health
# ---------------------------------------------------------------------

@app.get("/api/v1/system/health")
def system_health():

    resource = resources["physical-testbed-001"]

    return {
        "backend": "HEALTHY",
        "scheduler": "RUNNING",
        "worker": worker["status"],
        "physical_resource": resource["status"],
        "queue_length": sum(
            1
            for test in tests.values()
            if test["status"] == TestStatus.QUEUED
        ),
    }


@app.get("/app")
@app.get("/app/")
def testbed_application():
    web_directory = Path(__file__).resolve().parents[1] / "web"
    return FileResponse(web_directory / "app.html")


app.mount(
    "/",
    StaticFiles(directory=Path(__file__).resolve().parents[1] / "web", html=True),
    name="website",
)
