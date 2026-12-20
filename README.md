# SmartViz — Data Visualization Studio

SmartViz is a lightweight, browser-based analytics application built with **FastAPI, Pandas, HTML, CSS, JavaScript and Chart.js**. Upload a CSV or Excel file, inspect its structure and data quality, and create interactive visualizations.

## Features

- Upload CSV, XLSX and XLS files (15 MB maximum).
- Preview the first eight records and inspect row/column counts.
- Review missing values, duplicate rows and numeric/categorical field counts.
- Generate bar, line, doughnut/pie and histogram charts.
- JSON API with validation and useful HTTP error messages.
- Responsive dashboard layout and sample sales dataset.
- Automated API tests and GitHub Actions workflow.

## Requirements

- Python 3.10 or newer
- pip
- Internet connection for the Chart.js and Google Fonts CDN assets (the API itself runs locally)

## Run locally (Windows)

```powershell
# 1. Extract the ZIP and open the SmartViz folder in a terminal
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

## Run locally (macOS / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Open **http://127.0.0.1:8000** in your browser. API documentation is available at **http://127.0.0.1:8000/docs** and the health check is **http://127.0.0.1:8000/health**.

## Try the sample data

Upload `sample_data/sales_sample.csv` from the dashboard.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Dashboard |
| GET | `/health` | Health check |
| POST | `/api/upload` | Upload a CSV / Excel dataset |
| GET | `/api/datasets/{id}/summary` | Dataset profile and numeric statistics |
| GET | `/api/datasets/{id}/chart?column=sales&chart_type=bar` | Chart-ready data |
| DELETE | `/api/datasets/{id}` | Remove an uploaded dataset |

Supported `chart_type` values: `bar`, `line`, `pie`, `histogram`.

## Run tests

```bash
pytest -q
```

## Project structure

```text
SmartViz/
├── main.py
├── requirements.txt
├── README.md
├── Jenkinsfile
├── .gitignore
├── .github/workflows/ci-cd.yml
├── static/
│   ├── script.js
│   └── styles.css
├── templates/index.html
├── sample_data/sales_sample.csv
└── tests/test_app.py
```

## Architecture and deployment notes

The browser sends files to FastAPI. Pandas parses the dataset and the API returns a dataset ID plus preview/profile/chart data. Chart.js renders the visualization in the browser.

**Important:** uploaded datasets are kept in process memory. They are cleared when the server restarts and are not shared between multiple application workers. This is appropriate for a self-contained demo/student portfolio deployment; production multi-user deployments should use authenticated sessions and durable object storage/database-backed metadata. Configure HTTPS, authentication, upload quotas and retention policies before exposing sensitive datasets publicly.

## Troubleshooting

- If `python` is not recognized on Windows, install Python 3.10+ and enable the Python PATH option, then use `py` in place of `python`.
- If upload fails, check that the file is `.csv`, `.xlsx` or `.xls` and under 15 MB.
- If an Excel file cannot be read, ensure it is a valid workbook and that `openpyxl` / `xlrd` installed successfully.
- If the chart area is blank, check the browser connection to the Chart.js CDN and the browser developer console.
