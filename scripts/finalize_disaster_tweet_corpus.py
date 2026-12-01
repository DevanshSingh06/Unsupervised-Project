"""Create a non-destructive human annotation queue and provisional dataset views."""

import json
import logging

from src.data.disaster_tweet_corpus_finalization import (
    finalize_disaster_tweet_corpus,
)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        result = finalize_disaster_tweet_corpus()
    except (FileNotFoundError, OSError, ValueError) as error:
        logging.error("Disaster Tweet Corpus finalization failed: %s", error)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
