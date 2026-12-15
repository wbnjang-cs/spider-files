import pytest
import sqlite3
import pathlib
import utils.db_utils as d

TOKEN = "Token"
PAIRED_TIME = 0

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    token_file = tmp_path / "test_tokens.db"
    monkeypatch.setattr(d, "TOKENS_DB_PATH", token_file)
    d.Initialize_Tokens_Database()
    return pathlib.Path(token_file)

@pytest.fixture
def cursor(temp_db):
    conn = sqlite3.connect(temp_db)
    cur = conn.cursor()
    yield cur
    conn.close()

#Add_Token tests==========================================================================

def test_Add_Token_add(cursor):
    assert d.Add_Token(TOKEN, PAIRED_TIME) == True
    cursor.execute("SELECT token, pairedTime FROM tokens")
    rows = cursor.fetchall()
    assert rows == [(TOKEN, PAIRED_TIME)]

def test_Add_Token_add_error(cursor, monkeypatch):
    def fail_connect(*args, **kwargs):
        raise sqlite3.DatabaseError("Kaboom")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    assert d.Add_Token(TOKEN, PAIRED_TIME) == False
    cursor.execute("SELECT token, pairedTime FROM tokens")
    rows = cursor.fetchall()
    assert rows == []

def test_Add_Token_duplicate(cursor):
    assert d.Add_Token(TOKEN, PAIRED_TIME) == True
    assert d.Add_Token(TOKEN, PAIRED_TIME + 1) == False
    cursor.execute("SELECT token, pairedTime FROM tokens")
    rows = cursor.fetchall()
    assert rows == [(TOKEN, PAIRED_TIME)]

#Is_Valid_Token tests=====================================================================

def test_Is_Valid_Token_valid(temp_db):
    d.Add_Token(TOKEN, PAIRED_TIME)
    assert d.Is_Valid_Token(TOKEN) == True

def test_Is_Valid_Token_empty_db(temp_db):
    assert d.Is_Valid_Token(TOKEN) == False

def test_Is_Valid_Token_invalid(temp_db):
    d.Add_Token(TOKEN, PAIRED_TIME)
    assert d.Is_Valid_Token("wrong_token") == False

@pytest.mark.parametrize("bad_token", ["", None])
def test_Is_Valid_Token_empty_token(monkeypatch, bad_token):
    #To check that the function is early returning instead of querying db
    def fail_connect(*args, **kwargs):
        pytest.fail("Should not connect to DB for empty/falsy token")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    assert d.Is_Valid_Token(bad_token) == False


def test_Is_Valid_Token_db_error(tmp_path, monkeypatch):
    def fail_connect(*args, **kwargs):
        raise sqlite3.DatabaseError("Kaboom")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)
    assert d.Is_Valid_Token(TOKEN) == False

#Set_Name tests===========================================================================

def test_Set_Name_updates_target_token(cursor):
    d.Add_Token(TOKEN, PAIRED_TIME)
    d.Add_Token("Other Token", 1)

    assert d.Set_Name(TOKEN, "New Name") == True

    cursor.execute("SELECT token, deviceName FROM tokens WHERE token = ?", (TOKEN,))
    row = cursor.fetchall() 
    assert row == [(TOKEN, "New Name")]

    cursor.execute("SELECT token, deviceName FROM tokens WHERE token = ?", ("Other Token",))
    row = cursor.fetchall() 
    assert row == [("Other Token", 'Unnamed device')]


def test_Set_Name_empty_db(temp_db):
    assert d.Set_Name(TOKEN, "Name") == False


def test_Set_Name_wrong_token(cursor):
    d.Add_Token(TOKEN, PAIRED_TIME)
    assert d.Set_Name("wrong token", "My Laptop") is False

    cursor.execute("SELECT token, deviceName FROM tokens")
    row = cursor.fetchall()
    assert row == [(TOKEN, 'Unnamed device')]

def test_Set_Name_null_token(cursor, monkeypatch):
    d.Add_Token(TOKEN, PAIRED_TIME)
    def fail_connect(*args, **kwargs):
        pytest.fail("Should not connect to DB for empty/falsy token")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    assert d.Set_Name(None, "new name") == False

    cursor.execute("SELECT token, deviceName FROM tokens")
    rows = cursor.fetchall()
    assert rows == [(TOKEN, 'Unnamed device')]

def test_Set_Name_null_device_name(cursor, monkeypatch):
    d.Add_Token(TOKEN, PAIRED_TIME)
    def fail_connect(*args, **kwargs):
        pytest.fail("Should not connect to DB for empty/falsy token")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    assert d.Set_Name(TOKEN, None) == False

    cursor.execute("SELECT token, deviceName FROM tokens")
    rows = cursor.fetchall()
    assert rows == [(TOKEN, 'Unnamed device')]


def test_Set_Name_db_error(temp_db, monkeypatch):
    d.Add_Token(TOKEN, PAIRED_TIME)
    def fail_connect(*args, **kwargs):
        raise sqlite3.DatabaseError("Kaboom")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)
    assert d.Set_Name(TOKEN, "My Laptop") == False

#Get_Devices tests===========================================================================

def test_Get_Devices_marks_current_newest_first(temp_db):
    d.Add_Token(TOKEN, 1)
    d.Set_Name(TOKEN, "old")
    d.Add_Token("Other Token", 2)
    d.Set_Name("Other Token", "new")

    assert d.Get_Devices(TOKEN) == [
        {"id": 2, "deviceName": "new", "pairedTime": 2, "isCurrent": False},
        {"id": 1, "deviceName": "old", "pairedTime": 1, "isCurrent": True},
    ]

def test_Get_Devices_wrong_token(temp_db):
    d.Add_Token(TOKEN, 1)
    d.Add_Token("Other Token", 2)

    devices = d.Get_Devices("wrong token")

    assert [device["isCurrent"] for device in devices] == [False, False]

def test_Get_Devices_empty_db(temp_db):
    assert d.Get_Devices(TOKEN) == []

def test_Get_Devices_db_error(monkeypatch):
    def fail_connect(*args, **kwargs):
        raise sqlite3.DatabaseError("Kaboom")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    with pytest.raises(sqlite3.DatabaseError):
        d.Get_Devices(TOKEN)

#Delete_Devices tests===========================================================================

@pytest.mark.parametrize("idsInput, deletedAmount, listAfter", [
    ([2], 1, ["a", "c"]),               # one id
    ([1, 3], 2, ["b"]),                 # multiple ids
    ([99], 0, ["a", "b", "c"]),         # non-existing id
    ([1, 99], 1, ["b", "c"]),           # existing + non-existing
    ([], 0, ["a", "b", "c"]),           # no ids
    ([1, 1], 1, ["b", "c"]),            # duplicates
])
def test_Delete_Devices(cursor, idsInput, deletedAmount, listAfter):
    for paired_time, token in enumerate(["a", "b", "c"], 1):
        d.Add_Token(token, paired_time)
    # [(1, "a"), (2, "b"), (3, "c")]

    assert d.Delete_Devices(idsInput) == deletedAmount

    cursor.execute("SELECT token FROM tokens ORDER BY token")
    assert [row[0] for row in cursor.fetchall()] == listAfter

def test_Delete_Devices_db_error(monkeypatch):
    def fail_connect(*args, **kwargs):
        raise sqlite3.DatabaseError("Kaboom")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    with pytest.raises(sqlite3.DatabaseError):
        d.Delete_Devices([1])