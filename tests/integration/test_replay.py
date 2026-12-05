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


def test_interleaved_large_streams_on_multiple_server_ports(tmp_path):
    from scapy.all import Ether, IP, TCP, wrpcap

    frames = []
    ethernet = Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
    source, destination = "192.0.2.1", "192.0.2.2"
    connections = [(41000, 18080), (41000, 18081), (41001, 18080)]
    expected = {
        (sport, dport): (bytes([index]) * 102400, bytes([index + 3]) * 102400)
        for index, (sport, dport) in enumerate(connections)
    }

    for offset in range(0, 102400, 1400):
        for sport, dport in connections:
            forward, reverse = expected[sport, dport]
            for src, dst, sender, receiver, payload in (
                (source, destination, sport, dport, forward),
                (destination, source, dport, sport, reverse),
            ):
                frame = ethernet / IP(src=src, dst=dst)
                frame /= TCP(sport=sender, dport=receiver, seq=100 + offset, flags="PA")
                frame /= payload[offset:offset + 1400]
                frames.append(frame)
                if offset == 0:
                    frames.append(frame.copy())

    pcap = tmp_path / "large.pcap"
    output = tmp_path / "output"
    wrpcap(str(pcap), frames)
    assert main(["replay", str(pcap), "--output", str(output)]) == 0
    outputs = list(output.iterdir())
    assert len(outputs) == len(expected)
    for path in outputs:
        record = json.loads(path.read_text())
        sport = int(record["source"].rsplit(".", 1)[1])
        dport = int(record["destination"].rsplit(".", 1)[1])
        for stream, payload in zip(record["streams"], expected.pop((sport, dport))):
            assert stream["ranges"] == [{"offset": 0, "data_hex": payload.hex()}]
    assert not expected
