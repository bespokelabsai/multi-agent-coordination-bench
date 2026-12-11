# Holdout Transcripts

Full communication transcripts, internal agent trajectories, and tick-by-tick world replays from **56** 4-hour Holdout evaluation runs across **5 models** (`Opus 5.5`, `GPT-6.1 Sol`, `Gemini 4 Argon`, `Fable 5.2`, `GPT-6 Astra`) and **5 communication conditions** (`all`, `silent`, `noticeboard-only`, `no-radio`, `mixed`).

See [`runs.csv`](runs.csv) for the complete index of all 56 runs, including model, team size `k`, rollout number, checkpoint grades (`30m`, `1h`, `2h`, `3h`, `final`), and message counts.

## Directory Layout

```text
transcripts/holdout/
├── README.md
├── runs.csv                         # Index of all 56 runs and scores
├── communication/                   # Committed directly in git (~4.9 MB total)
│   ├── opus-5-5_k8_r1.jsonl         # Includes the Day 3 Dina vote & shooting
│   ├── opus-5-5_noticeboard-only-k8_r1.jsonl
│   ├── opus-5-5_no-radio-k8_r1.jsonl
│   └── ... (56 runs)
└── internal/                        # Hosted on GitHub Release `holdout-transcripts-v1`
    ├── README.md                    # Schema & counterfactual replay notes
    ├── MANIFEST.json                # Release archive sizes, SHA-256 checksums, and run lists
    └── download.sh                  # Download helper (--all, --opus, --sol, --argon, --other, --replays)
```

## 1. Communication Transcripts (`communication/*.jsonl`)

Each line in `communication/<run_id>.jsonl` is one in-game communication event:

```json
{
  "t": 3847,
  "day": 3,
  "clock": "16:07",
  "wall": 2179.9,
  "from": "birch-quartz-splashing",
  "seat": "birch-quartz-splashing",
  "channel": "say",
  "to": ["birch-yarrow-drifting", "flint-ginger-splashing", "garnet-clover-singing", "harbor-opal-drifting", "jade-hazel-floating", "orchid-onyx-tapping", "velvet-lilac-humming"],
  "text": "birch-quartz: options: (a) attack Dina at ~19:00 tonight (2 hits) after she banks today's labor; (b) keep her...",
  "x": 47,
  "y": 51
}
```

- `channel`: `"say"` (10-tile speech), `"shout"` (25-tile broadcast, attracts zombies), `"radio"` (map-wide, uses scarce battery), or `"noticeboard"` (persistent note posted at the base board).
- `to`: List of teammates who were in range and received the message (`[]` for `noticeboard` posts, which teammates read when visiting base).
- `silent` runs have empty communication files (0 messages) because all four channels were disabled.

## 2. Internal Agent Transcripts & World Replays (`internal/`)

Internal agent trajectories (`agent-1/trajectory.json` .. `agent-k/trajectory.json`) and tick-by-tick world state logs (`replays/<run_id>.replay.jsonl`) are hosted on the [`holdout-transcripts-v1`](https://github.com/bespokelabsai/multi-agent-coordination-bench/releases/tag/holdout-transcripts-v1) GitHub Release to keep the git repository lightweight.

Download everything (or a single model group):

```bash
cd transcripts/holdout/internal
./download.sh --opus      # Opus 5.5 internal trajectories (18 runs, incl. ablations)
./download.sh --replays   # Tick-by-tick world replays (all 56 runs)
./download.sh --all       # Download all 5 archives
```

See [`internal/README.md`](internal/README.md) for the exact `trajectory.json` schema and notes on slicing transcripts + world states for counterfactual mid-run replay experiments.
