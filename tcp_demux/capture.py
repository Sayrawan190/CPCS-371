"""Read live packets through Scapy's libpcap socket or replay a capture."""

from scapy.all import PcapReader, conf


def open_capture(interface: str, capture_filter: str):
    conf.use_pcap = True
    if not conf.use_pcap:
        raise RuntimeError("Scapy could not enable libpcap")
    from scapy.arch.libpcap import L2pcapListenSocket

    if conf.L2listen is not L2pcapListenSocket:
        raise RuntimeError("Scapy did not select its libpcap listener")
    return conf.L2listen(iface=interface, filter=capture_filter, promisc=False)


def capture_live(interface: str, capture_filter: str, handle) -> None:
    # Process each packet immediately. Let capture and callback errors reach the CLI.
    with open_capture(interface, capture_filter) as listener:
        print(f"Listening on {interface} via libpcap ({capture_filter})", flush=True)
        while True:
            if not listener.select([listener], remain=0.5):
                continue
            # libpcap can hold several packets in a userspace buffer. Drain
            # that buffer before waiting for the capture descriptor again.
            while True:
                packet = listener.nonblock_recv()
                if packet is None:
                    break
                handle(packet)


def replay_capture(path, handle) -> None:
    with PcapReader(str(path)) as packets:
        for packet in packets:
            handle(packet)
