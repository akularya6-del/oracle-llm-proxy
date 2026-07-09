import os
import sys

from fastapi.testclient import TestClient

# Add the backend dir to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "backend")))

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://oracle:changeme@localhost:5432/oracle")
os.environ.setdefault("DATABASE_URL_SYNC", "postgresql+psycopg://oracle:changeme@localhost:5432/oracle")
os.environ.setdefault("BEDROCK_API_KEY", "test-key-for-validation")
os.environ.setdefault("BEDROCK_PROXY_URL", "http://localhost:8080/v1")
os.environ.setdefault("TAVILY_API_KEY", "test-tavily-key")

from oracle.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

if __name__ == "__main__":
    test_health()
