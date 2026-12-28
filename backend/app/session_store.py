"""Local-only short-lived opaque sessions, stored by digest, revocable."""

from hashlib import sha256
from secrets import token_urlsafe
from time import time

from .database import Database
from .schemas import Principal


def digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


class SqlSessionStore:
    def __init__(self, database: Database) -> None:
        self._database = database

    def issue(self, principal: Principal, seconds: int) -> str:
        token = token_urlsafe(32)
        with self._database.transaction(write=True) as conn:
            conn.execute("DELETE FROM sessions WHERE expires_at<=?", (int(time()),))
            conn.execute(
                "INSERT INTO sessions VALUES (?,?,?)",
                (digest(token), principal.model_dump_json(), int(time()) + seconds),
            )
        return token

    def resolve(self, token: str) -> Principal | None:
        with self._database.transaction() as conn:
            row = conn.execute(
                "SELECT principal FROM sessions WHERE digest=? AND expires_at>?",
                (digest(token), int(time())),
            ).fetchone()
            return Principal.model_validate_json(row["principal"]) if row else None

    def revoke(self, token: str) -> None:
        with self._database.transaction(write=True) as conn:
            conn.execute("DELETE FROM sessions WHERE digest=?", (digest(token),))
