# TCP/IP Packet Demultiplexer

## Introduction

The link layer carries frames on the local network. The Internet layer uses IP
addresses to route packets. The transport layer uses TCP ports to distinguish
applications and sequence numbers to deliver ordered bytes. The application
layer interprets the resulting byte streams.

Packet demultiplexing groups traffic by communicating endpoints. It helps an
analyst follow a protocol exchange, diagnose retransmissions or missing
segments, monitor network behavior, and analyze evidence in an authorized
capture. This project reconstructs the observed TCP payload from both
directions and stores it in one file per connection.

## Design

```text
Selected interface -> libpcap listener --+
                                         +--> Packet handler -> Connection table
Known capture file -> Scapy PCAP reader -+                           |
                                                                     v
                                                          TCP sequence ranges
                                                                     |
                                                                     v
                                                          One file per connection
```

The CLI initializes the selected input, invokes the shared handler, and
finalizes output. The handler finds the IP and TCP headers, validates the
declared lengths against captured bytes, and extracts the endpoints and payload.
A sorted pair of endpoints is the lookup key, so packets in either direction
reach the same connection. The first observed packet sets the filename
timestamp and endpoint order. With a complete handshake this is the initiating
SYN. A new initial SYN can start a new session on a reused endpoint pair.

## Implementation

- Capture uses a Scapy `L2pcapListenSocket` with a restricted BPF filter,
  disabled promiscuous mode, and per-packet processing. After a descriptor
  becomes ready, the loop drains libpcap's userspace buffer before waiting
  again. The CLI reports total delivered packets and packets skipped by the
  handler.
- Each direction has its own 32-bit TCP sequence space. Reassembly inserts only
  previously unseen byte positions. SYN consumes one position before payload.
  FIN tracks shutdown and contributes no payload. Sequence offsets unwrap
  relative to the latest high-water mark. On overlap conflicts, the first
  captured bytes take precedence and the conflict count is reported.
- Output uses the exact pattern `[timestamp]sourceip.sourceport-destip.destport`.
  The timestamp is UTC in `YYYYMMDDTHHMMSS.ffffffZ` form. Files contain endpoint
  labels and directional ranges with signed byte offsets and hexadecimal data.
  Exclusive creation prevents overwriting prior captures.
- Closed sessions can accept late segments until the tuple is reused or the
  input ends. Ctrl+C finalizes live sessions and EOF finalizes offline sessions.

## Testing and validation

The final suite passed 17 pytest tests on Ubuntu 24.04.5, Python 3.12.3,
Scapy 2.8.0, and pytest 9.2.0. Unit tests exercise libpcap initialization,
buffer draining, IPv4 and IPv6 handling, connection reuse, malformed or
truncated input, retransmission, sequence wraparound, and storage failure.
Integration tests exercise the CLI with a known PCAP, an invalid input, a
nonexistent-interface error, an invalid output path, and an interrupt that
saves a bidirectional connection. Capture errors and the interrupt use
controlled substitutes for the privileged interface. A second PCAP test
interleaves three connections over two server ports with 100 KiB in each
direction per connection, including duplicate packets.

The known-PCAP replay produced two files and matched all 17 expected payload
bytes. The replay delivered 10 packets to the handler, which skipped one UDP
packet. Wall time was 1.56 s, user CPU time was 0.37 s, system CPU time was
0.07 s, and peak resident memory was 71,716 KiB. GNU time measured the whole
replay process, including startup and output writing. This is one run of a
small fixture.

The team reported a single-connection live demonstration with 10 packets,
zero skipped packets, and one file containing 15 forward bytes and 13
reverse bytes. No payload conflicts were reported.

The first full privileged loopback run passed the one-connection, five-
connection, and multi-port scenarios. In the 100 KiB scenarios, six of ten
sequential connections and one of ten concurrent connections passed exact
validation. The sequential run stored ten files, but only nine expected
endpoint pairs appeared in the filenames. The counts describe packets
delivered to the application. No libpcap drop statistics were collected, so
the cause of incomplete capture is unresolved. The current generator spaces
8 KiB writes by 20 ms in the 100 KiB cases. A new privileged run is needed to
measure the effect. The socket-only runs verified the full request and reply
bytes in each of the five scenarios.

See [testing evidence](../results/README.md) for the measured CSVs, experiment
commands, log files, and the screenshot checklist.

## Limitations

TCP retransmissions are introduced deterministically in the PCAP tests.
Local socket tests do not intentionally cause live retransmissions. Packets
discarded by BPF and kernel drops are outside the CLI's delivered-packet
count. The memory and timing result is a single offline observation.


The program keeps observed payload ranges in memory until finalization or tuple
reuse and is intended for short, controlled captures. It skips IP fragments and
IPv6 extension-header chains. TCP checksums are outside the validation scope,
and encrypted application bytes remain encrypted. Some sessions in a partial
capture cannot be separated reliably if their handshakes were missed. Missing
bytes are represented by gaps between recorded ranges. A second output with
an identical timestamp and endpoint name produces a collision error. Output
filenames containing IPv6 colons require a filesystem that supports them.

## Conclusion

Version 1.0 grouped interleaved TCP traffic into separate bidirectional
records and reproduced the known payload bytes and gaps. The loopback
generator verified concurrent, multi-port, and large transfers at the socket
level. The remaining validation step is to rerun the paced scenarios with capture
privileges and attach the resulting CSV and screenshots.

## Submission rubric checklist

| Criterion | Marks | Evidence or remaining work |
|---|---:|---|
| Code structure | 5 | CLI, capture, demultiplexer, reassembly, and storage have separate responsibilities. |
| Readability | 5 | Conventional formatting and explicit packet, direction, and byte-range handling. |
| Comments | 5 | Comments explain TCP sequence arithmetic, BPF capture flow, and storage decisions. |
| Naming conventions | 5 | Meaningful and consistent module, function, endpoint, and range names. |
| Packet capture | 10 | Dedicated libpcap initializer and capture loop. Initial live run reported by the team. Three expanded scenarios passed. The paced 100 KiB rerun awaits privileges. |
| Demultiplexing | 10 | Both endpoint directions share a connection key. Interleaved and reused tuples are tested. |
| Data storage | 10 | One correctly named file per connection in both replay validations. |
| Error handling | 10 | Covers malformed packets, interface and input errors, storage failures, collisions, and SIGINT finalization. |
| Unit testing | 10 | Capture initialization, buffer draining, packet parsing, TCP sequencing, and storage. |
| Integration testing | 5 | CLI replay of known and large interleaved PCAPs, input and output failures, and simulated capture interruption. |
| Validation | 5 | Exact filenames and payload comparisons, including duplicate packets and byte offsets. |
| Code documentation | 5 | Module docstrings and inline networking and error-handling comments. |
| User manual | 3 | Setup, commands, offline validation, live test suite, and demonstration. |
| Technical report | 2 | Background, architecture diagram, implementation, methodology, measurements, limitations, and conclusion. |
| Slides and visual aids | 5 | Presentation includes the design, pipeline, test results, and demo. Add real capture screenshots. |
| Live demo | 5 | Local client/server and demonstration commands are ready. Rehearse with capture privileges and assign every member a role. |
| **Total available** | **100** | Formal marks are assigned by the course evaluator. |

Submit one package for the group containing member names and university IDs,
source code, user manual, technical report, and presentation slides. The
assignment PDF lists November 30, 2025 as the due date even though the cover
identifies the term as Fall 2026–2027. Confirm the lab slot and submission date
with the course staff.
