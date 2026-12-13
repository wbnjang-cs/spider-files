import pytest
from fastapi import UploadFile
from io import BytesIO
import pathlib
import sqlite3
import utils.utils as u
import utils.db_utils as d
from hashlib import sha256

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_files.db"
    monkeypatch.setattr(d, "FILES_DB_PATH", db_file)
    d.Initialize_Files_Database()
    return db_file

@pytest.fixture
def conn(temp_db):
    conn = sqlite3.connect(temp_db)
    yield conn
    conn.close()

@pytest.fixture
def file():
    return UploadFile(file=BytesIO(b"hello"), filename="a.txt")

@pytest.fixture
def savePath(tmp_path):
    save = tmp_path / "save"
    save.mkdir()
    return save

def test_normal_file(file, conn, savePath):
    assert u.SaveAndHashFile(file, savePath, "a.txt") == True
    row = conn.execute("SELECT fileLocation, fileName, fileHash FROM files").fetchone()
    assert row == (str(savePath), "a.txt", sha256(b"hello").hexdigest())
    assert (savePath / "a.txt").read_bytes() == b"hello"

def test_dupe_file(file, savePath, conn):

    assert u.SaveAndHashFile(file, savePath, "a.txt") == True
    row = conn.execute("SELECT fileLocation, fileName, fileHash FROM files").fetchone()
    assert row == (str(savePath), "a.txt", sha256(b"hello").hexdigest())
    assert (savePath / "a.txt").read_bytes() == b"hello"

    secondFile = UploadFile(file=BytesIO(b"hello"), filename="b.txt")
    assert u.SaveAndHashFile(secondFile, savePath, "b.txt") == False
    row = conn.execute("SELECT * FROM files").fetchall()
    assert len(row) == 1
    assert len(list(savePath.iterdir())) == 1


class Hash_Fail:
    def __init__(self):
        self.calls = 0

    def read(self, size):
        self.calls += 1
        if self.calls == 1:
            return b"partial data"
        raise OSError("connection lost")

    def close(self):
        pass

def test_failed_hash(savePath, conn):

    hash_fail_file = UploadFile(file=Hash_Fail(), filename="a.txt")
    assert u.SaveAndHashFile(hash_fail_file, savePath, "a.txt") == False
    row = conn.execute("SELECT * FROM files").fetchall()
    assert len(row) == 0
    assert len(list(savePath.iterdir())) == 0

def test_failed_replace(monkeypatch, file, savePath, conn):

    def replace_fail(*args, **kwargs):
        raise OSError("replace failed")

    monkeypatch.setattr(pathlib.Path, "replace", replace_fail)
    assert u.SaveAndHashFile(file, savePath, "a.txt") == False
    row = conn.execute("SELECT * FROM files").fetchall()
    assert len(row) == 0
    assert len(list(savePath.iterdir())) == 0


def test_read_loop(savePath, conn):

    big_file_content = b"a" * (4 * 1024 * 1024) + b"b" * (4 * 1024 * 1024) + b"c" * 1024
    big_file = UploadFile(file=BytesIO(big_file_content), filename="big.txt")

    assert u.SaveAndHashFile(big_file, savePath, "big.txt") == True
    assert (savePath / "big.txt").read_bytes() == big_file_content
    row = conn.execute("SELECT fileHash FROM files").fetchone()
    assert row[0] == sha256(big_file_content).hexdigest()

        


