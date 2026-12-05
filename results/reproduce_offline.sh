#!/usr/bin/env bash
# Run from the project root. Use a fresh evidence directory.
set -euo pipefail
evidence=${1:?Usage: bash results/reproduce_offline.sh NEW_DIRECTORY}
mkdir "$evidence"
.venv/bin/python -m pytest -q | tee "$evidence/pytest.txt"
fixture_dir=$(mktemp -d)
trap 'rm -r -- "$fixture_dir"' EXIT
.venv/bin/python tests/fixtures/make_known_capture.py "$fixture_dir/known.pcap"
/usr/bin/time -f '%e,%U,%S,%M' -o "$evidence/time.txt" \
    .venv/bin/python -m tcp_demux replay "$fixture_dir/known.pcap" \
    --output "$evidence/representative" | tee "$evidence/replay.log"
.venv/bin/python - "$evidence" <<'PY'
import csv
import json
from pathlib import Path
import re
import sys

directory = Path(sys.argv[1])
expected = {
    "[20260101T000000.123456Z]192.0.2.1.41000-192.0.2.2.18080": (
        [(0, b"hello\x00")], [(0, b"ok"), (4, b"end")]
    ),
    "[20260101T000002.123456Z]192.0.2.1.42000-192.0.2.2.18080": (
        [(0, b"second")], []
    ),
}
files = {path.name: path for path in (directory / "representative").iterdir()}
expected_bytes = sum(len(data) for streams in expected.values() for stream in streams for _, data in stream)
captured_bytes = 0
matched = 0
details = {}
for name, path in sorted(files.items()):
    record = json.loads(path.read_text())
    actual = tuple([
        (item["offset"], bytes.fromhex(item["data_hex"])) for item in stream["ranges"]
    ] for stream in record["streams"])
    matches = actual == expected.get(name)
    matched += matches
    captured_bytes += sum(len(data) for stream in actual for _, data in stream)
    details[name] = {"expected": repr(expected.get(name)), "actual": repr(actual), "matches": matches}

log = (directory / "replay.log").read_text()

def count(label):
    return int(re.search(rf"^{label}: (\d+)$", log, re.MULTILINE)[1])

wall, user, system, maximum_rss = (directory / "time.txt").read_text().strip().split(",")
row = {
    "scenario": "known_pcap", "generated_connections": len(expected),
    "captured_connections": len(files.keys() & expected.keys()),
    "captured_packets": count("Captured packets"), "skipped_packets": count("Skipped packets"),
    "expected_payload_bytes": expected_bytes, "captured_payload_bytes": captured_bytes,
    "output_files": len(files), "payload_validation_percent": 100 * matched / len(expected),
    "wall_seconds": wall, "cpu_user_seconds": user, "cpu_system_seconds": system,
    "peak_rss_kib": maximum_rss,
}
with (directory / "measurements.csv").open("w", newline="") as out:
    writer = csv.DictWriter(out, fieldnames=row)
    writer.writeheader()
    writer.writerow(row)
(directory / "validation.json").write_text(json.dumps(details, indent=2) + "\n")
if matched != len(expected) or files.keys() != expected.keys():
    sys.exit("Known PCAP validation failed")
PY
