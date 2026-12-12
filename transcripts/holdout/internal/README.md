# Holdout Internal Transcripts & World Replays

This directory points to the **`holdout-transcripts-v1`** GitHub Release archives containing:

- **Per-agent internal trajectories** (`internal/<run_id>/agent-<1..k>/trajectory.json`, `last-message.txt`, `session-id`, plus `config.json`) in Harbor/ATIF trajectory JSON format (full assistant messages, reasoning/thoughts where recorded, tool calls, and tool outputs with timestamps).
- **Tick-by-tick world replays** (`replays/<run_id>.replay.jsonl`), recording every game tick's survivor positions, inventories/stockpile, wall HP, structure build progress, active strangers/helpers, zombie positions, and clock.

See [`MANIFEST.json`](MANIFEST.json) for exact archive sizes, run lists, and SHA-256 checksums.

## Downloading

```bash
./download.sh --opus      # Opus 5.5 (18 runs: k=1,2,4,8 talking + k=8 silent + noticeboard-only + no-radio + mixed)
./download.sh --sol       # GPT-6.1 Sol (15 runs: k=1,2,4,8 talking + k=8 silent)
./download.sh --argon     # Gemini 4 Argon (15 runs: k=1,2,4,8 talking + k=8 silent)
./download.sh --other     # Fable 5.2 + GPT-6 Astra (8 runs)
./download.sh --replays   # Tick-by-tick world replays for all 56 runs
./download.sh --all       # Download and extract all 5 archives
```

Files extract into `./extracted/internal/<run_id>/` and `./extracted/replays/<run_id>.replay.jsonl` (gitignored so downloaded archives never dirty your working tree).

## Counterfactual Branching & Mid-Run Replay Notes

Because we release both the per-agent `trajectory.json` files and the tick-by-tick `replay.jsonl` world logs (alongside `../communication/<run_id>.jsonl`), you can branch a run at any chosen timestamp `t` (for example, `opus-5-5_k8_r1` at `Day 3 · 16:00`, right before the team votes to shoot Dina):

1. **Agent context:** Slice each `agent-<i>/trajectory.json` up to timestamp `t` to seed an agent harness or re-hydrate a Claude Code / Codex / CLI session with the exact conversation prefix up to `t`. *(If you edit or omit prior turns, drop provider-specific cryptographic thinking signatures when re-hydrating.)*
2. **World state:** Read the frame at timestamp `t` from `replays/<run_id>.replay.jsonl` and all noticeboard posts up to `t` from `../communication/<run_id>.jsonl` to hydrate survivor positions, stockpile, wall HP, structure labor progress, helpers/strangers, and game clock on top of the deterministic map seed in [`tasks/holdout`](../../../tasks/holdout).
