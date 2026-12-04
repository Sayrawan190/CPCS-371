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
        sequence = (sequence + syn) % SEQUENCE_MODULUS
        if self.origin is None:
            self.origin = sequence
        if not payload:
            return

        # Choose the sequence-space position nearest the current high-water mark.
        half = SEQUENCE_MODULUS // 2
        delta = (sequence - self.origin - self.reference + half) % SEQUENCE_MODULUS - half
        start = self.reference + delta
        end = start + len(payload)
        self.reference = max(self.reference, end)

        cursor = start
        additions = []
        for offset, existing in self.ranges:
            existing_end = offset + len(existing)
            if existing_end <= cursor:
                continue
            if offset >= end:
                break
            if cursor < offset:
                additions.append((cursor, payload[cursor - start:offset - start]))
            overlap_start = max(cursor, offset)
            overlap_end = min(end, existing_end)
            if payload[overlap_start - start:overlap_end - start] != existing[
                overlap_start - offset:overlap_end - offset
            ]:
                self.conflicts += 1
            cursor = overlap_end
        if cursor < end:
            additions.append((cursor, payload[cursor - start:]))
        if additions:
            self.ranges.extend(additions)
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
