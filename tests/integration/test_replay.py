import json
from pathlib import Path
import subprocess
import sys

from tcp_demux.__main__ import main


def test_replay_known_capture_through_cli(tmp_path):
    capture = tmp_path / "known.pcap"
    subprocess.run(
        [sys.executable, "tests/fixtures/make_known_capture.py", str(capture)],
        capture_output=True, text=True, check=True,
    )
    output = tmp_path / "output"
    result = subprocess.run(
        [sys.executable, "-m", "tcp_demux", "replay", str(capture), "--output", str(output)],
        capture_output=True, text=True, check=True,
    )
    assert "Skipped packets: 1" in result.stdout
    expected = {
        "[20260101T000000.123456Z]192.0.2.1.41000-192.0.2.2.18080": (
            [(0, b"hello\x00")], [(0, b"ok"), (4, b"end")]
        ),
        "[20260101T000002.123456Z]192.0.2.1.42000-192.0.2.2.18080": (
            [(0, b"second")], []
        ),
    }
    assert {path.name for path in output.iterdir()} == set(expected)
    for name, streams in expected.items():
        record = json.loads((output / name).read_text(encoding="utf-8"))
        assert [stream["direction"] for stream in record["streams"]] == ["forward", "reverse"]
        for stream, ranges in zip(record["streams"], streams):
            assert [
                (item["offset"], bytes.fromhex(item["data_hex"]))
                for item in stream["ranges"]
            ] == ranges


def test_missing_file_reports_error(tmp_path, capsys):
    missing = str(tmp_path / "missing.pcap")
    assert main(["replay", missing, "--output", str(tmp_path / "output")]) == 1
    assert Path(missing).name in capsys.readouterr().err
