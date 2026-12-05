# Testing and Validation Results

The final automated suite reported **17 passed in 5.37 s**. The team
reported that the initial live capture produced the correct bidirectional
payload. This evidence does not include a packet count or benchmark for that
earlier session.

## First expanded live capture

The group's privileged run passed three of the five scenarios. See the
[initial live evidence](initial-live/README.md), its [CSV](initial-live/measurements.csv),
and its [Markdown table](initial-live/measurements.md). The two 100 KiB
scenarios need a privileged rerun with the paced generator.

## Earlier recorded experiments

| Experiment | Connections generated | Stored | Expected / captured bytes | Validation | Wall time |
|---|---:|---:|---:|---:|---|---:|
| Known PCAP replay | 2 fixture connections | 2 | 17 / 17 | 100% file matches | 1.56 s |
| Single, 1 KiB per direction | 1 | — | 2,048 / — | Socket bytes matched | 0.0527 s |
| Five sequential, 10 KiB per direction | 5 | — | 102,400 / — | Socket bytes matched | 0.0533 s |
| Ten sequential, 100 KiB per direction | 10 | — | 2,048,000 / — | Socket bytes matched | 0.0589 s |
| Ten concurrent, 100 KiB per direction | 10 | — | 2,048,000 / — | Socket bytes matched | 0.0617 s |
| Ten sequential across two ports, 10 KiB per direction | 10 | — | 204,800 / — | Socket bytes matched | 0.0540 s |

The PCAP replay delivered 10 packets, skipped one, wrote two files, used
0.37 s user CPU plus 0.07 s system CPU, and peaked at 71,716 KiB RSS. Timing
includes process startup and file output. Socket timings include server
setup and shutdown. These are single observations for the recorded runs.

All five earlier unprivileged capture attempts stopped at the libpcap permission check
before any client connected. Noninteractive sudo required a password.
Socket-only rows are from five separate successful runs. Blank CSV cells
indicate unavailable capture metrics. A recorded generated count of zero
in the blocked capture attempts means the generator did not start there.

- [Automated test output](offline/pytest.txt)
- [Known-PCAP replay log](offline/replay.log)
- [Expected versus actual known-PCAP output](offline/validation.json)
- [Measured PCAP results CSV](offline/measurements.csv)
- [Representative demultiplexed files](offline/representative/)
- [Socket-only results CSV](traffic-only/measurements.csv)
- [Expanded capture attempts CSV](live-attempt/measurements.csv)
- [Representative capture failure](live-attempt/single/capture.log)

## Reproduction

Run from the project root in Ubuntu. Each command uses a new evidence
directory. The offline command also records GNU time metrics and the exact
expected versus actual byte ranges for the known capture.

```bash
bash results/reproduce_offline.sh results/local-offline
.venv/bin/python demo/validate_loopback.py --traffic-only --results results/local-traffic
.venv/bin/python demo/validate_loopback.py --results results/local-unprivileged
sudo .venv/bin/python demo/validate_loopback.py --results "results/local-live-$(date +%Y%m%d-%H%M%S)"
```

The unprivileged command reproduces the permission outcome on systems that
restrict packet capture and exits with status 1 in that case. The sudo command
runs all five scenarios with the approved local privilege and writes both
`measurements.csv` and `measurements.md` to the new directory. A passing live row
requires one correctly named file per connection and an exact byte match with
no gaps, extra bytes, or conflicts in either direction. The known captures
separately verify deduplication using deliberately repeated segments.

## Screenshot checklist

- [ ] Final pytest command and passing summary.
- [ ] Live capture command with `lo`, the BPF filter, and the listening message.
- [ ] Local server and client terminals showing the known request and reply.
- [ ] Capture shutdown, packet totals, and the emitted filename.
- [ ] Inspector output displaying the actual bytes in both directions.
- [ ] Expanded live measurements CSV after a privileged run, with file counts
  and payload validation visible.
- [ ] Known-PCAP replay and expected-versus-actual output, labelled offline.

Use the [user manual](../docs/user-manual.md) for the live demonstration commands.
