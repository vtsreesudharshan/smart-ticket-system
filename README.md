# AI-Powered Smart Support Ticket Management System

Flask + SQLite + scikit-learn web app. Users submit support tickets; a trained ML model
classifies each into one of 5 categories and predicts a priority (Low / Medium / High).

## Architecture / flow

```
Browser (Bootstrap + JS)
   |  fetch() JSON
   v
Flask REST API (app.py) --validate--> validators.py
   |
   |-- POST /api/tickets --> ml/predict.py (TF-IDF + Logistic Regression + urgency rules)
   |
   v
SQLite (tickets.db, schema.sql)  <--  GET /api/stats for dashboard analytics
```

## Project structure

```
app.py                  Flask app factory + REST routes + error handlers
db.py                   SQLite connection helpers, schema init
validators.py           Input validation for create/update
schema.sql              Database schema
ml/generate_dataset.py  Builds data/tickets_dataset.csv (1500 labelled tickets)
ml/train_model.py       Trains + evaluates + saves models/ticket_model.joblib
ml/predict.py           Loads model, classify(title, description)
templates/index.html, static/css/style.css, static/js/app.js   Dashboard UI
tests/test_api.py       pytest suite (API + model)
```

## Setup

```bash
git clone <your-repo-url> && cd smart-ticket-system
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt

python ml/generate_dataset.py     # optional: dataset is already included
python ml/train_model.py          # trains and saves models/ticket_model.joblib
python app.py                     # http://127.0.0.1:5000
python -m pytest -q               # run tests
```

## REST API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/tickets` | Create ticket (runs ML prediction) |
| GET | `/api/tickets?category=&priority=&status=` | List / filter |
| GET | `/api/tickets/<id>` | Get one |
| PUT/PATCH | `/api/tickets/<id>` | Update status, category, priority, title, description |
| DELETE | `/api/tickets/<id>` | Delete |
| GET | `/api/stats` | Totals, open/resolved, by category, high priority |

Errors return JSON `{"error": "...", "details": {...}}` with 400 / 404 / 405 / 500 / 503.

## ML notes and limitations

- The dataset is **synthetic** (template-generated, 1500 rows) because no public dataset matches the
  required label set. Category accuracy on its own test split is ~100% because templates repeat;
  priority accuracy (~86%) is the more honest number (it includes 4% label noise).
- On unseen phrasing, categories still generalise well, but confidence is lower.
- A rule layer escalates emergency wording (outage, hacked, urgent...) to High as a safety net.
- Next step: extend the dataset with real tickets and retrain; the pipeline does not change.
