"""An agent that cancels but ends without a final answer is judged by the evidence."""
from exitpass import verify
from exitpass.agent import RunState

URL = "https://boranfurkan.github.io/exitpass/service.html?b=streamora&s=31337"


def _state(code):
    s = RunState(request="Cancel my subscription.", url=URL)
    s.screenshots = ["https://example.test/final.png"]
    s.confirmation = {"code": code, "page_text": "Your subscription has been cancelled."}
    return s


def _screen(verdict, monkeypatch):
    monkeypatch.setattr(verify, "fetch_screenshot", lambda url, key=None: b"png")
    monkeypatch.setattr(verify, "holo_final_screen_check", lambda img, key=None: (verdict, "status line"))


def test_missing_answer_with_matching_evidence_is_verified(monkeypatch):
    _screen("CANCELLED", monkeypatch)
    s = _state("XP-TSXP-PV0B")
    assert verify.verify_run(s, "k")["overall"] == "verified"
    assert s.result["status"] == "cancelled" and s.result["confirmation_code"] == "XP-TSXP-PV0B"


def test_missing_answer_with_wrong_code_stays_not_cancelled(monkeypatch):
    _screen("CANCELLED", monkeypatch)
    s = _state("XP-0000-0000")
    assert verify.verify_run(s, "k")["overall"] == "not_cancelled"
    assert s.result is None


def test_missing_answer_with_failed_screen_check_stays_not_cancelled(monkeypatch):
    _screen("NOT_CANCELLED", monkeypatch)
    s = _state("XP-TSXP-PV0B")
    assert verify.verify_run(s, "k")["overall"] == "not_cancelled"


def test_explicit_not_cancelled_answer_is_respected(monkeypatch):
    _screen("CANCELLED", monkeypatch)
    s = _state("XP-TSXP-PV0B")
    s.result = {"status": "not_cancelled", "service_name": "Streamora+", "summary": "Kept the offer."}
    assert verify.verify_run(s, "k")["overall"] == "not_cancelled"
