import time
import uuid
import json
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from typing import Callable

LOG_PATH = "/var/log/home_lab/backend-audit.log"


class AuditMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable):
        request_id = str(uuid.uuid4())
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        entry = {
            "timestamp": ts,
            "request_id": request_id,
            "path": request.url.path,
            "method": request.method,
            "client": request.client.host if request.client else None
        }
        try:
            body = await request.json()
            entry["request"] = body
        except Exception:
            entry["request"] = None

        # write pre-call audit
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")

        response = await call_next(request)

        # write outcome
        entry_out = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                     "request_id": request_id,
                     "status_code": response.status_code}
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry_out) + "\n")

        return response
