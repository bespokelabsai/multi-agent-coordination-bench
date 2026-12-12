#!/usr/bin/env bash
# Download Holdout internal agent transcripts and world replays from GitHub Releases.
# Usage:
#   ./download.sh --all
#   ./download.sh --opus --replays
#   ./download.sh --sol
set -euo pipefail

REPO="bespokelabsai/multi-agent-coordination-bench"
TAG="holdout-transcripts-v1"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$HERE/extracted"
mkdir -p "$OUT"

ASSETS=()
if [ $# -eq 0 ]; then
  echo "Usage: $0 [--all | --opus | --sol | --argon | --other | --replays]"
  exit 1
fi

for arg in "$@"; do
  case "$arg" in
    --all)
      ASSETS=(
        holdout-internal-opus-5-5.tar.gz
        holdout-internal-gpt-6-1-sol.tar.gz
        holdout-internal-gemini-4-argon.tar.gz
        holdout-internal-other-models.tar.gz
        holdout-replays.tar.gz
      )
      ;;
    --opus)    ASSETS+=(holdout-internal-opus-5-5.tar.gz) ;;
    --sol)     ASSETS+=(holdout-internal-gpt-6-1-sol.tar.gz) ;;
    --argon)   ASSETS+=(holdout-internal-gemini-4-argon.tar.gz) ;;
    --other)   ASSETS+=(holdout-internal-other-models.tar.gz) ;;
    --replays) ASSETS+=(holdout-replays.tar.gz) ;;
    *) echo "Unknown flag: $arg"; exit 1 ;;
  esac
done

for asset in "${ASSETS[@]}"; do
  url="https://github.com/${REPO}/releases/download/${TAG}/${asset}"
  dest="$OUT/$asset"
  echo "Downloading $asset ..."
  if command -v gh >/dev/null 2>&1; then
    gh release download "$TAG" -R "$REPO" -p "$asset" -D "$OUT" --clobber
  else
    curl -fL "$url" -o "$dest"
  fi
  echo "Extracting $asset into $OUT ..."
  tar -xzf "$dest" -C "$OUT"
  rm -f "$dest"
done

echo "Done. Extracted into: $OUT"
