"""后端 API 连通性测试（需要本地服务运行中）。

由项目作者手写，收录进 tests/ 时做了两处加固：
1. 服务未启动时自动跳过（skip），不影响离线单元测试；
2. 知识库 ID 改为运行时动态查询，不再硬编码，换机器也能跑。

运行方式：先启动后端（run_server.py），再执行 pytest。
"""
import pytest
import requests

BASE_URL = "http://127.0.0.1:8000"
TIMEOUT = 15


def _server_up() -> bool:
    try:
        return requests.get(f"{BASE_URL}/api/health", timeout=2).status_code == 200
    except requests.ConnectionError:
        return False


def _first_kb_id() -> str:
    r = requests.get(f"{BASE_URL}/api/knowledge-bases", timeout=TIMEOUT)
    r.raise_for_status()
    kbs = r.json()
    assert kbs, "没有任何知识库，请先上传 PDF 构建知识库"
    return kbs[0]["id"]


pytestmark = pytest.mark.skipif(not _server_up(), reason="后端服务未运行（127.0.0.1:8000）")


def test_模型列表():
    r = requests.get(f"{BASE_URL}/api/models", timeout=TIMEOUT)
    assert r.status_code == 200
    assert isinstance(r.json(), list)
    assert len(r.json()) > 0
    providers = [m["provider"] for m in r.json()]
    assert "deepseek" in providers


def test_rag检索():
    payload = {
        "query": "额定功率是多少",
        "knowledge_base_id": _first_kb_id(),
        "top_k": 3,
        "similarity_threshold": 0.0,
        "search_type": "similarity",
    }
    r = requests.post(f"{BASE_URL}/api/rag/search", json=payload, timeout=TIMEOUT)
    assert r.status_code == 200
    assert r.json()["query"] == "额定功率是多少"
    assert len(r.json()["results"]) > 0
    assert len(r.json()["results"]) <= 3
    assert "source" in r.json()["results"][0]
    assert r.json()["results"][0]["score"] > 0


def test_rag检索_空问题():
    payload = {"query": "", "knowledge_base_id": _first_kb_id(), "top_k": 3}
    r = requests.post(f"{BASE_URL}/api/rag/search", json=payload, timeout=TIMEOUT)
    assert r.status_code == 422
