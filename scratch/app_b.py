#!/usr/bin/env python3

import socket


LOCAL_IP = "10.10.2.1"
PORT = 6000


def main():

    server = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server.bind((LOCAL_IP, PORT))
    server.listen(1)

    print(f"[B] listening on {LOCAL_IP}:{PORT}")

    conn, addr = server.accept()

    print(f"[B] connection from {addr}")

    while True:

        data = conn.recv(4096)

        if not data:
            break

        print(
            f"[B] received: {data.decode().rstrip()}"
        )

        response = (
            b"ACK from application B\n"
        )

        conn.sendall(response)

    conn.close()
    server.close()

    print("[B] done")


if __name__ == "__main__":
    main()