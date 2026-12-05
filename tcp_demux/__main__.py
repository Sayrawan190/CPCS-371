"""Command-line entry points for capture, replay, and inspection."""

import argparse
from pathlib import Path
import sys

from .storage import inspect_connection, save_connection


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Group TCP payloads by connection.")
    commands = parser.add_subparsers(dest="command", required=True)
    live = commands.add_parser("live", help="Capture authorized TCP test traffic.")
    live.add_argument("--interface", required=True)
    live.add_argument("--filter", required=True, help="BPF restriction for the test traffic.")
    replay = commands.add_parser("replay", help="Process a known capture file.")
    replay.add_argument("capture", type=Path)
    for command in (live, replay):
        command.add_argument("--output", required=True, type=Path)
    inspect = commands.add_parser("inspect", help="Display a saved connection.")
    inspect.add_argument("file", type=Path)
    args = parser.parse_args(argv)

    try:
        if args.command == "inspect":
            inspect_connection(args.file)
            return 0
        return run_capture(args)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


def run_capture(args) -> int:
    from scapy.error import Scapy_Exception

    from .capture import capture_live, replay_capture
    from .demultiplexer import Demultiplexer

    args.output.mkdir(parents=True, exist_ok=True)

    def save(connection):
        path = save_connection(args.output, connection)
        print(f"Wrote {path}")

    demultiplexer = Demultiplexer(save)
    packet_count = 0

    def handle(packet):
        nonlocal packet_count
        packet_count += 1
        demultiplexer.handle(packet)

    try:
        if args.command == "live":
            capture_live(args.interface, f"tcp and ({args.filter})", handle)
        else:
            replay_capture(args.capture, handle)
    except KeyboardInterrupt:
        print("\nCapture stopped.")
    except Scapy_Exception as error:
        raise RuntimeError(str(error)) from error
    demultiplexer.finish()
    print(f"Captured packets: {packet_count}")
    print(f"Skipped packets: {demultiplexer.skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
