import pytest
import pathlib
import utils.db_utils as d
import sqlite3

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_files.db"
    monkeypatch.setattr(d, "FILES_DB_PATH", db_file)
    conn = sqlite3.connect(d.FILES_DB_PATH)
    conn.execute(d.FILES_TABLE_SQL.format(name="files"))
    conn.commit()
    conn.close()
    return pathlib.Path(db_file)

def test_new_file(temp_db):
    assert d.Add_File("fileLoc", "fileName", "fileHash") == True

    conn = sqlite3.connect(temp_db)
    cur = conn.cursor()
    cur.execute(
        """SELECT fileLocation, fileName, fileHash
           FROM files
           WHERE fileLocation = ? AND fileName = ? AND fileHash = ?""",
        ("fileLoc", "fileName", "fileHash"),
    )
    row = cur.fetchone()
    conn.close()

    assert row == ("fileLoc", "fileName", "fileHash")

def test_duplicate_hash(temp_db):
    assert d.Add_File("fileLoc", "fileName", "fileHash") == True
    assert d.Add_File("fileLoc", "fileName", "fileHash") == False
    assert d.Add_File("diffileLoc", "diffileName", "fileHash") == False
    assert d.Add_File("diffileLoc", "diffileName", "diffileHash") == True
    conn = sqlite3.connect(temp_db)
    cur = conn.cursor()
    cur.execute(
        """SELECT fileLocation, fileName, fileHash
        FROM files"""
    )
    rows = cur.fetchall()
    conn.close()
    assert len(rows) == 2

def test_duplicate_fileloc(temp_db):
    assert d.Add_File("fileLoc", "fileName", "fileHash") == True
    assert d.Add_File("fileLoc", "fileName", "diffileHash") == False
    assert d.Add_File("diffileLoc", "diffileName", "diffileHash") == True
    conn = sqlite3.connect(temp_db)
    cur = conn.cursor()
    cur.execute(
        """SELECT fileLocation, fileName, fileHash
        FROM files"""
    )
    rows = cur.fetchall()
    conn.close()
    assert len(rows) == 2

def test_duplicate_filename(temp_db):
    assert d.Add_File("fileLoc", "fileName", "fileHash") == True
    assert d.Add_File("diffileLoc", "fileName", "diffileHash") == True
    conn = sqlite3.connect(temp_db)
    cur = conn.cursor()
    cur.execute(
        """SELECT fileLocation, fileName, fileHash
        FROM files"""
    )
    rows = cur.fetchall()
    conn.close()
    assert len(rows) == 2

def test_unexpected_error(temp_db, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("disk failure")

    monkeypatch.setattr(d.sqlite3, "connect", boom)

    assert d.Add_File("fileLoc", "fileName", "fileHash") is False

