#!/usr/bin/env python3

import socket
import time


LOCAL_IP = "10.10.1.1"
REMOTE_IP = "10.10.2.1"
PORT = 6000


def main():

    sock = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    #
    # Force this application to originate traffic from
    # the TAP A address.
    #
    sock.bind((LOCAL_IP, 0))

    print(f"[A] Connecting from {LOCAL_IP} to {REMOTE_IP}:{PORT}")

    while True:
        try:
            sock.connect((REMOTE_IP, PORT))
            break
        except ConnectionRefusedError:
            print("[A] Server not ready; retrying...")
            time.sleep(0.5)

    print("[A] Connected")

    for i in range(10):

        message = f"hello from application A #{i}\n".encode()

        print(f"[A] sending: {message.decode().strip()}")

        sock.sendall(message)

        response = sock.recv(4096)

        if not response:
            print("[A] peer closed connection")
            break

        print(
            f"[A] received: {response.decode().rstrip()}"
        )

        time.sleep(1)

    sock.close()

    print("[A] done")


if __name__ == "__main__":
    main()