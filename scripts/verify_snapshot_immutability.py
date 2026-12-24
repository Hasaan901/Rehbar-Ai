#!/usr/bin/env python3
"""Check the nine original public M04 district snapshot files byte-for-byte."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = {
    "sheikhupura/manifest.json": "8aa22a2b83b844277cf7e26f539b68354c4d319fc59a3048c32d74d6a60d31e1",
    "sheikhupura/normalized_daily.json": "5560b0a839d9ffa224ab0ea0497e7845e757cd92ee83a877d62e3257946270f8",
    "sheikhupura/raw_response.json": "97f9f214b8f056a82140d14f644d3412fef526e5800fc7687563542db652a793",
    "faisalabad/manifest.json": "6f0cda409b3a6301a137bad05a07ac54264da5bb89e646850ccf51c644088823",
    "faisalabad/normalized_daily.json": "f46fbd62f8573560b24e56b32b30497ca52fc2655d5188a03f433aea28475ab2",
    "faisalabad/raw_response.json": "f3914cb6e9942891563bd72e6acf9e4b83d153018ce7a453f776506bd7163e46",
    "bahawalpur/manifest.json": "19a6576578e203ef9754e94e69da95cb203cd2f05fb5a27ab1a350b91e0195e1",
    "bahawalpur/normalized_daily.json": "3b2358505ed52df381e28ae773927ee7c198fd1a1d8fb8b5e34db9db7155ff0c",
    "bahawalpur/raw_response.json": "5df1b28db849eaacbb7b83c3f5ad1adf3c6d595ad4df5eed9751530392d5a2c3",
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    items = []
    for relative, expected in BASELINE.items():
        path = ROOT / "data/climate/snapshots" / relative
        actual = sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        items.append({"path": path.relative_to(ROOT).as_posix(), "expected_sha256": expected,
                      "actual_sha256": actual, "unchanged": actual == expected})
    report = {"file_count": len(items), "unchanged_file_count": sum(item["unchanged"] for item in items),
              "result": "PASS" if all(item["unchanged"] for item in items) else "FAIL", "files": items}
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
