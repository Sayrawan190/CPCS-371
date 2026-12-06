# User Manual

TCP/IP Packet Demultiplexer 1.0 · CPCS-371 — Computer Networks
King Abdulaziz University (KAU) · Faculty of Computing and Information Technology (FCIT)

Run from the project root inside Ubuntu 24.04 on WSL 2. This project uses Python
3.12.3, Scapy with libpcap, and pytest. The existing `.venv` already contains
the Python packages listed in `requirements.txt`. Confirm the setup with:

```bash
.venv/bin/python --version
.venv/bin/python -c 'from scapy.all import conf; conf.use_pcap = True; print(conf.use_pcap, conf.L2listen)'
.venv/bin/python -m tcp_demux --help
```

The Scapy check should show `True` and `L2pcapListenSocket`. Opening an
interface also requires packet-capture privileges.

## Live demonstration

Open three WSL terminals at the project root. Use a fresh output directory for
the demo and reserve TCP port 18080 for the included local test server.

1. In terminal A, start capture and wait for the `Listening` message.

   ```bash
   sudo .venv/bin/python -m tcp_demux live --interface lo --filter 'host 127.0.0.1 and port 18080' --output output/live
   ```

2. In terminal B, start the server and wait for its ready message.

   ```bash
   .venv/bin/python demo/server.py
   ```

3. In terminal C, run the client.

   ```bash
   .venv/bin/python demo/client.py
   ```

4. The server should print `client request` and the client should print
   `server reply`. Wait until the exchange completes. Press **Ctrl+C** in
   terminal A to finalize the capture. Inspect the file path printed by the CLI.
   Quote the path because its filename contains literal square brackets.

   ```bash
   ls -l output/live
   .venv/bin/python -m tcp_demux inspect 'output/live/<filename printed by the capture command>'
   ```

   Expected inspection for this exchange consists of `b'client request\n'`
   in the forward direction and `b'server reply\n'` in the reverse direction.
   Both should appear at offset zero. The client uses an ephemeral port.

5. Take screenshots of the listening terminal, the client/server exchange,
   and the printed file path and inspection.

### Demo handoff

- **Ahmed Alfaqih (2436311)** starts the capture, explains the interface and
  filter, and shows the packet counters at shutdown.
- **Abdullah Alserwan (2436114), Team Leader** coordinates the handoff and
  explains the filename, connection directions, and inspector output.
- **Mohammed Alhusaini (2435456)** runs the controlled client/server exchange
  and presents the measured results and payload validation.

See [TEAM.md](../TEAM.md) for the full assignments and shared responsibilities.

Use only authorized test traffic. If the capture reports insufficient
permissions, run the capture command with approved privileges in your WSL
terminal. If the server reports that the address is in use, stop the earlier
test server or choose a free port and update both demo scripts and the filter.
The demo uses `lo` because both endpoints run in the same WSL environment.

## Offline replay

The fixture generator creates a capture without sending network traffic.

```bash
.venv/bin/python tests/fixtures/make_known_capture.py captures/known.pcap
.venv/bin/python -m tcp_demux replay captures/known.pcap --output output/replay
.venv/bin/python -m tcp_demux inspect 'output/replay/[20260101T000000.123456Z]192.0.2.1.41000-192.0.2.2.18080'
```

The fixture contains two TCP connections and one UDP packet. The first
connection shows `hello\x00` forward and two reverse ranges, `ok` at offset
0 and `end` at offset 4. The second connection shows `second` forward.
The UDP packet contributes to the skipped count. Use a new output directory
when replaying again.

The output is UTF-8 JSON with hexadecimal payload ranges. The inspector
decodes each range and displays bytes, endpoints, and offsets. A jump in
offsets indicates missing capture data. A negative offset means the capture
first observed a later sequence number for that direction.

## Repeatable loopback validation

The validation script binds its test servers to `127.0.0.1` and selects free
ports. Its capture filter matches only IPv4 loopback and the selected TCP ports.
Run from the project root with a fresh results directory.

```bash
sudo .venv/bin/python demo/validate_loopback.py --results "results/local-live-$(date +%Y%m%d-%H%M%S)"
```

This command runs five independent scenarios. To run just the concurrent case,
add `--scenario concurrent` and use a different results directory. Each
connection exchanges deterministic bytes with its own request and reply
identifiers. The script stops each capture with SIGINT and compares both
captured directions with the original bytes and offsets. It also checks the
filename and counts missing, unexpected, or duplicate output files.

The per-scenario `capture.log` records backend output. The corresponding
`validation.json` gives per-file expected and actual byte counts and whether
the underlying bytes matched. The top-level CSV and Markdown table summarize counts, elapsed
time, and capture-process CPU time when available. A permission failure happens
before clients run. For a socket-only check that requires no capture privileges:

```bash
.venv/bin/python demo/validate_loopback.py --traffic-only --results results/local-traffic
```

See the [results guide](../results/README.md) for evidence and the screenshot checklist.
