# TCP/IP Packet Demultiplexer

CPCS-371 Computer Networks group project. The CLI captures authorized TCP
traffic with Scapy and libpcap or replays a PCAP. It reconstructs each direction
independently and writes one file per connection.

Run these commands from the project root using the existing virtual environment.

```bash
.venv/bin/python --version
.venv/bin/python -m pytest -q
.venv/bin/python tests/fixtures/make_known_capture.py captures/known.pcap
.venv/bin/python -m tcp_demux replay captures/known.pcap --output output/replay
.venv/bin/python -m tcp_demux inspect 'output/replay/[20260101T000000.123456Z]192.0.2.1.41000-192.0.2.2.18080'
```

Use a fresh output directory to repeat a replay. The program protects existing
connection files from being overwritten.

- [User manual and live demo](docs/user-manual.md)
- [Technical report and verification results](docs/technical-report.md)
- [Presentation slides](presentation/slides.html)
