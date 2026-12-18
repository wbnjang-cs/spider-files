import pytest
import sqlite3
import pathlib
import utils.db_utils as d

TOKEN = "Token"
PAIRED_TIME = 0

#Add_Token tests==========================================================================

def test_Add_Token_add(tokens_conn):
    assert d.Add_Token(TOKEN, PAIRED_TIME) == True
    rows = tokens_conn.execute("SELECT token, pairedTime FROM tokens").fetchall()
    assert rows == [(TOKEN, PAIRED_TIME)]

def test_Add_Token_add_error(tokens_conn, monkeypatch):
    def fail_connect(*args, **kwargs):
        raise sqlite3.DatabaseError("Kaboom")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    assert d.Add_Token(TOKEN, PAIRED_TIME) == False
    rows = tokens_conn.execute("SELECT token, pairedTime FROM tokens").fetchall()
    assert rows == []

def test_Add_Token_duplicate(tokens_conn):
    assert d.Add_Token(TOKEN, PAIRED_TIME) == True
    assert d.Add_Token(TOKEN, PAIRED_TIME + 1) == False
    rows = tokens_conn.execute("SELECT token, pairedTime FROM tokens").fetchall()
    assert rows == [(TOKEN, PAIRED_TIME)]

#Is_Valid_Token tests=====================================================================

def test_Is_Valid_Token_valid(temp_tokens_db):
    d.Add_Token(TOKEN, PAIRED_TIME)
    assert d.Is_Valid_Token(TOKEN) == True

def test_Is_Valid_Token_empty_db(temp_tokens_db):
    assert d.Is_Valid_Token(TOKEN) == False

def test_Is_Valid_Token_invalid(temp_tokens_db):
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

def test_Set_Name_updates_target_token(tokens_conn):
    d.Add_Token(TOKEN, PAIRED_TIME)
    d.Add_Token("Other Token", 1)

    assert d.Set_Name(TOKEN, "New Name") == True

    row = tokens_conn.execute("SELECT token, deviceName FROM tokens WHERE token = ?", (TOKEN,)).fetchall()
    assert row == [(TOKEN, "New Name")]

    row = tokens_conn.execute("SELECT token, deviceName FROM tokens WHERE token = ?", ("Other Token",)).fetchall()
    assert row == [("Other Token", 'Unnamed device')]


def test_Set_Name_empty_db(temp_tokens_db):
    assert d.Set_Name(TOKEN, "Name") == False


def test_Set_Name_wrong_token(tokens_conn):
    d.Add_Token(TOKEN, PAIRED_TIME)
    assert d.Set_Name("wrong token", "My Laptop") is False

    row = tokens_conn.execute("SELECT token, deviceName FROM tokens").fetchall()
    assert row == [(TOKEN, 'Unnamed device')]

def test_Set_Name_null_token(tokens_conn, monkeypatch):
    d.Add_Token(TOKEN, PAIRED_TIME)
    def fail_connect(*args, **kwargs):
        pytest.fail("Should not connect to DB for empty/falsy token")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    assert d.Set_Name(None, "new name") == False

    rows = tokens_conn.execute("SELECT token, deviceName FROM tokens").fetchall()
    assert rows == [(TOKEN, 'Unnamed device')]

def test_Set_Name_null_device_name(tokens_conn, monkeypatch):
    d.Add_Token(TOKEN, PAIRED_TIME)
    def fail_connect(*args, **kwargs):
        pytest.fail("Should not connect to DB for empty/falsy token")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    assert d.Set_Name(TOKEN, None) == False

    rows = tokens_conn.execute("SELECT token, deviceName FROM tokens").fetchall()
    assert rows == [(TOKEN, 'Unnamed device')]


def test_Set_Name_db_error(temp_tokens_db, monkeypatch):
    d.Add_Token(TOKEN, PAIRED_TIME)
    def fail_connect(*args, **kwargs):
        raise sqlite3.DatabaseError("Kaboom")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)
    assert d.Set_Name(TOKEN, "My Laptop") == False

#Get_Devices tests===========================================================================

def test_Get_Devices_marks_current_newest_first(temp_tokens_db):
    d.Add_Token(TOKEN, 1)
    d.Set_Name(TOKEN, "old")
    d.Add_Token("Other Token", 2)
    d.Set_Name("Other Token", "new")

    assert d.Get_Devices(TOKEN) == [
        {"id": 2, "deviceName": "new", "pairedTime": 2, "isCurrent": False},
        {"id": 1, "deviceName": "old", "pairedTime": 1, "isCurrent": True},
    ]

def test_Get_Devices_wrong_token(temp_tokens_db):
    d.Add_Token(TOKEN, 1)
    d.Add_Token("Other Token", 2)

    devices = d.Get_Devices("wrong token")

    assert [device["isCurrent"] for device in devices] == [False, False]

def test_Get_Devices_empty_db(temp_tokens_db):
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
def test_Delete_Devices(tokens_conn, idsInput, deletedAmount, listAfter):
    for paired_time, token in enumerate(["a", "b", "c"], 1):
        d.Add_Token(token, paired_time)
    # [(1, "a"), (2, "b"), (3, "c")]

    assert d.Delete_Devices(idsInput) == deletedAmount

    rows = tokens_conn.execute("SELECT token FROM tokens ORDER BY token").fetchall()
    assert [row[0] for row in rows] == listAfter

def test_Delete_Devices_db_error(monkeypatch):
    def fail_connect(*args, **kwargs):
        raise sqlite3.DatabaseError("Kaboom")
    monkeypatch.setattr(d.sqlite3, "connect", fail_connect)

    with pytest.raises(sqlite3.DatabaseError):
        d.Delete_Devices([1])