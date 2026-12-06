# TCP/IP Packet Demultiplexer

Version 1.0 · CPCS-371 — Computer Networks
King Abdulaziz University (KAU) · Faculty of Computing and Information Technology (FCIT)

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

The single-connection live demonstration captured 10 packets, skipped zero,
and wrote one file. Inspection showed 15 forward bytes and 13 reverse bytes,
both at offset zero with zero payload conflicts.

### Expanded live capture

On December 5, 2026, the final loopback run passed all five live scenarios.
The two 100 KiB scenarios used 8 KiB writes spaced by 20 ms. In the concurrent
scenario, all ten client sockets connected before sending their payloads.
The validator matched each captured file to its expected endpoints and
compared the stored bytes and offsets in both directions.

| Scenario | KiB per direction | Connections / files | Packets | Skipped | Expected / captured bytes | Match | Wall time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single | 1 | 1 / 1 | 10 | 0 | 2,048 / 2,048 | 100.0% | 2.42 s |
| Five sequential | 10 | 5 / 5 | 50 | 0 | 102,400 / 102,400 | 100.0% | 2.40 s |
| Ten sequential | 100 | 10 / 10 | 580 | 0 | 2,048,000 / 2,048,000 | 100.0% | 7.59 s |
| Ten concurrent | 100 | 10 / 10 | 581 | 0 | 2,048,000 / 2,048,000 | 100.0% | 4.80 s |
| Two server ports | 10 | 10 / 10 | 100 | 0 | 204,800 / 204,800 | 100.0% | 3.13 s |

All 36 generated connections produced separate files with exact payload
matches. Wall time includes setup and shutdown. The CSV records unrounded
times and capture-process CPU time.

The initial expanded run matched six of ten sequential connections and one
of ten concurrent connections in the 100 KiB scenarios. It did not record
libpcap drop statistics, so the cause of the missing bytes remains unconfirmed.
The final results describe the paced workload.

[Final live CSV](../results/final-live/measurements.csv) ·
[Full measurements table](../results/final-live/measurements.md) ·
[Reproduction commands](../results/README.md)

### Screenshot evidence

1. Automated test run with 17 passing tests.

   ![Automated test run with 17 passing tests.](image.png)

2. libpcap listening on the loopback interface with the demonstration filter.

   ![libpcap listening on the loopback interface with the demonstration filter.](image%20copy.png)

3. Local server and client showing the request and reply.

   ![Local server and client showing the request and reply.](image%20copy%203.png)

4. Capture shutdown, the exact output filename, and packet counts.

   ![Capture shutdown, the exact output filename, and packet counts.](image%20copy%204.png)

5. Inspection of the saved request and reply in both directions.

   ![Inspection of the saved request and reply in both directions.](image%20copy%205.png)

6. Five live scenarios with exact byte matches.

   ![Five live scenarios with exact byte matches.](image%20copy%206.png)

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
records and reproduced the known payload bytes and gaps. The final live loopback run verified 36 bidirectional connections across five
scenarios, including ten concurrent transfers and two server ports. Every
stored payload matched the transmitted bytes.

## Team Contributions

The table records assigned areas of ownership and presentation for the shared
project.

| Member | Student ID | Assigned responsibilities |
|---|---|---|
| Ahmed Alfaqih | 2436311 | Packet Capture & System Architecture. Component interaction, interface selection, Scapy and libpcap initialization, BPF filters, live capture, and capture errors. |
| Abdullah Alserwan | 2436114 | Team Leader — Demultiplexing, TCP Reassembly & Data Storage. Technical integration, packet parsing, 4-tuple identification and bidirectional handling, TCP sequence and reassembly cases, connection reuse, filename formatting, storage, and inspection. |
| Mohammed Alhusaini | 2435456 | Testing, Validation & Performance Evaluation. Unit, integration, and live loopback tests, multiple and concurrent connections, multiple ports, payload comparisons, performance analysis, and CSV and Markdown evidence. |

All members share preparation of the technical report, user manual, and
presentation, as well as the live demonstration, final review, and submission.
See [TEAM.md](../TEAM.md) for the full assignments and presentation roles.

## Submission rubric checklist

| Criterion | Marks | Evidence or remaining work |
|---|---:|---|
| Code structure | 5 | CLI, capture, demultiplexer, reassembly, and storage have separate responsibilities. |
| Readability | 5 | Conventional formatting and explicit packet, direction, and byte-range handling. |
| Comments | 5 | Comments explain TCP sequence arithmetic, BPF capture flow, and storage decisions. |
| Naming conventions | 5 | Meaningful and consistent module, function, endpoint, and range names. |
| Packet capture | 10 | Dedicated libpcap initializer and capture loop. All five final live scenarios passed. |
| Demultiplexing | 10 | Both endpoint directions share a connection key. Interleaved and reused tuples are tested. |
| Data storage | 10 | One correctly named file per connection in both replay validations. |
| Error handling | 10 | Covers malformed packets, interface and input errors, storage failures, collisions, and SIGINT finalization. |
| Unit testing | 10 | Capture initialization, buffer draining, packet parsing, TCP sequencing, and storage. |
| Integration testing | 5 | CLI replay of known and large interleaved PCAPs, input and output failures, and simulated capture interruption. |
| Validation | 5 | Exact filenames and payload comparisons, including duplicate packets and byte offsets. |
| Code documentation | 5 | Module docstrings and inline networking and error-handling comments. |
| User manual | 3 | Setup, commands, offline validation, live test suite, and demonstration. |
| Technical report | 2 | Background, architecture diagram, implementation, methodology, measurements, limitations, and conclusion. |
| Slides and visual aids | 5 | Presentation includes the design, pipeline, measured results, and live capture screenshots. |
| Live demo | 5 | Local client/server and demonstration commands are ready. Rehearse with capture privileges and assign every member a role. |
| **Total available** | **100** | Formal marks are assigned by the course evaluator. |

Use the [submission checklist](../TEAM.md#submission-checklist). Submit one
package for the group containing member names and university IDs,
source code, user manual, technical report, and presentation slides. The
assignment PDF lists November 30, 2025 as the due date even though the cover
identifies the term as Fall 2026–2027. Confirm the lab slot and submission date
with the course staff.
