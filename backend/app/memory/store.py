import aiosqlite, json
from pathlib import Path
from typing import Any

class MemoryStore:
    def __init__(self, db: Path):
        self.db = db
        self.db.parent.mkdir(parents=True, exist_ok=True)

    async def init(self):
        async with aiosqlite.connect(self.db) as db:
            await db.execute("""CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT)""")
            await db.execute("""CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, instruction TEXT, result TEXT, status TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
            await db.execute("""CREATE TABLE IF NOT EXISTS prefs (key TEXT PRIMARY KEY, value TEXT)""")
            await db.commit()

    async def set_setting(self, key, value):
        async with aiosqlite.connect(self.db) as db:
            await db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, json.dumps(value)))
            await db.commit()

    async def get_setting(self, key, default=None):
        async with aiosqlite.connect(self.db) as db:
            cur = await db.execute("SELECT value FROM settings WHERE key=?", (key,))
            row = await cur.fetchone()
            return json.loads(row[0]) if row else default

    async def add_task(self, instruction, result="", status="done"):
        async with aiosqlite.connect(self.db) as db:
            await db.execute("INSERT INTO tasks(instruction,result,status) VALUES(?,?,?)", (instruction, result, status))
            await db.commit()

    async def list_tasks(self, n=20):
        async with aiosqlite.connect(self.db) as db:
            cur = await db.execute("SELECT id,instruction,result,status,created_at FROM tasks ORDER BY id DESC LIMIT ?", (n,))
            rows = await cur.fetchall()
            return [{"id": r[0], "instruction": r[1], "result": r[2], "status": r[3], "created_at": r[4]} for r in rows]

    async def clear_tasks(self):
        async with aiosqlite.connect(self.db) as db:
            await db.execute("DELETE FROM tasks")
            await db.commit()

    async def set_pref(self, key, value):
        async with aiosqlite.connect(self.db) as db:
            await db.execute("INSERT INTO prefs(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, json.dumps(value)))
            await db.commit()

    async def get_pref(self, key, default=None):
        async with aiosqlite.connect(self.db) as db:
            cur = await db.execute("SELECT value FROM prefs WHERE key=?", (key,))
            row = await cur.fetchone()
            return json.loads(row[0]) if row else default
