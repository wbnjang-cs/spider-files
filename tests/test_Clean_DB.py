import pytest
import utils.db_utils as d
import pathlib
import sqlite3

@pytest.fixture
def folders(tmp_path):
    folder1 = tmp_path / "folder1"
    folder2 = tmp_path / "folder2"
    folder1.mkdir()
    folder2.mkdir()
    (folder1 / "a.txt").write_text("a")
    (folder1 / "b.txt").write_text("b")

    (folder2 / "a.txt").write_text("a")
    return folder1, folder2

def get_rows(temp_files_db):
    conn = sqlite3.connect(temp_files_db)
    rows = conn.execute(
        "SELECT fileLocation, fileName, fileHash FROM files ORDER BY fileHash"
    ).fetchall()
    conn.close()
    return rows

def test_CleanDB_removes_only_missing(temp_files_db, folders, tmp_path):
    folder1, folder2 = folders
    missingFolder = tmp_path / "gone"  # never created

    assert d.Add_File(str(folder1), "a.txt", "h1")        
    assert d.Add_File(str(folder1), "b.txt", "h2")        
    assert d.Add_File(str(folder1), "c.txt", "h3")        
    assert d.Add_File(str(folder2), "a.txt", "h4")
    assert d.Add_File(str(folder2), "b.txt", "h5")        
    assert d.Add_File(str(missingFolder), "a.txt", "h6")  

    d.CleanDB()

    assert get_rows(temp_files_db) == [
        (str(folder1), "a.txt", "h1"),
        (str(folder1), "b.txt", "h2"),
        (str(folder2), "a.txt", "h4"),
    ]

def test_CleanDB_removes_empty_location(temp_files_db, tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("a")
    monkeypatch.chdir(tmp_path)

    assert d.Add_File("", "a.txt", "h1")

    d.CleanDB()

    assert get_rows(temp_files_db) == []

def test_CleanDB_empty_table(temp_files_db):
    d.CleanDB()

    assert get_rows(temp_files_db) == []