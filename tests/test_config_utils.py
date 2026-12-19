import pytest
import utils.config_utils as c
import json
import pathlib
from fastapi import HTTPException

#InitializeConfig test ====================================================================================
def read_config(config_path):
    return json.loads(config_path.read_text())

def write_config(config_path, data):
    config_path.write_text(json.dumps(data))

def test_initialize_config_creates_default(tmp_path, monkeypatch, temp_savePath):
    config_file = tmp_path / "test_config.json"
    monkeypatch.setattr(c, "CONFIG_PATH", config_file)

    data = c.InitializeConfig()
    assert config_file.exists()
    assert data["save path"] == str(temp_savePath)
    assert data["pairing enabled"] == True

def test_initialize_config_returns_current(temp_config):
    current = read_config(temp_config)
    current["save path"] = "current save path"
    current["pairing enabled"] = False
    write_config(temp_config, current)

    afterInit = c.InitializeConfig()
    assert afterInit == current

def test_initialize_config_overwrites_corrupted(temp_config):
    defaults = read_config(temp_config)
    temp_config.write_text("{bad json")

    after = c.InitializeConfig()

    #check return value
    assert after == defaults
    #check content of file
    assert read_config(temp_config) == defaults

@pytest.mark.parametrize("nonDict", [[], None, "note a dict"])
def test_initialize_config_overwrites_nondict(temp_config, nonDict):
    defaults = read_config(temp_config)
    write_config(temp_config, nonDict)

    after = c.InitializeConfig()

    assert after == defaults
    assert read_config(temp_config) == defaults

#UpdateSavePath tests ====================================================================================
def test_update_save_path_valid_directory(temp_config, tmp_path):
    before = read_config(temp_config)
    newDir = tmp_path / "newSavePath"
    newDir.mkdir()

    c.UpdateSavePath(newDir)

    after = read_config(temp_config)
    assert after["save path"] == str(newDir.resolve())
    assert after["pairing enabled"] == before["pairing enabled"]
    assert c._CONFIG_DATA == after


def test_update_save_path_rejects_file(temp_config, tmp_path):
    before = read_config(temp_config)
    filePath = tmp_path / "file.txt"
    filePath.write_text("hello")

    with pytest.raises(HTTPException) as e:
        c.UpdateSavePath(filePath)

    assert e.value.status_code == 404
    assert read_config(temp_config) == before
    assert c._CONFIG_DATA == before

def test_update_save_path_resolves(temp_config, tmp_path, monkeypatch):
    newDir = tmp_path / "sub"
    newDir.mkdir()
    monkeypatch.chdir(tmp_path)

    c.UpdateSavePath(pathlib.Path("sub"))

    assert read_config(temp_config)["save path"] == str(newDir.resolve())

def test_update_save_path_nonexistent_path(temp_config, tmp_path):
    before = read_config(temp_config)

    with pytest.raises(HTTPException) as e:
        c.UpdateSavePath(tmp_path / "nonexistant path")

    assert e.value.status_code == 404
    assert read_config(temp_config) == before
    assert c._CONFIG_DATA == before

def test_update_save_path_missing_config(temp_config, tmp_path):
    newDir = tmp_path / "newSavePath"
    newDir.mkdir()
    temp_config.unlink()

    c.UpdateSavePath(newDir)

    after = read_config(temp_config)

    assert after["save path"] == str(newDir.resolve())
    assert after["pairing enabled"] == True
    #check data in memory
    assert c._CONFIG_DATA == after

def test_update_save_path_write_fails(temp_config, tmp_path, monkeypatch):
    before = read_config(temp_config)
    newDir = tmp_path / "newSavePath"
    newDir.mkdir()

    def fail_dump(*args, **kwargs):
        raise OSError("dump failed")
    monkeypatch.setattr(c.json, "dump", fail_dump)

    with pytest.raises(HTTPException) as e:
        c.UpdateSavePath(newDir)

    assert e.value.status_code == 500
    #check data in memory
    assert c._CONFIG_DATA == before
    assert read_config(temp_config) == before

#GetSavePath tests====================================================================================
def test_get_save_path_valid(temp_config, temp_savePath):
    get = c.GetSavePath()
    assert pathlib.Path(c._CONFIG_DATA["save path"]) == get
    assert get == temp_savePath

def test_get_save_path_invalid(temp_config, temp_savePath):
    temp_savePath.rmdir()
    with pytest.raises(HTTPException) as e:
        c.GetSavePath()

    assert e.value.status_code == 409

#SetPairingEnabled tests====================================================================================


@pytest.mark.parametrize("enabled", [False, True])
def test_set_pairing_enabled_valid(temp_config, enabled):
    c.SetPairingEnabled(not enabled)
    before = read_config(temp_config)

    assert before["pairing enabled"] == (not enabled)

    c.SetPairingEnabled(enabled)
    after = read_config(temp_config)

    assert after["pairing enabled"] == enabled
    assert after["save path"] == before["save path"]
    assert c._CONFIG_DATA == after


def test_set_pairing_enabled_missing_config(temp_config):
    temp_config.unlink()

    c.SetPairingEnabled(False)

    after = read_config(temp_config)
    assert after["pairing enabled"] == False
    #check data in memory
    assert c._CONFIG_DATA == after

def test_set_pairing_enabled_enable_write_fails(temp_config, monkeypatch):
    c.SetPairingEnabled(False)
    before = read_config(temp_config)

    def fail_dump(*args, **kwargs):
        raise OSError("dump failed")
    monkeypatch.setattr(c.json, "dump", fail_dump)

    with pytest.raises(HTTPException) as e:
        c.SetPairingEnabled(True)

    assert e.value.status_code == 500
    assert c._CONFIG_DATA == before
    assert read_config(temp_config) == before

def test_set_pairing_enabled_disable_write_fails(temp_config, monkeypatch):
    before = read_config(temp_config)

    def fail_dump(*args, **kwargs):
        raise OSError("dump failed")
    monkeypatch.setattr(c.json, "dump", fail_dump)

    with pytest.raises(HTTPException) as e:
        c.SetPairingEnabled(False)

    assert e.value.status_code == 500
    #pairing must still be blocked even though the save failed
    assert c._CONFIG_DATA["pairing enabled"] == False
    assert read_config(temp_config) == before

#GetPairingEnabled tests====================================================================================
@pytest.mark.parametrize("expectedStatus", [True, False])
def test_get_pairing_enabled_true(temp_config, expectedStatus):
    c.SetPairingEnabled(expectedStatus)
    pairingStatus = c.GetPairingEnabled()
    assert pairingStatus == expectedStatus

