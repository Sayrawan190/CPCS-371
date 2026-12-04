"""Generate a deterministic offline TCP capture without sending packets."""

import argparse
from decimal import Decimal
from pathlib import Path

from scapy.all import Ether, IP, TCP, UDP, wrpcap


def write_capture(path: Path) -> None:
    source, destination = "192.0.2.1", "192.0.2.2"
    packets = []
    ethernet = Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")

    def add(sport, dport, seq, flags, data=b"", *, reverse=False):
        sender, receiver = (destination, source) if reverse else (source, destination)
        frame = ethernet / IP(src=sender, dst=receiver)
        frame /= TCP(sport=sport, dport=dport, seq=seq, flags=flags)
        if data:
            frame /= data
        frame.time = Decimal("1767225600.123456") + len(packets)
        packets.append(frame)

    add(41000, 18080, 100, "S")
    add(18080, 41000, 200, "SA", reverse=True)
    add(42000, 18080, 300, "S")
    add(41000, 18080, 104, "PA", b"lo\x00")
    add(42000, 18080, 301, "PA", b"second")
    add(41000, 18080, 101, "PA", b"hel")
    add(41000, 18080, 103, "PA", b"llo")
    add(18080, 41000, 201, "PA", b"ok", reverse=True)
    add(18080, 41000, 205, "PA", b"end", reverse=True)
    packets.append(ethernet / IP(src=source, dst=destination) / UDP())

    path.parent.mkdir(parents=True, exist_ok=True)
    wrpcap(str(path), packets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    write_capture(parser.parse_args().output)
