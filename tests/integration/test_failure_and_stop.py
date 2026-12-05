"""Exercise CLI errors and Ctrl+C finalization without capture privileges."""

import json

from scapy.all import Ether, IP, TCP

from tcp_demux import capture
from tcp_demux.__main__ import main


def test_interrupt_saves_single_connection(tmp_path, monkeypatch, capsys):
    def interrupted_capture(interface, capture_filter, handle):
        for src, dst, sport, dport, data in (
            ("192.0.2.1", "192.0.2.2", 42000, 18080, b"request"),
            ("192.0.2.2", "192.0.2.1", 18080, 42000, b"reply"),
        ):
            frame = Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
            frame /= IP(src=src, dst=dst) / TCP(sport=sport, dport=dport, flags="PA") / data
            handle(Ether(bytes(frame)))
        raise KeyboardInterrupt

    monkeypatch.setattr(capture, "capture_live", interrupted_capture)
    assert main(["live", "--interface", "lo", "--filter", "port 18080",
                 "--output", str(tmp_path)]) == 0
    path, = tmp_path.iterdir()
    streams = json.loads(path.read_text())["streams"]
    assert [stream["ranges"] for stream in streams] == [
        [{"offset": 0, "data_hex": b"request".hex()}],
        [{"offset": 0, "data_hex": b"reply".hex()}],
    ]
    assert "Captured packets: 2" in capsys.readouterr().out


def test_invalid_interface_reports_error(tmp_path, monkeypatch, capsys):
    def reject_interface(interface, _):
        raise OSError(f"{interface}: No such device")

    monkeypatch.setattr(capture, "open_capture", reject_interface)
    assert main(["live", "--interface", "missing0", "--filter", "port 18080",
                 "--output", str(tmp_path)]) == 1
    assert "missing0: No such device" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())


def test_invalid_capture_and_output_path(tmp_path, capsys):
    invalid_pcap = tmp_path / "invalid.pcap"
    invalid_pcap.write_text("Invalid capture format")
    assert main(["replay", str(invalid_pcap), "--output", str(tmp_path / "output")]) == 1
    assert "Error:" in capsys.readouterr().err

    assert main(["replay", str(invalid_pcap), "--output", str(invalid_pcap)]) == 1
    assert "File exists" in capsys.readouterr().err
