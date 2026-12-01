"""Import a consistent SQLite backup into a freshly migrated PostgreSQL database."""
import argparse
import asyncio
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from sqlalchemy import insert, select, text, update

from backend.app.db.session import create_engine
from backend.app.models.workout import Program, Setting, WorkoutSession

IMPORT_MARKER = "sqlite_import_completed"


def read_rows(source, model, json_columns):
    rows = [dict(row) for row in source.execute(f"SELECT * FROM {model.__tablename__}")]
    for row in rows:
        for column in json_columns:
            row[column] = json.loads(row[column])
    return rows


def read_backup(path):
    uri = path.resolve(strict=True).as_uri()
    with closing(sqlite3.connect(f"{uri}?mode=ro", uri=True)) as source:
        source.row_factory = sqlite3.Row
        source.execute("BEGIN")
        programs = read_rows(source, Program, ("exercises",))
        sessions = read_rows(source, WorkoutSession, ("snapshot", "logs"))
        settings = read_rows(source, Setting, ())
        sequences = dict(source.execute("SELECT name, seq FROM sqlite_sequence"))
    return programs, sessions, settings, sequences


async def import_backup(path):
    programs, sessions, settings, sequences = read_backup(path)
    engine = create_engine()
    try:
        async with engine.begin() as conn:
            await conn.execute(text("LOCK TABLE programs, sessions, settings IN ACCESS EXCLUSIVE MODE"))
            imported = await conn.scalar(select(Setting.key).where(Setting.key == IMPORT_MARKER))
            has_programs = await conn.scalar(select(select(Program).exists()))
            has_sessions = await conn.scalar(select(select(WorkoutSession).exists()))
            if imported or has_programs or has_sessions:
                raise ValueError("The destination must be an empty Forma database that has never been imported")
            for model, rows in ((Program, programs), (WorkoutSession, sessions)):
                if rows:
                    await conn.execute(insert(model), rows)
                table = model.__tablename__
                # Preserve SQLite's high-water mark, including IDs removed before export.
                last_id = max(int(sequences.get(table, 0)), max((row["id"] for row in rows), default=0))
                await conn.execute(text(f"ALTER TABLE {table} ALTER COLUMN id RESTART WITH {last_id + 1:d}"))
            for setting in settings:
                if setting["key"] == "calendar_token":
                    await conn.execute(update(Setting).where(Setting.key == "calendar_token").values(value=setting["value"]))
                else:
                    await conn.execute(insert(Setting), setting)
            await conn.execute(insert(Setting).values(key=IMPORT_MARKER, value="true"))
    finally:
        await engine.dispose()
    return len(programs), len(sessions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backup", type=Path)
    args = parser.parse_args()
    program_count, session_count = asyncio.run(import_backup(args.backup))
    print(f"Imported {program_count} programs and {session_count} sessions.")
