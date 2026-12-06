# TCP/IP Packet Demultiplexer 1.0

**Course** · CPCS-371 — Computer Networks
**University** · King Abdulaziz University (KAU)
**Faculty** · Faculty of Computing and Information Technology (FCIT)

## Team members

| Member | Arabic name | Student ID | Assigned role |
|---|---|---|---|
| Ahmed Alfaqih | أحمد الفقيه | 2436311 | Packet Capture & System Architecture |
| Abdullah Alserwan | عبدالله السيروان | 2436114 | Team Leader — Demultiplexing, TCP Reassembly & Data Storage |
| Mohammed Alhusaini | محمد الحسيني | 2435456 | Testing, Validation & Performance Evaluation |

These assignments describe technical ownership and presentation responsibilities.
The team shares one computer and development environment.

## Responsibility distribution

### Ahmed Alfaqih

- System architecture and component interaction.
- Network interface selection and packet capture using Scapy and libpcap.
- Capture initialization, BPF filtering, and live capture operation.
- Capture configuration and related error handling.

### Abdullah Alserwan — Team Leader

- Technical coordination and project integration.
- TCP/IP packet parsing, connection identification by 4-tuple, demultiplexing, and bidirectional handling.
- TCP stream reassembly, sequence number management and wraparound, and out-of-order segments.
- Duplicate packets and retransmissions, overlapping segments, conflicts, and missing data ranges.
- TCP connection reuse, per-connection storage, output filename formatting, and captured data inspection.

### Mohammed Alhusaini

- Unit, integration, and live loopback testing.
- Multiple and concurrent connections, multiple server ports, and payload validation.
- Performance measurements, experimental results analysis, and CSV and Markdown testing evidence.

### Shared responsibilities

All three members share preparation of the technical report, user manual, and
presentation, as well as the live demonstration, final review, and submission.

## Recommended presentation and live demonstration roles

| Member | Presentation | Live demonstration |
|---|---|---|
| Ahmed Alfaqih | Explain the architecture, network interface selection, libpcap, and the BPF filter. | Start capture on `lo`, explain the filter, and show the packet counters when capture ends. |
| Abdullah Alserwan | Explain the 4-tuple, bidirectional demultiplexing, reassembly, and file format. | Coordinate the demo, show the saved filename, and inspect both payload directions. |
| Mohammed Alhusaini | Explain automated testing, the five loopback scenarios, and the performance results. | Run the controlled server/client exchange and present the byte comparisons and CSV results. |

## Submission checklist

- [x] Include the official names, student IDs, and assigned roles.
- [x] Include the source code, user manual, technical report draft, and presentation.
- [x] Include the capture and validation screenshots and final testing evidence.
- [ ] Confirm the submission deadline and lab presentation slot with course staff.
- [ ] Rehearse the live demonstration with all three members participating on the shared computer.
- [ ] Review the final files and submit one package for the group.
