from utils import security as s
import pytest

@pytest.fixture
def set_codes(monkeypatch):
    monkeypatch.setitem(s.VALID_CODE, "code", "123456")
    monkeypatch.setitem(s.VALID_CODE, "expires_at", s.CODE_VALID_FOR_SECONDS)

@pytest.fixture
def set_unlocked_guess_state(monkeypatch):
    monkeypatch.setitem(s.GUESS_STATE, "wrong", 0)
    monkeypatch.setitem(s.GUESS_STATE, "locked_until", 0.0)

@pytest.fixture
def set_locked_guess_state(monkeypatch):
    monkeypatch.setitem(s.GUESS_STATE, "wrong", 0)
    monkeypatch.setitem(s.GUESS_STATE, "locked_until", s.LOCKOUT_SECONDS)

@pytest.fixture
def set_time(monkeypatch):
    clock = {"now": 0.0}
    monkeypatch.setattr(s.time, "time", lambda: clock["now"])
    return clock


#Tests=============================================
def test_correct_code(set_codes, set_time, set_unlocked_guess_state):
    assert s.Verify_Code("123456")



@pytest.mark.parametrize("inputted_code", 
                         [
                             "123455",
                             "12345",
                             "1234567",
                             "hello",
                             "True",
                             "!&#*!@#^"
                         ])
def test_incorect_code(set_codes, set_time, set_unlocked_guess_state, inputted_code):
    assert s.Verify_Code(inputted_code) == False



@pytest.mark.parametrize("inputted_code", 
                         [
                             "123456",
                             "123455"
                         ])
def test_lockout(set_codes, set_time, set_locked_guess_state, inputted_code):
    with pytest.raises(s.HTTPException) as error:
        s.Verify_Code(inputted_code)
    assert error.value.status_code == 429

def test_lockout_initiates(set_codes, set_time, set_unlocked_guess_state):
    for _ in range(s.MAX_WRONG_GUESSES):
        s.Verify_Code("1")

    with pytest.raises(s.HTTPException) as error:
        s.Verify_Code("123456")
    assert error.value.status_code == 429

def test_reused_valid_code(set_codes, set_time, set_unlocked_guess_state):
    assert s.Verify_Code("123456")
    assert s.Verify_Code("123456") == False

def test_expired_code(set_codes, set_time, set_unlocked_guess_state):
    set_time["now"] = s.CODE_VALID_FOR_SECONDS + 1
    assert s.Verify_Code("123456") == False

def test_lockout_ends(set_codes, set_time, set_locked_guess_state):
    set_time["now"] = s.LOCKOUT_SECONDS + 1
    assert s.Verify_Code("123456")
