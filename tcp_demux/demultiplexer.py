"""Validate TCP packets and group both directions of each connection."""

from dataclasses import dataclass, field
from decimal import Decimal

from scapy.layers.inet import IP, TCP
from scapy.layers.inet6 import IPv6

from .reassembly import Stream


@dataclass(frozen=True, order=True)
class Endpoint:
    address: str
    port: int

    def __str__(self) -> str:
        return f"{self.address}.{self.port}"


@dataclass
class Connection:
    source: Endpoint
    destination: Endpoint
    timestamp_us: int
    initial_syn: tuple[Endpoint, int] | None
    streams: tuple[Stream, Stream] = field(default_factory=lambda: (Stream(), Stream()))
    finishes: set[int] = field(default_factory=set)
    reset: bool = False

    @property
    def closed(self) -> bool:
        return self.reset or len(self.finishes) == 2


def tcp_payload(network, tcp) -> bytes | None:
    # Compare captured bytes with the declared IP length. Ethernet padding is
    # outside that length. Fragments and IPv6 extension headers are skipped.
    if isinstance(network, IP):
        if network.version != 4 or network.frag or network.flags.MF or network.ihl < 5:
            return None
        tcp_length = network.len - network.ihl * 4
    else:
        if network.version != 6:
            return None
        tcp_length = network.plen
    header_length = tcp.dataofs * 4
    wire = tcp.original
    if not 20 <= header_length <= tcp_length <= len(wire):
        return None
    return wire[header_length:tcp_length]


class Demultiplexer:
    def __init__(self, save):
        self.save = save
        self.connections: dict[tuple[Endpoint, Endpoint], Connection] = {}
        self.skipped = 0

    def handle(self, packet) -> None:
        network = packet.getlayer(IP) or packet.getlayer(IPv6)
        if network is None or not isinstance(network.payload, TCP):
            self.skipped += 1
            return

        tcp = network.payload
        try:
            payload = tcp_payload(network, tcp)
            timestamp_us = int(Decimal(str(packet.time)) * 1_000_000)
        except (TypeError, ValueError, ArithmeticError):
            self.skipped += 1
            return
        if payload is None:
            self.skipped += 1
            return

        source = Endpoint(network.src, tcp.sport)
        destination = Endpoint(network.dst, tcp.dport)
        key = tuple(sorted((source, destination)))
        connection = self.connections.get(key)
        syn = (source, tcp.seq) if tcp.flags.S and not tcp.flags.A else None
        if connection is not None and syn and (
            connection.closed or connection.initial_syn != syn
        ):
            self.save(connection)
            connection = None
        if connection is None:
            connection = Connection(source, destination, timestamp_us, syn)
            self.connections[key] = connection

        direction = int(source != connection.source)
        stream = connection.streams[direction]
        if payload or tcp.flags.S:
            stream.add(tcp.seq, payload, syn=bool(tcp.flags.S))
        # FIN follows the sender's final data. Track it without adding a byte.
        if tcp.flags.F:
            connection.finishes.add(direction)
        if tcp.flags.R:
            connection.reset = True

    def finish(self) -> None:
        while self.connections:
            key = next(iter(self.connections))
            self.save(self.connections[key])
            del self.connections[key]
