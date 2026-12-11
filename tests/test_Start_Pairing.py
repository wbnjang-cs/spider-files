from utils import security as s
import pytest

@pytest.fixture(autouse=True)
def set_variables(monkeypatch, set_pairing_enabled, set_shown):
    monkeypatch.setattr(s, "START_TIMES", [])
    monkeypatch.setitem(s.VALID_CODE, "code", None)
    monkeypatch.setitem(s.VALID_CODE, "expires_at", 0.0)
    monkeypatch.setitem(s.GUESS_STATE, "wrong", 0)
    monkeypatch.setitem(s.GUESS_STATE, "locked_until", 0.0)
    monkeypatch.setattr(s.time, "time", lambda: 0.0)
    monkeypatch.setitem(s.POPUP_CLOSE, "event", None)
    monkeypatch.setattr(s, "Close_Popup", lambda: None)



@pytest.fixture
def set_pairing_enabled(monkeypatch):
    pairing_enabled_calls = []
    monkeypatch.setattr(s, "SetPairingEnabled", lambda state: pairing_enabled_calls.append(state))
    return pairing_enabled_calls

@pytest.fixture
def set_shown(monkeypatch):
    shown = []
    monkeypatch.setattr(s, "Show_Popup", lambda code, closeEvent: shown.append(code))
    return shown

def test_popup_start(set_shown):
    s.GUESS_STATE["wrong"] = 3
    s.Start_Pairing()
    code = s.VALID_CODE["code"]
    assert set_shown == [code]
    assert len(code) == 6 and code.isdigit()
    assert s.VALID_CODE["expires_at"] == s.CODE_VALID_FOR_SECONDS
    assert s.GUESS_STATE["wrong"] == 0

def test_pairing_lockout(set_pairing_enabled):
    for _ in range(s.START_SPAM_LIMIT):
        s.Start_Pairing()

    with pytest.raises(s.HTTPException) as error:
        s.Start_Pairing()

    assert error.value.status_code == 403
    assert set_pairing_enabled == [False]

def test_starttime_expires(monkeypatch):
    for _ in range(s.START_SPAM_LIMIT):
        s.Start_Pairing()

    monkeypatch.setattr(s.time, "time", lambda: s.START_SPAM_WINDOW_SECONDS)
    s.Start_Pairing()

    assert len(s.START_TIMES) == 1



    
