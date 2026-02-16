from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.middleware.audit import AuditMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.services.kea_client import KeaClient
from app.orchestrator import router as orchestrator_router
from app.chat import router as chat_router
from app.dependencies import require_api_key
from app.metrics import router as metrics_router
import os

app = FastAPI(title="home-lab-backend")

# AuditMiddleware disabled temporarily because reading the request body in middleware interferes with downstream handlers
# app.add_middleware(AuditMiddleware)
app.add_middleware(RateLimitMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://frontend:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

KEA_URL = os.getenv("KEA_REST_URL", "http://127.0.0.1:8080")
kea = KeaClient(base_url=KEA_URL)

app.include_router(orchestrator_router, prefix="/api/orchestrate", tags=["orchestrator"], dependencies=[Depends(require_api_key)])
app.include_router(chat_router, prefix="/api/chat", tags=["chat"], dependencies=[Depends(require_api_key)])
app.include_router(metrics_router, prefix="", tags=["metrics"]) 


@app.get("/api/status")
async def status():
    return {"status": "ok"}


@app.get("/api/devices")
async def devices():
    leases_res = kea.list_leases()
    # If kea returned an error, return empty list
    if isinstance(leases_res, dict) and "error" in leases_res:
        return []
    if isinstance(leases_res, dict) and "leases" in leases_res:
        return leases_res["leases"]
    if isinstance(leases_res, list):
        return leases_res
    return []


@app.post("/api/dhcp/reserve")
async def reserve(payload: dict):
    # payload: {hostname, mac, ip}
    required = ["hostname", "mac", "ip"]
    for k in required:
        if k not in payload:
            raise HTTPException(status_code=400, detail=f"missing {k}")
    res = kea.reserve_static_lease(payload["mac"], payload["ip"], payload["hostname"])
    return {"result": res}
