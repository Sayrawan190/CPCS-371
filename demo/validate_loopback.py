"""Generate and validate repeatable IPv4 TCP tests on 127.0.0.1."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
import csv
import json
from pathlib import Path
import re
import resource
import select
import signal
import socket
from socketserver import BaseRequestHandler, ThreadingTCPServer
import subprocess
import sys
from threading import Barrier, Thread
from time import perf_counter, sleep


HOST = "127.0.0.1"
SCENARIOS = {
    "single": (1, 1, 1024, False),
    "five": (5, 1, 10 * 1024, False),
    "ten": (10, 1, 100 * 1024, False),
    "concurrent": (10, 1, 100 * 1024, True),
    "multi-port": (10, 2, 10 * 1024, False),
}
FILENAME = re.compile(r"\[\d{8}T\d{6}\.\d{6}Z\](127\.0\.0\.1\.\d+)-(127\.0\.0\.1\.\d+)")


def payload(direction, identifier, size):
    marker = f"{direction}:{identifier}:".encode()
    return (marker * ((size + len(marker) - 1) // len(marker)))[:size]


def receive_all(connection):
    data = bytearray()
    while chunk := connection.recv(65536):
        data.extend(chunk)
    return bytes(data)


def send_payload(connection, data):
    # Pace large transfers so the loopback burst does not dominate this test.
    # Separate client threads still keep the concurrent connections open together.
    if len(data) < 100 * 1024:
        connection.sendall(data)
        return
    chunk_size = 8 * 1024
    for offset in range(0, len(data), chunk_size):
        connection.sendall(data[offset:offset + chunk_size])
        if offset + chunk_size < len(data):
            sleep(0.02)


class TestServerHandler(BaseRequestHandler):
    def handle(self):
        self.request.settimeout(10)
        request = receive_all(self.request)
        _, identifier, _ = request.split(b":", 2)
        identifier = identifier.decode("ascii")
        if request != payload("request", identifier, len(request)):
            raise ValueError(f"Server received unexpected bytes for {identifier}")
        send_payload(self.request, payload("reply", identifier, len(request)))


@contextmanager
def local_server():
    with ThreadingTCPServer((HOST, 0), TestServerHandler) as server:
        worker = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05})
        worker.start()
        try:
            yield server.server_address[1]
        finally:
            server.shutdown()
            worker.join()


def exchange(port, identifier, size, barrier):
    request = payload("request", identifier, size)
    expected_reply = payload("reply", identifier, size)
    with socket.create_connection((HOST, port), timeout=10) as client:
        client_port = client.getsockname()[1]
        if barrier is not None:
            barrier.wait(timeout=10)
        send_payload(client, request)
        client.shutdown(socket.SHUT_WR)
        if receive_all(client) != expected_reply:
            raise ValueError(f"Client received unexpected bytes for {identifier}")
    return (f"{HOST}.{client_port}", f"{HOST}.{port}"), (request, expected_reply)


def generate(name, count, ports, size, concurrent):
    if concurrent:
        barrier = Barrier(count)
        with ThreadPoolExecutor(max_workers=count) as pool:
            futures = [
                pool.submit(exchange, ports[index % len(ports)], f"{name}-{index}", size, barrier)
                for index in range(count)
            ]
            return dict(future.result() for future in futures)

    return dict(
        exchange(ports[index % len(ports)], f"{name}-{index}", size, None)
        for index in range(count)
    )


def validate(files, expected):
    checks = []
    seen = set()
    total_bytes = 0
    for path in sorted(files):
        match = FILENAME.fullmatch(path.name)
        endpoints = match.groups() if match else None
        expected_streams = expected.get(endpoints)
        record = json.loads(path.read_text())
        streams = record["streams"]
        actual_sizes = [
            sum(len(bytes.fromhex(entry["data_hex"])) for entry in stream["ranges"])
            for stream in streams
        ]
        total_bytes += sum(actual_sizes)
        valid = (
            expected_streams is not None and endpoints not in seen
            and endpoints == (record["source"], record["destination"])
            and [stream["direction"] for stream in streams] == ["forward", "reverse"]
            and all(
                stream["conflicts"] == 0
                and stream["ranges"] == [{"offset": 0, "data_hex": data.hex()}]
                for stream, data in zip(streams, expected_streams)
            )
        )
        seen.add(endpoints)
        checks.append({
            "file": path.name, "actual_bytes_by_direction": actual_sizes,
            "expected_bytes_by_direction": (
                list(map(len, expected_streams)) if expected_streams else None
            ),
            "matches": valid,
        })
    missing = sorted(set(expected) - seen)
    return checks, missing, total_bytes


def capture_process(directory, ports):
    port_filter = " or ".join(f"port {port}" for port in ports)
    return subprocess.Popen(
        [sys.executable, "-m", "tcp_demux", "live", "--interface", "lo",
         "--filter", f"host {HOST} and ({port_filter})", "--output", str(directory)],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )


def packet_count(log, label):
    match = re.search(rf"^{label}: (\d+)$", log, re.MULTILINE)
    return int(match[1]) if match else None


def run_scenario(name, directory, traffic_only):
    count, port_count, size, concurrent = SCENARIOS[name]
    directory.mkdir()
    started = perf_counter()
    expected = {}
    log = ""
    capture_cpu = None
    status = "traffic_only" if traffic_only else "capture_unavailable"
    with ExitStack() as stack:
        ports = [stack.enter_context(local_server()) for _ in range(port_count)]
        if traffic_only:
            expected = generate(name, count, ports, size, concurrent)
        else:
            before = resource.getrusage(resource.RUSAGE_CHILDREN)
            with capture_process(directory / "output", ports) as process:
                try:
                    ready = select.select([process.stdout], [], [], 10)[0]
                    if ready:
                        log = process.stdout.readline()
                    if log.startswith("Listening on"):
                        status = "capture_failed"
                        expected = generate(name, count, ports, size, concurrent)
                        sleep(0.5)  # Let libpcap deliver the last buffered frames.
                        process.send_signal(signal.SIGINT)
                    elif process.poll() is None:
                        # Allow a startup failure to print its full diagnostic.
                        try:
                            process.wait(timeout=1)
                        except subprocess.TimeoutExpired:
                            process.terminate()
                    log += process.communicate(timeout=10)[0]
                    if status == "capture_failed" and process.returncode == 0:
                        status = "captured"
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.wait()
            if expected:
                after = resource.getrusage(resource.RUSAGE_CHILDREN)
                capture_cpu = (
                    after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime
                )

    checks = []
    missing = []
    captured_bytes = None
    output_files = None
    captured_connections = None
    success_rate = None
    if status in {"captured", "capture_failed"}:
        files = list((directory / "output").glob("*"))
        output_files = len(files)
        checks, missing, captured_bytes = validate(files, expected)
        captured_connections = len(expected) - len(missing)
        matched = sum(check["matches"] for check in checks)
        success_rate = round(100 * matched / count, 2)
        if status == "captured":
            status = "passed" if matched == count == output_files else "validation_failed"

    summary = {
        "scenario": name, "status": status, "planned_connections": count,
        "generated_connections": len(expected), "server_ports": port_count,
        "bytes_per_direction": size, "expected_payload_bytes": count * size * 2,
        "generated_payload_bytes": len(expected) * size * 2,
        "captured_connections": captured_connections,
        "captured_packets": packet_count(log, "Captured packets"),
        "skipped_packets": packet_count(log, "Skipped packets"),
        "captured_payload_bytes": captured_bytes, "output_files": output_files,
        "payload_validation_percent": success_rate,
        "wall_seconds": round(perf_counter() - started, 4),
        "capture_cpu_seconds": round(capture_cpu, 4) if capture_cpu is not None else None,
    }
    if log:
        (directory / "capture.log").write_text(log, encoding="utf-8")
    (directory / "validation.json").write_text(json.dumps({
        "summary": summary, "file_checks": checks, "missing_connections": missing,
    }, indent=2) + "\n", encoding="utf-8")
    return summary


def write_markdown(directory):
    """Render a measured CSV, including incomplete runs, as a Markdown table."""
    with (directory / "measurements.csv").open(newline="", encoding="utf-8") as source:
        rows = list(csv.reader(source))
    headings, *measurements = rows
    with (directory / "measurements.md").open("w", encoding="utf-8") as output:
        output.write("# Loopback validation measurements\n\n")
        output.write("A dash indicates an unavailable measurement. Wall time includes setup and shutdown.\n\n")
        output.write("| " + " | ".join(name.replace("_", " ") for name in headings) + " |\n")
        output.write("| " + " | ".join("---" for _ in headings) + " |\n")
        for row in measurements:
            output.write("| " + " | ".join(value or "—" for value in row) + " |\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True, help="New results directory.")
    parser.add_argument("--scenario", choices=SCENARIOS, action="append")
    parser.add_argument("--traffic-only", action="store_true", help="Verify socket exchanges without capture.")
    parser.add_argument("--summarize", action="store_true", help="Export Markdown from an existing results CSV.")
    args = parser.parse_args()
    if args.summarize:
        write_markdown(args.results)
        return 0
    args.results.mkdir(parents=True)
    with (args.results / "measurements.csv").open("w", newline="", encoding="utf-8") as output:
        writer = None
        failed = False
        for name in args.scenario or SCENARIOS:
            row = run_scenario(name, args.results / name, args.traffic_only)
            if writer is None:
                writer = csv.DictWriter(output, fieldnames=row)
                writer.writeheader()
            writer.writerow(row)
            output.flush()
            print(f"{name}: {row['status']} ({row['generated_connections']} connections)")
            failed |= row["status"] not in {"passed", "traffic_only"}
    write_markdown(args.results)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
