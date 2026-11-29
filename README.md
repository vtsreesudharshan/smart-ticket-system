# AI-Powered Smart Support Ticket Management System

Flask + SQLite + scikit-learn web app with OpenTelemetry observability.
Customers submit support tickets; a trained ML model classifies each one into one of 5
categories and predicts a priority (Low / Medium / High). Agents filter tickets, update their
status and correct wrong AI predictions from a dashboard.

## Features

- Ticket submission through a web form and a REST API, with strict input validation
- Automatic **category** and **priority** prediction (TF-IDF + scikit-learn classifier)
- Rule-based safety net that escalates emergency wording (outage, hacked, urgent...) to High
- Dashboard with filtering, status updates, manual correction of AI predictions and statistics
- **OpenTelemetry traces, metrics and logs** for requests, the ML step and database queries
- pytest suites for the API, the model and the telemetry

## Architecture / flow

```
Browser (dashboard)
   |  fetch() JSON
   v
Flask REST API (app.py) --validate--> validators.py
   |
   |-- POST /api/tickets --> ml/predict.py (TF-IDF + model + urgency rules)
   |
   v
SQLite (tickets.db, schema.sql)  <--  GET /api/stats for dashboard analytics

Telemetry:  app --OTLP--> OpenTelemetry Collector --> Jaeger (traces) / console (metrics, logs)
            or, without Docker:  app --> terminal (console exporters)
```

Request flow for `POST /api/tickets`:
JSON body -> validate -> ML classify (category + priority) -> rule-based escalation ->
INSERT into SQLite -> `201` JSON response.

## Project structure

```
app.py                       Flask app factory, REST routes, error handlers
db.py                        SQLite helpers, schema init, traced connection wrapper
validators.py                Input validation for create / update
schema.sql                   Database schema
telemetry.py                 OpenTelemetry setup (traces, metrics, logs) + metric instruments
ml/generate_dataset.py       Builds data/tickets_dataset.csv (1500 labelled tickets)
ml/train_model.py            Trains, compares, evaluates and saves models/ticket_model.joblib
ml/predict.py                Loads the model; classify(title, description)
templates/, static/          Dashboard UI
tests/test_api.py            pytest suite: API + model
tests/test_telemetry.py      pytest suite: traces, metrics, logs (in-memory exporters)
observability/               OpenTelemetry Collector config
docker-compose.observability.yml   Optional local Collector + Jaeger
requirements.txt             Python dependencies
```

## Setup

Requires Python 3.10 or newer.

**Windows (PowerShell)**

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

python ml/train_model.py          # trains and saves models/ticket_model.joblib
python app.py                     # http://127.0.0.1:5000
python -m pytest -q               # run the tests (expect 12 passed)
```

**macOS / Linux**

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

python ml/train_model.py
python app.py
python -m pytest -q
```

`ml/generate_dataset.py` is optional: the dataset is already included. A trained model is
included too, so `train_model.py` is only needed if you change the data or want to retrain.

## REST API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/tickets` | Create a ticket (runs the ML prediction) |
| GET | `/api/tickets?category=&priority=&status=` | List / filter |
| GET | `/api/tickets/<id>` | Get one ticket |
| PUT / PATCH | `/api/tickets/<id>` | Update status, category, priority, title, description |
| DELETE | `/api/tickets/<id>` | Delete |
| GET | `/api/stats` | Totals, open / resolved, by category, high priority |

Errors return JSON `{"error": "...", "details": {...}}` with status 400 / 404 / 405 / 500 / 503.

Example:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:5000/api/tickets -ContentType "application/json" `
  -Body '{"customer_name":"Asha K","email":"asha@example.com","title":"Charged twice this month","description":"I was charged twice for my subscription, please refund immediately."}'
```

## Observability (OpenTelemetry)

The app emits traces, metrics and logs. Telemetry is enabled by default when you run
`python app.py`, and disabled automatically under tests.

### Option A: view telemetry in the terminal (no Docker needed)

```powershell
venv\Scripts\activate
$env:OTEL_TRACES_EXPORTER="console"
$env:OTEL_METRICS_EXPORTER="console"
$env:OTEL_LOGS_EXPORTER="console"
$env:OTEL_METRIC_EXPORT_INTERVAL="5000"     # push metrics every 5 s (default is 60 s)
python app.py
```

macOS / Linux: use `export OTEL_TRACES_EXPORTER=console` and so on.
The `$env:` settings last only for that PowerShell window, so repeat them in each new window.

### Option B: Collector + Jaeger UI (requires Docker Desktop)

```powershell
docker compose -f docker-compose.observability.yml up -d
python app.py                                # default exporters send to localhost:4317
```

- Traces: open http://localhost:16686, choose service `smart-ticket-system`, click **Find Traces**.
- Metrics and logs: `docker compose -f docker-compose.observability.yml logs -f otel-collector`
- Stop: `docker compose -f docker-compose.observability.yml down`

Docker only runs this optional telemetry backend. The application itself does not need Docker.

### Configuration

| Env var | Purpose |
|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Collector / backend address (default `http://localhost:4317`) |
| `OTEL_SERVICE_NAME` | Service name (default `smart-ticket-system`) |
| `OTEL_RESOURCE_ATTRIBUTES` | Extra resource attributes, e.g. `deployment.environment=prod` |
| `OTEL_TRACES_EXPORTER` / `OTEL_METRICS_EXPORTER` / `OTEL_LOGS_EXPORTER` | `otlp` (default), `console` or `none` |
| `OTEL_METRIC_EXPORT_INTERVAL` | Metric push interval in ms (default 60000) |
| `OTEL_SDK_DISABLED` | `true` turns all telemetry off |

Telemetry is off when `TESTING` is set; pass `TELEMETRY_ENABLED` in the app config to override.
If no collector is running, the app keeps working; exports just fail quietly in the background.

### Traces

One trace per request: Flask server span -> `ticket.validate` -> `ml.classify`
(`ml.predict.category`, `ml.predict.priority`) -> one CLIENT span per SQLite query
(`INSERT tickets`, `COMMIT`, ...). Failed requests record the exception and an ERROR status.
`/static/*` is not traced.

### Metrics

In addition to the standard Flask `http.server.*` metrics:

| Metric | Type | Attributes |
|---|---|---|
| `ticket.created` | counter | `ticket.category`, `ticket.priority` |
| `ticket.updated`, `ticket.deleted` | counter | - |
| `ticket.status_changes` | counter | `ticket.status` (new status) |
| `ticket.prediction.corrections` | counter | `ticket.field` - agent changed the AI's category / priority |
| `ticket.validation.failures` | counter | `operation`, `field` |
| `ticket.count` | gauge | `ticket.status` - current tickets per status |
| `ml.classification.duration` | histogram (s) | `ml.escalated_by_rule` |
| `ml.prediction.confidence` | histogram | `ml.target` |
| `ml.priority.escalations` | counter | rule layer raised priority to High |
| `db.client.operation.duration` | histogram (s) | `db.operation`, `db.sql.table` |

### Logs

Standard `logging` records are exported over OTLP with `trace_id` / `span_id`, so you can jump
from a log line to its trace by searching the Trace ID in Jaeger. The console output also shows
the trace and span ids.

### Privacy

Names, emails, ticket titles / descriptions and SQL bind values are never put in spans, metric
attributes or logs - only ids, enum values and SQL text with `?` placeholders.

### What to look at

| Question | Where to look |
|---|---|
| Is the app slow? | Long spans in Jaeger; `ml.classification.duration`, `db.client.operation.duration` |
| Is the AI often wrong? | `ticket.prediction.corrections` rising |
| Is the model unsure? | `ml.prediction.confidence` clustered at low values |
| Are users sending bad data? | `ticket.validation.failures` by field |
| Are there errors? | Jaeger tag `error=true`; ERROR log lines |

## Testing

```powershell
python -m pytest -q
```

- `tests/test_api.py` - 6 tests: model predictions, ticket creation, validation, bad JSON,
  get / update / delete, filters and statistics
- `tests/test_telemetry.py` - 6 tests: correlated traces, SQL spans without bound values,
  business and ML metrics, prediction-correction metric, log-to-trace correlation, error recording

## ML notes and limitations

- Each target (category, priority) has its own scikit-learn pipeline: TF-IDF (unigrams + bigrams)
  followed by Logistic Regression or Multinomial Naive Bayes. Both are compared with 5-fold
  cross-validation (macro-F1) and the better one is kept, then checked on a held-out 20% test split.
- The dataset is **synthetic** (template-generated, 1500 rows, 300 per category) because no public
  dataset matches the required labels. Category accuracy on its own test split is ~100% because the
  templates repeat; priority accuracy (~86%, which includes 4% label noise) is the more honest
  number. Real tickets will score lower.
- A rule layer escalates emergency wording (outage, hacked, urgent...) to High as a safety net.
- Next step: retrain on real, anonymised tickets; the pipeline does not change.

## Known limitations

- The dev server runs with `debug=True` and CORS allows all origins (`*`); change both for production.
- No authentication or user roles.
- SQLite suits a single instance; there is no pagination on the ticket list.
- The keyword-based urgency rule can miss unusual wording or over-escalate polite uses of "urgent".

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'opentelemetry'` | Activate the venv and run `pip install -r requirements.txt` |
| Editor shows "Import opentelemetry could not be resolved" | Select the interpreter inside `venv\` (VS Code: Ctrl+Shift+P -> Python: Select Interpreter) |
| `docker` is not recognized | Docker is optional. Use Option A, or install Docker Desktop and open a new terminal |
| "Address already in use" | An earlier copy of the app is still running; stop it with Ctrl+C |
| Model not found (HTTP 503) | Run `python ml/train_model.py` |
| Want to reset tickets | Stop the app and delete `tickets.db`; it is recreated automatically |
| No telemetry visible | Check `OTEL_SDK_DISABLED` is not `true`; try the console exporters (Option A) |
