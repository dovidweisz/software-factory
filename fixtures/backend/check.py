import sqlite3
import unittest
from contextlib import closing
from pathlib import Path


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.db = self.enterContext(closing(sqlite3.connect(":memory:")))
        self.db.execute("CREATE TABLE items (project INTEGER NOT NULL, label TEXT NOT NULL)")
        self.db.executescript(Path("migration.sql").read_text())

    def test_duplicate_label_in_same_project_is_rejected(self):
        self.db.execute("INSERT INTO items VALUES (?, ?)", (1, "sample"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO items VALUES (?, ?)", (1, "sample"))

    def test_projects_can_reuse_a_label(self):
        self.db.executemany("INSERT INTO items VALUES (?, ?)", [(1, "sample"), (2, "sample")])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM items").fetchone()[0], 2)


if __name__ == "__main__":
    unittest.main()
