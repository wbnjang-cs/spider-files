import pytest
import sqlite3
import pathlib
import utils.db_utils as d
from unittest.mock import MagicMock

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_files.db"
    monkeypatch.setattr(d, "FILES_DB_PATH", db_file)
    d.Initialize_Files_Database()
    return pathlib.Path(db_file)

@pytest.fixture
def conn(temp_db):
    conn = sqlite3.connect(temp_db)
    yield conn
    conn.close()

@pytest.fixture
def mem_conn():
    conn = sqlite3.connect(":memory:")
    yield conn
    conn.close()

def test_Update_Files_Table(mem_conn):
    d.Update_Files_Table(mem_conn)

    row = mem_conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='files'"
    ).fetchone()
    assert row is None

def test_Files_Table_Is_Up_To_Date(conn):
    query = "SELECT rootpage, sql FROM sqlite_master WHERE type='table' AND name='files'"

    before = conn.execute(query).fetchone()

    d.Update_Files_Table(conn)

    after = conn.execute(query).fetchone()

    assert after == before

def test_Default_Values_Updates(mem_conn):
    mem_conn.execute("""CREATE TABLE files (
        id INTEGER PRIMARY KEY,
        fileName TEXT NOT NULL,
        fileHash TEXT NOT NULL UNIQUE
    )""")

    mem_conn.executemany(
        "INSERT INTO files (id, fileName, fileHash) VALUES (?, ?, ?)",
        [(1, "a.txt", "abc"), (2, "b.txt", "def")],
    )

    mem_conn.commit()

    d.Update_Files_Table(mem_conn)

    rows = mem_conn.execute(
        "SELECT id, fileLocation, fileName, fileHash FROM files ORDER BY id"
    ).fetchall()

    assert rows == [
        (1, "", "a.txt", "abc"),
        (2, "", "b.txt", "def"),
    ]

def test_builds_with_unique_fileLoc_and_fileName(mem_conn):
    mem_conn.execute("""CREATE TABLE files (
        id INTEGER PRIMARY KEY,
        fileLocation TEXT NOT NULL,
        fileName TEXT NOT NULL,
        fileHash TEXT NOT NULL UNIQUE
    )""")

    schema = mem_conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='files'"
    ).fetchone()[0]

    assert "UNIQUE (fileLocation, fileName)" not in schema

    d.Update_Files_Table(mem_conn)

    schema = mem_conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='files'"
    ).fetchone()[0]

    assert "UNIQUE (fileLocation, fileName)" in schema

def test_enforces_unique_fileLoc_and_fileName(mem_conn):
    mem_conn.execute("""CREATE TABLE files (
        id INTEGER PRIMARY KEY,
        fileLocation TEXT NOT NULL,
        fileName TEXT NOT NULL,
        fileHash TEXT NOT NULL UNIQUE
    )""")

    mem_conn.executemany(
        "INSERT INTO files (id, fileLocation, fileName, fileHash) VALUES (?, ?, ?,?)",
        [(1, "fileLoc", "a.txt", "abc"), (2, "fileLoc", "a.txt", "def"), (3, "fileLoc", "b.txt", "xyz")],
    )

    mem_conn.commit()

    d.Update_Files_Table(mem_conn)

    rows = mem_conn.execute(
        "SELECT id, fileLocation, fileName, fileHash FROM files ORDER BY id"
    ).fetchall()

    assert rows == [
        (1, "fileLoc", "a.txt", "abc"), (3, "fileLoc", "b.txt", "xyz")
    ]


def test_rollback_works(mem_conn):
    mem_conn.execute("""CREATE TABLE files (
        id INTEGER PRIMARY KEY,
        fileLocation TEXT NOT NULL,
        fileName TEXT NOT NULL,
        fileHash TEXT NOT NULL UNIQUE
    )""")

    originalRows = [(1, "fileLoc", "a.txt", "abc"), (2, "fileLoc", "b.txt", "def"), (3, "fileLoc", "c.txt", "xyz")]
    originalQuery = "SELECT sql FROM sqlite_master WHERE name = 'files'"
    originalSchema = mem_conn.execute(originalQuery).fetchone()

    mem_conn.executemany(
        "INSERT INTO files (id, fileLocation, fileName, fileHash) VALUES (?, ?, ?, ?)",
        originalRows,
    )
    mem_conn.commit()

    conn = MagicMock(wraps=mem_conn)
    conn.commit.side_effect = sqlite3.DatabaseError("commit failed")

    with pytest.raises(sqlite3.DatabaseError, match="commit failed"):
        d.Update_Files_Table(conn)

    conn.commit.assert_called_once()

    rows = mem_conn.execute(
        "SELECT id, fileLocation, fileName, fileHash FROM files ORDER BY id"
    ).fetchall()
    assert rows == originalRows
    assert mem_conn.execute(originalQuery).fetchone() == originalSchema

def test_extra_column_drops(mem_conn):
    mem_conn.execute("""CREATE TABLE files (
        id INTEGER PRIMARY KEY,
        fileName TEXT NOT NULL,
        filePath TEXT NOT NULL,
        fileHash TEXT NOT NULL UNIQUE
    )""")

    mem_conn.executemany(
        "INSERT INTO files (id,fileName, filePath, fileHash) VALUES (?, ?, ?, ?)",
        [(1, "a.txt", "folder1/a.txt", "abc"),
        (2, "a.txt", "folder2/a.txt", "def"),],
    )
    mem_conn.commit()

    d.Update_Files_Table(mem_conn)

    schema = mem_conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='files'"
        ).fetchone()[0]

    assert "filePath" not in schema

    rows = mem_conn.execute(
        "SELECT id, fileLocation, fileName, fileHash FROM files ORDER BY id"
    ).fetchall()

    assert rows == [
        (1, "folder1", "a.txt", "abc"),
        (2, "folder2", "a.txt", "def"),
    ]

def test_files_new_cleanup(mem_conn):
    mem_conn.execute("""CREATE TABLE files (
        id INTEGER PRIMARY KEY,
        fileName TEXT NOT NULL,
        filePath TEXT NOT NULL,
        fileHash TEXT NOT NULL UNIQUE
    )""")

    mem_conn.execute("""CREATE TABLE files_new (
        badData TEXT
    )""")

    mem_conn.executemany(
        "INSERT INTO files (id,fileName, filePath, fileHash) VALUES (?, ?, ?, ?)",
        [(1, "a.txt", "folder1/a.txt", "abc"),
        (2, "a.txt", "folder2/a.txt", "def"),],
    )

    mem_conn.executemany(
        "INSERT INTO files_new (badData) VALUES (?)",
        [("badData1",),
         ("badData2",)],
    )

    mem_conn.commit()

    d.Update_Files_Table(mem_conn)

    schema = mem_conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='files'"
        ).fetchone()[0]

    assert "filePath" not in schema

    rows = mem_conn.execute(
        "SELECT id, fileLocation, fileName, fileHash FROM files ORDER BY id"
    ).fetchall()

    assert rows == [
        (1, "folder1", "a.txt", "abc"),
        (2, "folder2", "a.txt", "def"),
    ]

    assert mem_conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='files_new'"
    ).fetchone() is None