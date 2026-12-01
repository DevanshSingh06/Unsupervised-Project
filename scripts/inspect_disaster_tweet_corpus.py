"""CLI for inspecting the acquired Disaster Tweet Corpus incident archive."""

import argparse
import json
import logging
from pathlib import Path

from src.data.disaster_tweet_corpus_inspection import inspect_disaster_tweet_corpus


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Inspect Disaster Tweet Corpus JSONL records and ocean-hazard candidates."
    )
    parser.add_argument("source_dir", type=Path, help="Acquired versioned raw bundle directory.")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        result = inspect_disaster_tweet_corpus(args.source_dir)
    except (FileNotFoundError, OSError, ValueError, json.JSONDecodeError) as error:
        logging.error("Disaster Tweet Corpus inspection failed: %s", error)
        return 2
    print(json.dumps({key: value for key, value in result.items() if key not in {"event_rows", "candidate_rows"}}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
