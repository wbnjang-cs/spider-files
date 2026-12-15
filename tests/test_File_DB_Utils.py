import pytest
import pathlib
import utils.db_utils as d
import sqlite3


#Add_File tests=================================================================
@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_files.db"
    monkeypatch.setattr(d, "FILES_DB_PATH", db_file)
    d.Initialize_Files_Database()
    return pathlib.Path(db_file)

def test_Add_File_new_file(temp_db):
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

def test_Add_File_duplicate_hash(temp_db):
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

def test_Add_File_duplicate_fileloc(temp_db):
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

def test_Add_File_duplicate_filename(temp_db):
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

def test_Add_File_unexpected_error(temp_db, monkeypatch):
    def raiseRuntimeError(*args, **kwargs):
        raise RuntimeError("disk failure")

    monkeypatch.setattr(d.sqlite3, "connect", raiseRuntimeError)

    assert d.Add_File("fileLoc", "fileName", "fileHash") is False


#Check_File_Name_Exists Tests================================================

def test_Check_File_Name_Exists_empty_db(temp_db):
    assert d.Check_File_Name_Exists("filename", "fileloc") == False

def test_Check_File_Name_Exists_duplicate_file(temp_db):
    d.Add_File("fileloc", "filename", "filehash")
    assert d.Check_File_Name_Exists("filename", "fileloc") == True

def test_Check_File_Name_Exists_same_name_different_location(temp_db):
    d.Add_File("fileloc", "filename", "filehash")
    assert d.Check_File_Name_Exists("filename", "differentfileloc") == False

def test_Check_File_Name_Exists_error(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "FILES_DB_PATH", tmp_path / "no_table.db")
    assert d.Check_File_Name_Exists("filename", "fileloc") == True
