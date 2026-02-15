import os
import sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
BACKEND = os.path.join(ROOT, 'backend')
sys.path.insert(0, BACKEND)

@pytest.fixture(autouse=True)
def tmp_env(tmp_path, monkeypatch):
    # Ensure logs directory exists inside test workspace
    logs = os.path.join(ROOT, 'infrastructure', 'logs')
    os.makedirs(logs, exist_ok=True)
    yield
