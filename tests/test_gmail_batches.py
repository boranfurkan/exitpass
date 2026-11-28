"""Gmail extraction runs in small batches, keeps each sender together, and survives a failed batch."""
import json

from exitpass import gmail


def _mail(sender, i):
    return {"from": f"{sender} <billing@{sender.lower()}.test>", "date": "Mon, 3 Nov 2026 10:00:00 +0000",
            "subject": f"Receipt {i}", "snippet": "Thanks for your payment"}


def test_batches_keep_senders_together_and_respect_caps():
    messages = [_mail(f"S{n}", i) for n in range(60) for i in range(5)]
    batches = gmail._chunks(messages)
    assert sum(len(b) for b in batches) == 140              # overall cap
    assert all(len(b) <= gmail.CHUNK_LINES for b in batches)
    for b in batches:                                      # 3 newest per sender, never split across batches
        senders = [line.split("|")[0] for line in b]
        assert all(senders.count(s) <= 3 for s in senders)
    owners = {}
    for idx, b in enumerate(batches):
        for line in b:
            owners.setdefault(line.split("|")[0], set()).add(idx)
    assert all(len(v) == 1 for v in owners.values())


def test_extract_merges_batches_and_skips_a_failed_one(monkeypatch):
    messages = [_mail(f"S{n}", i) for n in range(40) for i in range(3)]
    calls = {"n": 0}

    def fake_holo(prompt):
        calls["n"] += 1
        if "From: S0 " in prompt:                          # this batch never returns JSON
            return "thinking... ran out of room"
        sender = prompt.split("- From: ")[1].split(" |")[0]
        return json.dumps({"subscriptions": [{"service_name": f"{sender} Plus"}, {"service_name": "Spotify"}],
                           "excluded": [f"{sender} newsletter"]})

    monkeypatch.setattr(gmail, "_call_holo", fake_holo)
    scan = gmail.extract(messages)
    names = [s["service_name"] for s in scan["subscriptions"]]
    assert names.count("Spotify") == 1                     # de-duplicated across batches
    assert "S0 Plus" not in names and len(names) >= 3      # failed batch skipped, others kept


def test_extract_raises_only_when_every_batch_fails(monkeypatch):
    monkeypatch.setattr(gmail, "_call_holo", lambda prompt: "no json here")
    try:
        gmail.extract([_mail("A", 1)])
    except ValueError:
        return
    raise AssertionError("expected ValueError")
