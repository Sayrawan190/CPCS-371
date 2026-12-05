"""Store one UTF-8 JSON document per connection, with lossless hex payloads."""

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path


def save_connection(directory: Path, connection) -> Path:
    stamp = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(
        microseconds=connection.timestamp_us
    )
    timestamp = stamp.strftime("%Y%m%dT%H%M%S.%fZ")
    source = str(connection.source)
    destination = str(connection.destination)
    record = {"source": source, "destination": destination, "streams": []}
    for direction, stream in zip(("forward", "reverse"), connection.streams):
        ranges = []
        for offset, payload in stream.contiguous_ranges():
            ranges.append({"offset": offset, "data_hex": payload.hex()})

        stream_record = {
            "direction": direction,
            "conflicts": stream.conflicts,
            "ranges": ranges,
        }
        record["streams"].append(stream_record)
    # Exclusive creation protects existing output, including from another run.
    path = directory / f"[{timestamp}]{source}-{destination}"
    try:
        output = path.open("x", encoding="utf-8")
    except FileExistsError as error:
        raise FileExistsError(f"Output already exists: {path}") from error
    try:
        with output:
            json.dump(record, output, indent=2)
            output.write("\n")
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return path


def inspect_connection(path: Path) -> None:
    with path.open(encoding="utf-8") as source:
        record = json.load(source)
    for stream in record["streams"]:
        sender = record["source"]
        receiver = record["destination"]
        if stream["direction"] != "forward":
            sender, receiver = receiver, sender
        print(f"{sender} -> {receiver} (conflicts: {stream['conflicts']})")
        if not stream["ranges"]:
            print("  No captured payload")
        for entry in stream["ranges"]:
            data = bytes.fromhex(entry["data_hex"])
            print(f"  offset {entry['offset']:+d}, {len(data)} bytes: {data!r}")
