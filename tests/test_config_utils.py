import pytest
import utils.config_utils as c
import json
import pathlib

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


    
    


