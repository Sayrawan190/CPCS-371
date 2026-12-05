# TCP/IP Packet Demultiplexer 1.0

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

## Validation evidence

The final automated run passed 17 tests. See the
[measured results and reproduction commands](results/README.md) for the known
PCAP, loopback socket exchanges, and the first full live run. Three live
scenarios passed. The two 100 KiB scenarios need a privileged rerun.

Run the five full capture scenarios on your Ubuntu system with capture privileges:

```bash
sudo .venv/bin/python demo/validate_loopback.py --results "results/local-live-$(date +%Y%m%d-%H%M%S)"
```

- [User manual and live demo](docs/user-manual.md)
- [Technical report and verification results](docs/technical-report.md)
- [Presentation slides](presentation/slides.html)
