import os
import tempfile
os.environ["APPDATA"] = tempfile.mkdtemp()  # must run before utils is imported

import pytest
import pathlib
import utils.db_utils as d
import utils.config_utils as c
import sqlite3

@pytest.fixture
def temp_files_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_files.db"
    monkeypatch.setattr(d, "FILES_DB_PATH", db_file)
    d.Initialize_Files_Database()
    return pathlib.Path(db_file)

@pytest.fixture
def temp_tokens_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_tokens.db"
    monkeypatch.setattr(d, "TOKENS_DB_PATH", db_file)
    d.Initialize_Tokens_Database()
    return pathlib.Path(db_file)

@pytest.fixture
def files_conn(temp_files_db):
    conn = sqlite3.connect(temp_files_db)
    yield conn
    conn.close()

@pytest.fixture
def tokens_conn(temp_tokens_db):
    conn = sqlite3.connect(temp_tokens_db)
    yield conn
    conn.close()


@pytest.fixture
def temp_savePath(tmp_path, monkeypatch):
    temp_save_path = tmp_path / "Downloads"
    temp_save_path.mkdir(parents=True)
    monkeypatch.setattr(c.Path, "home", lambda: tmp_path)
    return temp_save_path

@pytest.fixture
def temp_config(tmp_path, monkeypatch, temp_savePath):
    config_file = tmp_path / "test_config.json"
    monkeypatch.setattr(c, "CONFIG_PATH", config_file)
    monkeypatch.setattr(c, "_CONFIG_DATA", c.InitializeConfig())
    c.InitializeConfig()
    return config_file
