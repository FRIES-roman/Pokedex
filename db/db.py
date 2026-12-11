import sqlite3
from pathlib import Path
from flask import current_app, g


def init_db():
    # Zajistí, že složka 'instance' existuje před vytvořením souboru pokeapp.db
    Path(current_app.instance_path).mkdir(parents=True, exist_ok=True)

    schema_db = Path(__file__).resolve().with_name("schema.sql")
    sql = schema_db.read_text(encoding="utf-8")

    db = get_db()
    db.executescript(sql)


def get_db():
    if "db" not in g:
        cesta_db = Path(current_app.instance_path) / "pokeapp.db"
        g.db = sqlite3.connect(str(cesta_db))
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()