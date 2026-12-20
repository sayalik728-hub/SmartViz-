from fastapi.testclient import TestClient
from main import app, DATASETS

client = TestClient(app)


def setup_function():
    DATASETS.clear()


def upload_csv(content=b"team,sales\nA,10\nB,20\nA,30\n"):
    return client.post("/api/upload", files={"file": ("sales.csv", content, "text/csv")})


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_upload_and_preview():
    response = upload_csv()
    assert response.status_code == 200
    data = response.json()
    assert data["rows"] == 3
    assert data["column_names"] == ["team", "sales"]
    assert len(data["preview"]) == 3


def test_summary_and_chart():
    dataset_id = upload_csv().json()["dataset_id"]
    summary = client.get(f"/api/datasets/{dataset_id}/summary").json()
    assert summary["duplicate_rows"] == 0
    chart = client.get(f"/api/datasets/{dataset_id}/chart", params={"column": "team"}).json()
    assert chart["labels"] == ["A", "B"]
    assert chart["values"] == [2, 1]


def test_rejects_unsupported_file():
    response = client.post("/api/upload", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert response.status_code == 415


def test_rejects_unknown_column():
    dataset_id = upload_csv().json()["dataset_id"]
    response = client.get(f"/api/datasets/{dataset_id}/chart", params={"column": "missing"})
    assert response.status_code == 404


def test_histogram_numeric_column():
    dataset_id = upload_csv().json()["dataset_id"]
    response = client.get(f"/api/datasets/{dataset_id}/chart", params={"column": "sales", "chart_type": "histogram"})
    assert response.status_code == 200
    assert sum(response.json()["values"]) == 3
