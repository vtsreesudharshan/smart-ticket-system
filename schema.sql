-- Database schema (SQLite). Applied automatically by db.init_db().
CREATE TABLE IF NOT EXISTS tickets (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    title         TEXT    NOT NULL CHECK (length(title) BETWEEN 5 AND 120),
    description   TEXT    NOT NULL CHECK (length(description) BETWEEN 10 AND 2000),
    customer_name TEXT    NOT NULL,
    email         TEXT    NOT NULL,
    category      TEXT    NOT NULL CHECK (category IN
                  ('Technical Issue','Billing','Account Access','Feature Request','General Query')),
    priority      TEXT    NOT NULL CHECK (priority IN ('Low','Medium','High')),
    status        TEXT    NOT NULL DEFAULT 'Open'
                  CHECK (status IN ('Open','In Progress','Resolved')),
    category_conf REAL,              -- model confidence for category (0-1)
    priority_conf REAL,              -- model confidence for priority (0-1)
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_tickets_category ON tickets(category);
CREATE INDEX IF NOT EXISTS idx_tickets_priority ON tickets(priority);
CREATE INDEX IF NOT EXISTS idx_tickets_status   ON tickets(status);
