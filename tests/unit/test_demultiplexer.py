import pytest
from scapy.all import Ether, IP, IPv6, TCP

from tcp_demux.demultiplexer import Demultiplexer


ETHERNET = Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")


def packet(network, flags, sequence, data=b"", *, reverse=False):
    ports = (80, 40000) if reverse else (40000, 80)
    frame = ETHERNET / network / TCP(sport=ports[0], dport=ports[1], seq=sequence, flags=flags)
    if data:
        frame /= data
    return Ether(bytes(frame))


@pytest.mark.parametrize(
    ("network", "source", "destination"),
    [(IP, "192.0.2.1", "192.0.2.2"), (IPv6, "2001:db8::1", "2001:db8::2")],
)
def test_reverse_direction_and_connection_reuse(network, source, destination):
    forward = network(src=source, dst=destination)
    reverse = network(src=destination, dst=source)
    results = []
    demux = Demultiplexer(results.append)
    demux.handle(packet(forward, "S", 9))
    demux.handle(packet(forward, "S", 9))
    demux.handle(packet(reverse, "SA", 99, reverse=True))
    demux.handle(packet(forward, "PA", 10, b"request"))
    demux.handle(packet(forward, "FA", 17))
    demux.handle(packet(reverse, "PA", 100, b"reply", reverse=True))
    demux.handle(packet(reverse, "FA", 105, reverse=True))
    demux.handle(packet(forward, "S", 9))
    demux.handle(packet(forward, "PA", 10, b"next"))
    demux.finish()

    assert len(results) == 2
    assert list(results[0].streams[0].contiguous_ranges()) == [(0, b"request")]
    assert list(results[0].streams[1].contiguous_ranges()) == [(0, b"reply")]
    assert list(results[1].streams[0].contiguous_ranges()) == [(0, b"next")]


def test_skip_truncated_malformed_fragment_and_non_tcp():
    network = IP(src="192.0.2.1", dst="192.0.2.2")
    complete = packet(network, "PA", 10, b"hello")
    invalid_header = bytes(ETHERNET / network / TCP(dataofs=3))
    fragment = bytes(ETHERNET / IP(flags="MF") / TCP())
    demux = Demultiplexer(lambda connection: pytest.fail("Unexpected connection"))
    for frame in (Ether(bytes(complete)[:-2]), Ether(invalid_header), Ether(fragment), network):
        demux.handle(frame)
    demux.finish()
    assert demux.skipped == 4
