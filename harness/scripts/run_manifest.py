#!/usr/bin/env python3
"""Artifact manifest for a multi-agent-harness trial: content-addressed, signable, verifiable.

    python scripts/run_manifest.py jobs/<job>/<trial>                # write + print the manifest
    python scripts/run_manifest.py jobs/<job>/<trial> --verify       # re-hash against the written manifest

The output is an in-toto Statement v1 with predicateType
https://widespread.fyi/predicates/artifact-manifest/v1 — every artifact in the trial dir becomes a
subject (name + sha256), so the manifest is signable as-is with any DSSE signer (e.g.
lessmore-ai-audit pipeline/mandate.py sign-manifest). Once signed and anchored, a verifier can
detect edited, reordered or truncated board logs, swapped bundles and rewritten verifier output.

When the board ran with BOARD_HASH_CHAIN=1, the chain is replayed and its head recorded under
predicate.board_log_integrity — note a hash chain alone proves nothing about a log rewritten from
the beginning; only anchoring the head externally (this manifest, signed, timestamped) does.

Stdlib only. If the `jcs` package (RFC 8785, Apache-2.0) is importable it canonicalizes the
manifest bytes for the printed digest; otherwise the digest covers the file as written, which is
equally verifiable but not reproducible byte-for-byte across implementations.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

STATEMENT = "https://in-toto.io/Statement/v1"
PREDICATE = "https://widespread.fyi/predicates/artifact-manifest/v1"
MANIFEST_NAME = "run-manifest.json"
SKIP_DIRS = {".git", "__pycache__"}


def sha256_file(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    n = 0
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
            n += len(chunk)
    return h.hexdigest(), n


def collect_subjects(trial: Path) -> list[dict]:
    """Every file in the trial dir becomes a subject, sorted by relative posix name."""
    out = []
    for p in sorted(trial.rglob("*")):
        if not p.is_file() or p.name == MANIFEST_NAME:
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        digest, size = sha256_file(p)
        out.append({"name": p.relative_to(trial).as_posix(),
                    "digest": {"sha256": digest}, "bytes": size})
    return out


def verify_board_chain(events_path: Path) -> dict | None:
    """Replay an opt-in hash-chained board log. None when the log is unchained.

    Returns {events, head, chain_valid, first_break?}. chain_valid is False if any event's
    seq/prev_hash/hash fail to reproduce — covering edits, reordering, insertion and deletion —
    but NOT truncation of a run still in progress nor wholesale rewriting before anchoring.
    """
    if not events_path.exists():
        return None
    rows = []
    with events_path.open() as f:
        for line in f:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                rows.append(None)
    if not rows or not isinstance(rows[0], dict) or "event_hash" not in rows[0]:
        return None
    seq, head, valid, first_break = 0, "sha256:genesis", True, None
    for i, rec in enumerate(rows):
        if not isinstance(rec, dict) or "event_hash" not in rec:
            valid, first_break = False, first_break if first_break is not None else i
            continue
        chained = {k: v for k, v in rec.items() if k != "event_hash"}
        body = json.dumps(chained, sort_keys=True, separators=(",", ":"))
        want = "sha256:" + hashlib.sha256(body.encode()).hexdigest()
        if rec.get("event_seq") != seq + 1 or rec.get("prev_hash") != head or rec["event_hash"] != want:
            valid = False
            if first_break is None:
                first_break = i
            # keep replaying on the log's own terms so one edit doesn't mask the rest
        seq = rec.get("event_seq", seq)
        head = rec.get("event_hash", head)
    out = {"events": len(rows), "head": head, "chain_valid": valid}
    if first_break is not None:
        out["first_break"] = first_break
    return out


def build_manifest(trial: Path) -> dict:
    subjects = collect_subjects(trial)
    predicate: dict = {
        "run": {"kind": "benchmark-run", "repo": "bespokelabsai/multi-agent-coordination-bench"},
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    for rel, key in (("verifier/details.json", "verifier"), ("result.json", "result")):
        p = trial / rel
        if p.exists():
            try:
                data = json.loads(p.read_text())
                if isinstance(data, dict):
                    if key == "verifier" and "reward" in data:
                        predicate.setdefault("result", {})["reward"] = data["reward"]
                    elif key == "result" and "reward" in data:
                        predicate.setdefault("result", {})["reward"] = data["reward"]
            except json.JSONDecodeError:
                pass
    for events_rel in ("agent/board-events.jsonl",
                       "artifacts/logs/artifacts/multi-agent-harness/board-events.jsonl"):
        chain = verify_board_chain(trial / events_rel)
        if chain:
            predicate["board_log_integrity"] = chain
            break
    usage = trial / "agent" / "proxy-usage.jsonl"
    if usage.exists():
        total = 0.0
        with usage.open() as f:
            for line in f:
                try:
                    total += float(json.loads(line).get("usd") or 0)
                except (json.JSONDecodeError, ValueError):
                    pass
        if total:
            predicate.setdefault("result", {})["cost_usd"] = round(total, 6)
    return {"_type": STATEMENT, "subject": subjects, "predicateType": PREDICATE, "predicate": predicate}


def canonical_bytes(manifest: dict) -> tuple[bytes, str]:
    try:
        import jcs
        return jcs.canonicalize(manifest), "jcs/rfc8785"
    except ImportError:
        return (json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False).encode(), "stdlib-sorted (install jcs for RFC 8785)")


def verify(trial: Path) -> int:
    mf = trial / MANIFEST_NAME
    if not mf.exists():
        print(f"no {MANIFEST_NAME} in {trial}", file=sys.stderr)
        return 1
    manifest = json.loads(mf.read_text())
    problems = []
    have = {s["name"]: s for s in collect_subjects(trial)}
    for subj in manifest.get("subject", []):
        cur = have.pop(subj["name"], None)
        if cur is None:
            problems.append(f"missing: {subj['name']}")
        elif cur["digest"]["sha256"] != subj["digest"]["sha256"]:
            problems.append(f"digest mismatch: {subj['name']}")
    for extra in have:
        problems.append(f"not in manifest: {extra}")
    chain = manifest.get("predicate", {}).get("board_log_integrity")
    if chain and not chain.get("chain_valid"):
        problems.append(f"board chain broken at event index {chain.get('first_break')}")
    if problems:
        print("FAIL")
        for p in problems:
            print(f"  {p}")
        return 1
    print(f"ok — {len(manifest.get('subject', []))} subjects verified")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("trial", type=Path)
    ap.add_argument("--verify", action="store_true", help="re-hash against the written manifest")
    ap.add_argument("--out", type=Path, help="write here instead of <trial>/run-manifest.json")
    args = ap.parse_args(argv)
    if args.verify:
        return verify(args.trial)
    manifest = build_manifest(args.trial)
    out = args.out or args.trial / MANIFEST_NAME
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2) + "\n")
    canon, how = canonical_bytes(manifest)
    print(f"run-manifest sha256:{hashlib.sha256(canon).hexdigest()} ({how})")
    print(f"subjects: {len(manifest['subject'])}  -> {out}")
    if "board_log_integrity" in manifest["predicate"]:
        c = manifest["predicate"]["board_log_integrity"]
        print(f"board chain: {c['events']} events, head {c['head'][:24]}…, valid={c['chain_valid']}")
        if c["chain_valid"]:
            print("note: anchor this manifest externally — an unanchored chain can be rewritten whole")
    return 0


if __name__ == "__main__":
    sys.exit(main())
