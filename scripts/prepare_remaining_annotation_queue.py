"""Create a blinded annotation queue for the post-pilot candidate records."""

import json

from src.data.remaining_annotation_queue import create_remaining_annotation_files


def main() -> int:
    result = create_remaining_annotation_files()
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
