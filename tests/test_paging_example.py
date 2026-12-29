"""Check the SQL shown in the skill, without requiring an emulator."""
import re
import sqlite3
import unittest
from pathlib import Path

GUIDE = Path(__file__).parents[1] / "references/storage.md"


class CursorPagingTest(unittest.TestCase):
    def test_tied_timestamps_and_insert_during_paging(self):
        sql, = re.findall(r"^```sql\n(.*?)^```", GUIDE.read_text(encoding="utf-8"), re.M | re.S)
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE note (id INTEGER PRIMARY KEY, title TEXT, owner_id TEXT, created_at INTEGER)")
        db.executemany("INSERT INTO note VALUES (?, 'sample', ?, ?)", [
            (1, "a", 99), (2, "a", 100), (3, "a", 100), (4, "a", 100), (5, "b", 99)
        ])
        # First page: 4 and 3. A newer item arriving now must not shift the next page.
        db.execute("INSERT INTO note VALUES (6, 'new', 'a', 101)")
        rows = db.execute(sql, ("a", 100, 100, 3, 2)).fetchall()
        self.assertEqual([row[0] for row in rows], [2, 1])
        self.assertEqual(db.execute(sql, ("a", 99, 99, 1, 2)).fetchall(), [])
