"""Receive one local test request and send a known reply."""

import socket

ADDRESS = ("127.0.0.1", 18080)


def main():
    with socket.socket() as listener:
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind(ADDRESS)
        listener.listen(1)
        print(f"Test server listening on {ADDRESS[0]}:{ADDRESS[1]}", flush=True)
        connection, _ = listener.accept()
        with connection, connection.makefile("rb") as incoming:
            print(f"Received: {incoming.readline(1024)!r}")
            connection.sendall(b"server reply\n")


if __name__ == "__main__":
    main()
