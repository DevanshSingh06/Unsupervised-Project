"""Create a reproducible, event-stratified 50-record annotation pilot."""

import json
import logging

from src.data.annotation_pilot import create_annotation_pilot


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    try:
        result = create_annotation_pilot()
    except (FileExistsError, FileNotFoundError, OSError, ValueError) as error:
        logging.error("Could not create annotation pilot: %s", error)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
