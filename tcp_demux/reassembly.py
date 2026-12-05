"""Place TCP payload bytes in their direction's sequence space."""

from dataclasses import dataclass, field

SEQUENCE_MODULUS = 1 << 32


@dataclass
class Stream:
    origin: int | None = None
    reference: int = 0
    ranges: list[tuple[int, bytes]] = field(default_factory=list)
    conflicts: int = 0

    def add(self, sequence: int, payload: bytes, *, syn: bool = False) -> None:
        # SYN occupies one sequence number before any payload.
        if syn:
            sequence = (sequence + 1) % SEQUENCE_MODULUS
        if self.origin is None:
            self.origin = sequence
        if not payload:
            return

        # TCP sequence numbers wrap after 2**32. Pick the offset closest
        # to the furthest byte position we have reached so far.
        observed_sequence = (self.origin + self.reference) % SEQUENCE_MODULUS
        distance = (sequence - observed_sequence) % SEQUENCE_MODULUS
        if distance >= SEQUENCE_MODULUS // 2:
            distance -= SEQUENCE_MODULUS
        segment_start = self.reference + distance
        segment_end = segment_start + len(payload)
        self.reference = max(self.reference, segment_end)

        next_unchecked = segment_start
        new_ranges = []
        for saved_start, saved_payload in self.ranges:
            saved_end = saved_start + len(saved_payload)
            if saved_end <= next_unchecked:
                continue
            if saved_start >= segment_end:
                break

            # Save the new bytes before this overlap.
            if next_unchecked < saved_start:
                gap_start = next_unchecked - segment_start
                gap_end = saved_start - segment_start
                new_ranges.append((next_unchecked, payload[gap_start:gap_end]))

            # Retransmissions may repeat bytes. Keep the first version.
            overlap_start = max(next_unchecked, saved_start)
            overlap_end = min(segment_end, saved_end)
            incoming_bytes = payload[
                overlap_start - segment_start:overlap_end - segment_start
            ]
            saved_bytes = saved_payload[
                overlap_start - saved_start:overlap_end - saved_start
            ]
            if incoming_bytes != saved_bytes:
                self.conflicts += 1
            next_unchecked = overlap_end

        if next_unchecked < segment_end:
            tail_start = next_unchecked - segment_start
            new_ranges.append((next_unchecked, payload[tail_start:]))

        if new_ranges:
            self.ranges.extend(new_ranges)
            self.ranges.sort(key=lambda item: item[0])

    def contiguous_ranges(self):
        """Yield adjacent segments as one range, preserving gaps."""
        start = None
        data = bytearray()
        for offset, payload in self.ranges:
            if start is None or offset != start + len(data):
                if start is not None:
                    yield start, bytes(data)
                start = offset
                data.clear()
            data.extend(payload)
        if start is not None:
            yield start, bytes(data)
