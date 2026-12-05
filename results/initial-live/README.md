# Initial expanded live capture

This CSV was copied from the group's local live run. Three scenarios passed.
The sequential and concurrent 100 KiB scenarios stored ten files each, but
only six and one files, respectively, matched the exact expected payloads
and endpoints. In the sequential case one expected endpoint pair was
missing from the filenames. Zero skipped packets means that the application
did not reject a delivered packet. The run did not measure libpcap drops,
so the source of the missing bytes is unconfirmed.

The separate single-connection demonstration, reported by the group,
produced one file from 10 packets with zero skipped packets and zero
conflicts. Its expected payload was 15 bytes forward and 13 bytes reverse.
That demonstration is separate from the 1 KiB scenario in this CSV.

The current generator paces 100 KiB transfers in 8 KiB chunks with 20 ms
between chunks. It still opens all ten sockets together in the concurrent
scenario. Compare the new results with this preserved baseline.
