"""SmartViz: lightweight CSV/Excel analytics and visualization dashboard."""
from __future__ import annotations

import io
import uuid
from typing import Any

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

APP_DIR = __import__("pathlib").Path(__file__).resolve().parent
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
# In-memory storage keeps this starter deployment self-contained. Use object storage
# and a database for multi-worker/production deployments.
DATASETS: dict[str, pd.DataFrame] = {}

app = FastAPI(title="SmartViz", description="Explore CSV and Excel data with interactive charts.", version="2.0.0")
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


def _dataset(dataset_id: str) -> pd.DataFrame:
    frame = DATASETS.get(dataset_id)
    if frame is None:
        raise HTTPException(status_code=404, detail="Dataset not found. Please upload it again.")
    return frame


def _json_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        value = value.item()
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def _read_frame(filename: str, raw: bytes) -> pd.DataFrame:
    suffix = __import__("pathlib").Path(filename).suffix.lower()
    try:
        if suffix == ".csv":
            frame = pd.read_csv(io.BytesIO(raw))
        else:
            frame = pd.read_excel(io.BytesIO(raw))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read this file: {exc}") from exc
    if frame.empty or len(frame.columns) == 0:
        raise HTTPException(status_code=400, detail="The uploaded file has no data rows or columns.")
    if len(frame.columns) > 100:
        raise HTTPException(status_code=400, detail="Please upload a dataset with 100 columns or fewer.")
    frame.columns = [str(col).strip() or f"column_{i + 1}" for i, col in enumerate(frame.columns)]
    if frame.columns.duplicated().any():
        raise HTTPException(status_code=400, detail="Column names must be unique. Please rename duplicate columns.")
    return frame


@app.get("/", response_class=HTMLResponse)
async def home() -> HTMLResponse:
    return HTMLResponse((APP_DIR / "templates" / "index.html").read_text(encoding="utf-8"))


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "app": "SmartViz", "version": app.version}


@app.post("/api/upload")
async def upload_dataset(file: UploadFile = File(...)) -> dict[str, Any]:
    filename = file.filename or ""
    suffix = __import__("pathlib").Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported file type. Upload a CSV, XLSX or XLS file.")
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="File is too large. Maximum upload size is 15 MB.")
    frame = _read_frame(filename, raw)
    dataset_id = uuid.uuid4().hex
    DATASETS[dataset_id] = frame
    return {
        "dataset_id": dataset_id,
        "filename": filename,
        "rows": int(frame.shape[0]),
        "columns": int(frame.shape[1]),
        "column_names": frame.columns.tolist(),
        "preview": [{str(k): _json_value(v) for k, v in row.items()} for row in frame.head(8).to_dict(orient="records")],
        "missing_values": int(frame.isna().sum().sum()),
    }


@app.get("/api/datasets/{dataset_id}/summary")
async def dataset_summary(dataset_id: str) -> dict[str, Any]:
    frame = _dataset(dataset_id)
    numeric = frame.select_dtypes(include="number")
    stats: dict[str, Any] = {}
    for col in numeric.columns:
        series = numeric[col].dropna()
        stats[str(col)] = {
            "mean": round(float(series.mean()), 3) if not series.empty else None,
            "median": round(float(series.median()), 3) if not series.empty else None,
            "min": _json_value(series.min()) if not series.empty else None,
            "max": _json_value(series.max()) if not series.empty else None,
        }
    return {
        "rows": int(frame.shape[0]), "columns": int(frame.shape[1]),
        "missing_values": int(frame.isna().sum().sum()),
        "duplicate_rows": int(frame.duplicated().sum()),
        "numeric_columns": numeric.columns.tolist(),
        "categorical_columns": frame.select_dtypes(exclude="number").columns.tolist(),
        "statistics": stats,
    }


@app.get("/api/datasets/{dataset_id}/chart")
async def chart_data(dataset_id: str, column: str, chart_type: str = "bar", limit: int = 20) -> dict[str, Any]:
    frame = _dataset(dataset_id)
    if column not in frame.columns:
        raise HTTPException(status_code=404, detail=f"Column '{column}' was not found.")
    if chart_type not in {"bar", "pie", "line", "histogram"}:
        raise HTTPException(status_code=400, detail="Chart type must be bar, pie, line or histogram.")
    limit = max(2, min(limit, 50))
    series = frame[column].dropna()
    if series.empty:
        raise HTTPException(status_code=400, detail="This column contains no usable values.")
    if chart_type == "histogram":
        numeric = pd.to_numeric(series, errors="coerce").dropna()
        if numeric.empty:
            raise HTTPException(status_code=400, detail="Histogram requires a numeric column.")
        counts, edges = __import__("numpy").histogram(numeric, bins=min(12, max(5, int(numeric.nunique() ** 0.5))))
        labels = [f"{edges[i]:.2f} – {edges[i + 1]:.2f}" for i in range(len(counts))]
        values = counts.tolist()
    elif chart_type == "line" and pd.api.types.is_numeric_dtype(series):
        values_series = pd.to_numeric(series, errors="coerce").dropna().head(500)
        labels, values = [str(i + 1) for i in range(len(values_series))], [float(v) for v in values_series]
    else:
        counts = series.astype(str).value_counts().head(limit)
        labels, values = counts.index.tolist(), [int(v) for v in counts.values]
    return {"column": column, "chart_type": chart_type, "labels": labels, "values": values, "total": int(len(series))}


@app.delete("/api/datasets/{dataset_id}")
async def delete_dataset(dataset_id: str) -> dict[str, str]:
    if DATASETS.pop(dataset_id, None) is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    return {"message": "Dataset removed."}


# Backwards-compatible routes for the original prototype.
@app.post("/upload")
async def legacy_upload(file: UploadFile = File(...)) -> dict[str, Any]:
    return await upload_dataset(file)


@app.get("/chart")
async def legacy_chart(column: str, dataset_id: str, chart_type: str = "bar") -> dict[str, Any]:
    return await chart_data(dataset_id, column, chart_type)
