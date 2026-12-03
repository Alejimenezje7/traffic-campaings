"""Persistencia del plan de activaciones.

Dos backends:
- Google Sheets (recomendado para uso compartido en Streamlit Cloud): se activa si
  existe la sección [gsheets] en .streamlit/secrets.toml (ver README).
- SQLite local (data/plan.db): por defecto, ideal para correr en local o en un
  servidor propio con disco persistente.

Modelo: una fila por acción activada.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st

COLUMNS = ["market", "campaign_id", "team", "action", "notes", "owner", "updated_at"]
DB_PATH = Path(__file__).resolve().parent.parent / "data" / "plan.db"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


class SQLiteStore:
    label = "SQLite local (data/plan.db)"

    def __init__(self, path: Path = DB_PATH):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.execute(
                """CREATE TABLE IF NOT EXISTS plan (
                    market TEXT, campaign_id TEXT, team TEXT, action TEXT,
                    notes TEXT, owner TEXT, updated_at TEXT)"""
            )

    def _conn(self):
        return sqlite3.connect(self.path)

    def load(self) -> pd.DataFrame:
        with self._conn() as c:
            return pd.read_sql_query(f"SELECT {', '.join(COLUMNS)} FROM plan", c)

    def save_team_plan(self, market, campaign_id, team, actions, notes, owner):
        with self._conn() as c:
            c.execute(
                "DELETE FROM plan WHERE market=? AND campaign_id=? AND team=?",
                (market, campaign_id, team),
            )
            ts = _now()
            c.executemany(
                "INSERT INTO plan VALUES (?,?,?,?,?,?,?)",
                [(market, campaign_id, team, a, notes, owner, ts) for a in actions],
            )


class GSheetsStore:
    label = "Google Sheets (compartido)"

    def __init__(self, cfg):
        import gspread  # import diferido: solo si se usa

        creds = dict(cfg["service_account"])
        gc = gspread.service_account_from_dict(creds)
        sh = gc.open_by_key(cfg["spreadsheet_id"])
        name = cfg.get("worksheet", "plan")
        try:
            self.ws = sh.worksheet(name)
        except gspread.WorksheetNotFound:
            self.ws = sh.add_worksheet(name, rows=2000, cols=len(COLUMNS))
            self.ws.append_row(COLUMNS)

    def load(self) -> pd.DataFrame:
        rows = self.ws.get_all_records(expected_headers=COLUMNS)
        return pd.DataFrame(rows, columns=COLUMNS).astype(str)

    def save_team_plan(self, market, campaign_id, team, actions, notes, owner):
        df = self.load()
        keep = ~((df.market == market) & (df.campaign_id == campaign_id) & (df.team == team))
        ts = _now()
        new = pd.DataFrame(
            [[market, campaign_id, team, a, notes, owner, ts] for a in actions], columns=COLUMNS
        )
        out = pd.concat([df[keep], new], ignore_index=True)
        self.ws.clear()
        self.ws.update([COLUMNS] + out.fillna("").values.tolist())


@st.cache_resource
def get_store():
    try:
        cfg = st.secrets.get("gsheets")
    except Exception:  # sin secrets.toml
        cfg = None
    if cfg:
        return GSheetsStore(cfg)
    return SQLiteStore()
