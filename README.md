# AI-Powered Smart Support Ticket Management System

A web application where customers submit support tickets and a trained machine-learning model
automatically **classifies each ticket into one of 5 categories** and **predicts its priority**
(Low / Medium / High). Agents manage tickets on a dashboard.

**Stack:** Flask (REST API) · SQLite · scikit-learn (TF-IDF + Logistic Regression) · Bootstrap 5 + vanilla JavaScript

---

## Features

- Create tickets through a form; validation errors are shown next to the field that caused them
- Automatic **category** (Technical Issue, Billing, Account Access, Feature Request, General Query)
  and **priority** prediction, each stored with the model's confidence
- Rule-based safety net that escalates emergency wording (outage, hacked, urgent...) to High
- Dashboard with live statistics, category filters, priority filter, search and pagination
- Change ticket status (Open / In Progress / Resolved), delete tickets, export the current list as CSV
- JSON REST API with consistent error responses
- pytest suite for the API and the model

## How it works

```
Browser (Bootstrap + JS)
   |  fetch() JSON
   v
Flask REST API (app.py) --validate--> validators.py
   |
   |-- POST /api/tickets --> ml/predict.py (TF-IDF + Logistic Regression + urgency rules)
   |
   v
SQLite (tickets.db, schema.sql)  <--  GET /api/stats for the dashboard statistics
```

## Project structure

```
smart-ticket-system/
├── app.py                  Flask app factory, REST routes, error handlers
├── db.py                   SQLite connection helpers, schema initialisation
├── validators.py           Input validation for create / update
├── schema.sql              Database schema (applied automatically at start-up)
├── requirements.txt        Python dependencies
├── ml/
│   ├── generate_dataset.py Builds data/tickets_dataset.csv (1,500 labelled tickets)
│   ├── train_model.py      Trains, evaluates and saves models/ticket_model.joblib
│   └── predict.py          Loads the model; classify(title, description)
├── data/tickets_dataset.csv
├── models/ticket_model.joblib
├── templates/index.html    Dashboard page (its CSS and JavaScript are inline)
├── static/                 Earlier version of the CSS/JS; not used by the current page
└── tests/test_api.py       pytest suite (API + model)
```

---

## Prerequisites

- **Python 3.9 or newer** (developed on 3.14, re-tested on 3.12)
- `pip` (comes with Python)
- A web browser and an **internet connection** (the page loads Bootstrap, Bootstrap Icons and the
  Poppins font from a CDN)

## Setup

Run these from the project folder (the one containing `app.py`).

**1. Create and activate a virtual environment**

| System | Commands |
|---|---|
| Windows (PowerShell) | `python -m venv venv` then `venv\Scripts\Activate.ps1` |
| Windows (Command Prompt) | `python -m venv venv` then `venv\Scripts\activate.bat` |
| macOS / Linux | `python3 -m venv venv` then `source venv/bin/activate` |

Your prompt should now start with `(venv)`.

**2. Install the dependencies**

```bash
pip install -r requirements.txt
```

**3. (Optional) Rebuild the dataset and retrain the model**

The repository already includes the dataset and a trained model, so you can skip this step.
Run it if the model file is missing or if you see a scikit-learn version warning.

```bash
python ml/generate_dataset.py     # writes data/tickets_dataset.csv
python ml/train_model.py          # prints evaluation scores, saves models/ticket_model.joblib
```

## Run the application

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser. The database file `tickets.db` is created
automatically on first start. Stop the server with `Ctrl + C`.

## Using the dashboard

1. Click **Create New Ticket** (or **Create Ticket**), fill in name, email, subject and description,
   then submit. A message shows the category and priority the model assigned.
2. Each ticket card shows the predicted category with a "% sure" confidence, the priority badge and
   the status. Use the status dropdown to move a ticket to In Progress or Resolved.
3. Filter with the **Category** and **Priority** dropdowns or by clicking a chip under
   **Top Categories**. Use the search box in the top bar to search names, subjects, emails and categories.
4. Open the **⋮** menu on a ticket to delete it. **Export** downloads the current list as `tickets.csv`.

The sidebar icons, language selector, settings button and avatar in the top bar are visual
placeholders and do not do anything yet.

---

## REST API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/tickets` | Create a ticket (runs the ML prediction) |
| GET | `/api/tickets?category=&priority=&status=` | List tickets, newest first; all filters optional |
| GET | `/api/tickets/<id>` | Get one ticket |
| PUT / PATCH | `/api/tickets/<id>` | Update `status`, `category`, `priority`, `title` or `description` |
| DELETE | `/api/tickets/<id>` | Delete a ticket |
| GET | `/api/stats` | Totals, open / resolved, counts by status and category, high priority |

Allowed values: **category** = Technical Issue, Billing, Account Access, Feature Request,
General Query · **priority** = Low, Medium, High · **status** = Open, In Progress, Resolved.

Field rules for creating a ticket: `customer_name` 2-80 characters, valid `email`,
`title` 5-120 characters, `description` 10-2000 characters.

### Example requests

Create a ticket (macOS / Linux / Git Bash):

```bash
curl -X POST http://127.0.0.1:5000/api/tickets \
  -H "Content-Type: application/json" \
  -d '{"customer_name":"Asha K","email":"asha@example.com","title":"Charged twice this month","description":"I was charged twice for my subscription, please refund immediately."}'
```

Create a ticket (Windows PowerShell):

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/api/tickets `
  -ContentType "application/json" `
  -Body '{"customer_name":"Asha K","email":"asha@example.com","title":"Charged twice this month","description":"I was charged twice for my subscription, please refund immediately."}'
```

Response (`201 Created`):

```json
{
  "id": 1,
  "title": "Charged twice this month",
  "description": "I was charged twice for my subscription, please refund immediately.",
  "customer_name": "Asha K",
  "email": "asha@example.com",
  "category": "Billing",
  "category_conf": 0.961,
  "priority": "High",
  "priority_conf": 0.878,
  "status": "Open",
  "created_at": "2026-11-28 15:54:58",
  "updated_at": "2026-11-28 15:54:58"
}
```

`created_at` and `updated_at` are stored in UTC.

Other calls:

```bash
curl "http://127.0.0.1:5000/api/tickets?priority=High"          # filter
curl http://127.0.0.1:5000/api/stats                            # statistics
curl -X PUT http://127.0.0.1:5000/api/tickets/1 \
  -H "Content-Type: application/json" -d '{"status":"In Progress"}'
curl -X DELETE http://127.0.0.1:5000/api/tickets/1
```

### Errors

Errors are always JSON: `{"error": "...", "details": {...}}`. `details` is present for validation errors.

| Status | Meaning |
|---|---|
| 400 | Validation failed, invalid filter value, or malformed JSON |
| 404 | Ticket or route not found |
| 405 | Method not allowed |
| 503 | The model file is missing; run `python ml/train_model.py` |
| 500 | Unexpected server error (details are logged, not returned) |

Example (`400`) for an invalid ticket:

```json
{
  "error": "Validation failed",
  "details": {
    "customer_name": "Name is required (2-80 characters).",
    "email": "A valid email address is required.",
    "title": "Title is required (5-120 characters).",
    "description": "Description is required (10-2000 characters)."
  }
}
```

---

## Run the tests

```bash
python -m pytest -q
```

The suite has 6 tests covering model predictions, ticket creation, validation, malformed JSON,
the get / update / delete cycle, filters and statistics. Each test uses its own temporary
database, so your real `tickets.db` is never touched.

## Configuration and resetting data

- **Database location:** `tickets.db` in the project folder (set in `create_app()` in `app.py`).
- **Reset all tickets:** stop the server, delete `tickets.db`, start the server again.
- **Different port:** run `flask --app app run --port 5001`. The page calls the API at the address in
  the `API_BASE` constant near the top of the script in `templates/index.html`
  (default `http://127.0.0.1:5000`). Update it to match, or set it to `""` to use the same address as the page.
- **Debug mode:** `python app.py` starts Flask in debug mode for development. Do not use it in production.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Model not found` or HTTP 503 | Run `python ml/train_model.py` to create `models/ticket_model.joblib` |
| `ModuleNotFoundError: No module named 'ml'` or `'app'` | Run commands from the project folder, the one containing `app.py` |
| PowerShell says running scripts is disabled | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`, then activate again, or use Command Prompt |
| scikit-learn version warning when the app starts | The saved model was trained with another version. Retrain with `python ml/train_model.py` |
| Page looks unstyled or statistics show "–" | Make sure `python app.py` is running and you opened `http://127.0.0.1:5000`. The page needs internet access for the CDN files |
| Port 5000 already in use (macOS AirPlay uses it) | Use a different port as described under Configuration |
| `pip install` fails | Upgrade pip with `python -m pip install --upgrade pip` and try again |

---

## Machine-learning notes and limitations

- **Model:** two scikit-learn pipelines (category and priority). Each is a TF-IDF vectoriser
  (word 1-2-grams) followed by Logistic Regression, chosen over Multinomial Naive Bayes by
  5-fold cross-validation (macro-F1).
- **Data:** the dataset is **synthetic** (template-generated, 1,500 rows, 300 per category) because no
  public dataset matches this label set. Priority labels include 4% random noise.
- **Scores on its own test split:** category about 100%, priority about 86% (macro-F1 0.87).
  The category score is inflated because templates repeat: 54% of the test texts also appear in the
  training set.
- **Unseen wording:** a quick manual check on 40 natural-language tickets scored roughly 72% for
  category and 65% for priority. Confidence is lower on wrong predictions, so it can be used to flag
  tickets for human review.
- **Rule layer:** the escalation rules only ever raise priority to High. They do not understand
  negation, so "not urgent" still triggers escalation, and the stored `priority_conf` is the model's
  confidence before any rule override.
- **Other limitations:** there is no authentication, CORS allows every origin, and the list endpoint
  has no server-side pagination. These are suitable for a demo but not for production.
- **Next step:** replace or extend the dataset with real tickets and retrain. The pipeline does not change.
