import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_manifest  # noqa: E402

from multi_agent_harness.board import Board  # noqa: E402


def _trial(root: Path, chained: bool = True) -> Path:
    t = root / "t1"
    log = t / "agent" / "board-events.jsonl"
    log.parent.mkdir(parents=True)
    b = Board(log_path=log, hash_chain=chained)
    b.register_agent("a")
    b.register_agent("b")
    b.send("a", "hello team")
    b.send("b", "hi a", to="a")
    (t / "verifier").mkdir()
    (t / "verifier" / "details.json").write_text(json.dumps({"reward": 0.5, "agents": ["a", "b"]}))
    (t / "result.json").write_text(json.dumps({"reward": 0.5}))
    (t / "agent" / "proxy-usage.jsonl").write_text(
        json.dumps({"ts": "x", "agent": "a", "usd": 0.25}) + "\n")
    return t


def test_chained_events_carry_seq_prev_hash(tmp_path):
    t = _trial(tmp_path)
    rows = [json.loads(l) for l in (t / "agent" / "board-events.jsonl").read_text().splitlines()]
    chained = [r for r in rows if "event_hash" in r]
    assert len(chained) == len(rows) and chained[0]["prev_hash"] == "sha256:genesis"
    assert [r["event_seq"] for r in chained] == list(range(1, len(rows) + 1))
    for prev, cur in zip(chained, chained[1:]):
        assert cur["prev_hash"] == prev["event_hash"]


def test_unchained_board_logs_plain_events(tmp_path):
    t = _trial(tmp_path, chained=False)
    rows = [json.loads(l) for l in (t / "agent" / "board-events.jsonl").read_text().splitlines()]
    assert all("event_hash" not in r for r in rows)


def test_chain_resumes_across_reopen(tmp_path):
    t = _trial(tmp_path)
    log = t / "agent" / "board-events.jsonl"
    before = [json.loads(l) for l in log.read_text().splitlines()]
    b2 = Board(log_path=log, hash_chain=True)
    b2.register_agent("c")
    rows = [json.loads(l) for l in log.read_text().splitlines()]
    assert rows[-1]["event_seq"] == len(before) + 1
    assert rows[-1]["prev_hash"] == before[-1]["event_hash"]


def test_manifest_roundtrip_and_subjects(tmp_path):
    t = _trial(tmp_path)
    assert run_manifest.main([str(t)]) == 0
    mf = json.loads((t / "run-manifest.json").read_text())
    assert mf["_type"] == "https://in-toto.io/Statement/v1"
    assert mf["predicateType"] == "https://widespread.fyi/predicates/artifact-manifest/v1"
    names = {s["name"] for s in mf["subject"]}
    assert {"agent/board-events.jsonl", "verifier/details.json", "result.json"} <= names
    assert "run-manifest.json" not in names
    assert mf["predicate"]["result"]["reward"] == 0.5
    assert mf["predicate"]["result"]["cost_usd"] == 0.25
    chain = mf["predicate"]["board_log_integrity"]
    assert chain["chain_valid"] is True and chain["events"] == len(names) or chain["events"] > 0
    assert run_manifest.main([str(t), "--verify"]) == 0


def test_verify_detects_edited_artifact(tmp_path):
    t = _trial(tmp_path)
    run_manifest.main([str(t)])
    (t / "result.json").write_text(json.dumps({"reward": 1.0}))
    assert run_manifest.main([str(t), "--verify"]) == 1


def test_verify_detects_truncated_or_edited_board(tmp_path):
    t = _trial(tmp_path)
    run_manifest.main([str(t)])
    log = t / "agent" / "board-events.jsonl"
    rows = log.read_text().splitlines()
    rec = json.loads(rows[2])
    rec["text"] = "rewritten history"
    rows[2] = json.dumps(rec)
    log.write_text("\n".join(rows) + "\n")
    # the manifest was anchored over the pre-edit log, so the digest already mismatches —
    # but chain replay must independently flag the edit inside the log itself
    chain = run_manifest.verify_board_chain(log)
    assert chain["chain_valid"] is False
    assert run_manifest.main([str(t), "--verify"]) == 1


def test_chain_detects_deleted_middle_event(tmp_path):
    t = _trial(tmp_path)
    log = t / "agent" / "board-events.jsonl"
    rows = log.read_text().splitlines()
    del rows[1]
    log.write_text("\n".join(rows) + "\n")
    chain = run_manifest.verify_board_chain(log)
    assert chain["chain_valid"] is False
