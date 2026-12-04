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
  disabled promiscuous mode, and per-packet processing.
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

The pytest suite passed 11 tests on Python 3.12.3 with Scapy 2.8.0.
It covers reassembly, malformed and truncated inputs, bidirectional IPv4 and
IPv6, tuple reuse, capture initialization, output naming, inspection and
overwrite protection. The CLI integration test generates a deterministic
PCAP and compares the two output filenames and the bytes and offsets in every
direction against explicit expected values.

Scapy selected its libpcap listener in the development environment. The
included client and server exchanged the expected request and reply over
localhost. Opening the live listener on `lo` returned a permission error,
and noninteractive sudo required a password. Live capture through to a saved
file remains unverified in this environment. No screenshots of a successful
live capture were produced.

## Limitations

The program keeps observed payload ranges in memory until finalization or tuple
reuse and is intended for short, controlled captures. It skips IP fragments and
IPv6 extension-header chains. TCP checksums are outside the validation scope,
and encrypted application bytes remain encrypted. Some sessions in a partial
capture cannot be separated reliably if their handshakes were missed. Missing
bytes are represented by gaps between recorded ranges. A second output with
an identical timestamp and endpoint name produces a collision error. Output
filenames containing IPv6 colons require a filesystem that supports them.
