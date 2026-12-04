"""Send one local test request and display the reply."""

import socket


def main():
    with socket.create_connection(("127.0.0.1", 18080), timeout=5) as connection:
        connection.sendall(b"client request\n")
        with connection.makefile("rb") as incoming:
            print(f"Received: {incoming.readline(1024)!r}")


if __name__ == "__main__":
    main()
