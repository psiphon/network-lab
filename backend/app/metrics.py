from fastapi import APIRouter
from prometheus_client import CollectorRegistry, Counter, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

router = APIRouter()

_registry = CollectorRegistry()
chat_requests = Counter('home_lab_chat_requests_total', 'Total chat requests', registry=_registry)
tool_calls = Counter('home_lab_tool_calls_total', 'Total tool calls executed', registry=_registry)


@router.get('/metrics')
def metrics():
    return Response(generate_latest(_registry), media_type=CONTENT_TYPE_LATEST)
