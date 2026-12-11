# MAC Bench Transcripts

Public evaluation transcripts from [**Multi Agent Coordination Bench**](https://benchmarks.bespokelabs.ai/multi-agent-coordination-bench/) runs, released so researchers can inspect agent behavior, study coordination failures, and run counterfactual replay experiments.

Each task folder under `transcripts/<task>/` separates transcripts into two categories:

1. **`communication/`** — In-game / shared-channel communication logs between agents (lightweight JSONL files committed directly in git).
2. **`internal/`** — Full per-agent internal reasoning, tool-call, and tool-output trajectories (`trajectory.json`) plus world replay logs (`replay.jsonl`), hosted as GitHub Release archives with a manifest and `download.sh` helper so `git clone` stays fast.

## Available Tasks

| Task | Runs | Conditions | Folder |
|---|---:|---|---|
| Holdout (`holdout`) | 56 | `all` (`k=1,2,4,8`), `silent` (`k=8`), `noticeboard-only`, `no-radio`, `mixed` | [`transcripts/holdout`](holdout/) |
