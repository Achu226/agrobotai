"""Announces the server on every Wi-Fi/LAN this computer is on, so the phone app finds it on any network.

Every few seconds a small UDP broadcast goes out of each local IPv4 address to port BEACON_PORT.
The phone listens there, reads the sender's address and confirms it with GET /health over TCP.
Outgoing broadcasts are allowed by Windows Firewall, so no extra firewall rule is needed, and it
works on large networks (college/office /16 or /22) where scanning 254 addresses would miss.
Switched on by AGROBOT_BEACON=1 (start.bat via app.py --lan, and the Pi's edge/start.sh).
"""

import json
import logging
import os
import socket
import threading
import time

BEACON_PORT = 8765
SERVICE = "AGROBOTAI inference server"  # same value as GET /health "service"
log = logging.getLogger(__name__)


def payload(port: int) -> bytes:
    return json.dumps({"service": SERVICE, "port": port}).encode()


def parse(data: bytes) -> int | None:
    """Server port from a beacon, or None when the datagram is not an AGROBOTAI beacon."""
    try:
        msg = json.loads(data.decode())
        port = int(msg["port"])
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        return None
    return port if msg.get("service") == SERVICE and 0 < port < 65536 else None


def local_ipv4s() -> list[str]:
    """IPv4 addresses of this computer, loopback and link-local excluded. Re-read each round: Wi-Fi changes."""
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    try:  # the address used for the default route (covers hosts whose name resolves only to 127.0.1.1)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ips.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith(("127.", "169.254.")))


def send_once(port: int) -> int:
    """One broadcast from each local address; returns how many were sent."""
    sent = 0
    for ip in local_ipv4s():
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                s.bind((ip, 0))  # binding to the address picks that network's interface
                s.sendto(payload(port), ("255.255.255.255", BEACON_PORT))
                sent += 1
        except OSError:
            continue  # interface went away (Wi-Fi switched) - next round re-reads the list
    return sent


def _loop(port: int, every: float) -> None:
    while True:
        send_once(port)
        time.sleep(every)


def start(port: int | None = None, every: float = 2.0) -> bool:
    if os.getenv("AGROBOT_BEACON") != "1":
        return False
    port = port or int(os.getenv("AGROBOT_PORT", "8000"))
    threading.Thread(
        target=_loop, args=(port, every), daemon=True, name="lan-beacon"
    ).start()
    log.info(
        "LAN beacon on: announcing port %s to UDP %s every %ss",
        port,
        BEACON_PORT,
        every,
    )
    return True


if (
    __name__ == "__main__"
):  # self-check: a beacon this machine sends is received on the beacon port
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    rx.bind(("", BEACON_PORT))
    rx.settimeout(3)
    assert (
        parse(payload(8000)) == 8000
        and parse(b"hello") is None
        and parse(b'{"service":"x","port":1}') is None
    )
    print("addresses:", local_ipv4s(), "sent:", send_once(8000))
    data, addr = rx.recvfrom(512)
    print("received", parse(data), "from", addr[0])
