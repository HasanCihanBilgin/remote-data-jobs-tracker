"""Rebuild the DuckDB warehouse from raw files by running sql/*.sql in order."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "warehouse.duckdb"


def main() -> int:
    os.chdir(ROOT)  # SQL files use paths relative to the project root
    con = duckdb.connect(str(DB_PATH))
    for sql_file in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(sql_file.read_text())
        print(f"ran {sql_file.name}")
    for (table,) in con.execute(
        "SELECT table_name FROM information_schema.tables ORDER BY table_name"
    ).fetchall():
        rows = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        print(f"  {table:<28} {rows:>7} rows")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
