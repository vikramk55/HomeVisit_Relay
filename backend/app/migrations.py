"""Explicit version-one schema, shared by SQLite and PostgreSQL."""

from .database import Database

SCHEMA = (
    "CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, body TEXT NOT NULL)",
    """CREATE TABLE IF NOT EXISTS audit (
       id TEXT PRIMARY KEY, case_id TEXT NOT NULL, occurred_at TEXT NOT NULL,
       actor_role TEXT NOT NULL, action TEXT NOT NULL, outcome TEXT NOT NULL,
       version INTEGER NOT NULL, detail TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS audit_case ON audit(case_id, occurred_at)",
    """CREATE TABLE IF NOT EXISTS commands (
       scope TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, outcome TEXT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS sessions (
       digest TEXT PRIMARY KEY, principal TEXT NOT NULL, expires_at BIGINT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS session_expiry ON sessions(expires_at)",
    """CREATE TABLE IF NOT EXISTS agent_budget (
       principal_id TEXT NOT NULL, day TEXT NOT NULL, calls INTEGER NOT NULL,
       PRIMARY KEY (principal_id, day))""",
)


def initialize(database: Database) -> None:
    with database.transaction(write=True) as conn:
        for statement in SCHEMA:
            conn.execute(statement)


def verify_schema(database: Database) -> None:
    with database.transaction() as conn:
        for statement in (
            "SELECT id FROM cases LIMIT 1",
            "SELECT id FROM audit LIMIT 1",
            "SELECT scope FROM commands LIMIT 1",
            "SELECT digest FROM sessions LIMIT 1",
            "SELECT principal_id FROM agent_budget LIMIT 1",
        ):
            conn.execute(statement)
