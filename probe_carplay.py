#!/usr/bin/env python3
"""Read-only Pioneer hotspot TCP and CarPlay RTSP OPTIONS probe.

This script sends one ordinary RTSP OPTIONS request. It does not authenticate,
send SETUP, install files, or use the Pwnoneer exploit.
"""

import argparse
import ipaddress
import json
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


DEFAULT_PORTS = (7000, 5000, 38000, 38001, 42000, 43000, 60000)
OPTIONS = b"OPTIONS * RTSP/1.0\r\nCSeq: 1\r\nContent-Length: 0\r\n\r\n"
MAX_REPLY = 16384


def local_address(host: str) -> str:
    # UDP connect selects a route but sends no packet.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect((host, 9))
        return sock.getsockname()[0]


def run_optional(*command: str) -> str | None:
    try:
        result = subprocess.run(command, capture_output=True, text=True,
                                timeout=3, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def linux_connection(host: str, interface: str | None) -> dict:
    result = {"requested_interface": interface}
    route = run_optional("ip", "-j", "route", "get", host)
    if route:
        try:
            entry = json.loads(route)[0]
            result["route_interface"] = entry.get("dev")
            result["route_source"] = entry.get("prefsrc") or entry.get("src")
            result["route_gateway"] = entry.get("gateway")
        except (ValueError, IndexError, TypeError):
            result["route_parse_error"] = True
    if interface:
        link = run_optional("iw", "dev", interface, "link")
        if link:
            result["ssid"] = next((line.strip()[6:] for line in link.splitlines()
                                   if line.strip().startswith("SSID: ")), None)
        if result.get("route_interface") and result["route_interface"] != interface:
            raise ValueError(f"route uses {result['route_interface']}, not {interface}")
        if result.get("route_gateway"):
            raise ValueError("target route goes through a gateway, not directly to the receiver")
    return result


def parse_ports(value: str) -> list[int]:
    ports = []
    for part in value.split(","):
        port = int(part.strip())
        if not 1 <= port <= 65535:
            raise ValueError(f"invalid TCP port: {port}")
        if port not in ports:
            ports.append(port)
    if not ports:
        raise ValueError("at least one TCP port is required")
    return ports


def check_port(host: str, port: int, timeout: float) -> dict:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {"port": port, "state": "open"}
    except (OSError, TimeoutError) as exc:
        return {"port": port, "state": "not_open", "error": type(exc).__name__}


def options_reply(host: str, port: int, timeout: float) -> dict:
    result = {"port": port, "request": OPTIONS.decode("ascii")}
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            sock.settimeout(timeout)
            sock.sendall(OPTIONS)
            response = bytearray()
            while len(response) < MAX_REPLY:
                try:
                    part = sock.recv(min(1024, MAX_REPLY - len(response)))
                except socket.timeout:
                    result["read_timeout"] = True
                    break
                if not part:
                    break
                response.extend(part)
                if b"\r\n\r\n" in response:
                    break
        result["reply_bytes"] = len(response)
        result["reply_text"] = bytes(response).decode("latin-1")
        result["reply_truncated"] = len(response) >= MAX_REPLY
        if response.startswith(b"RTSP/"):
            result["looks_like_rtsp"] = True
    except (OSError, TimeoutError) as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="192.168.0.1",
                        help="receiver hotspot IP; default: 192.168.0.1")
    parser.add_argument("--interface", help="Linux Wi-Fi interface, e.g. wld0")
    parser.add_argument("--ports", default=",".join(map(str, DEFAULT_PORTS)),
                        help="comma-separated TCP ports for connect checks")
    parser.add_argument("--rtsp-port", type=int, default=7000,
                        help="port to receive one normal RTSP OPTIONS request")
    parser.add_argument("--timeout", type=float, default=2.0)
    parser.add_argument("--output", type=Path,
                        help="JSON output path; default: timestamped file in current directory")
    args = parser.parse_args()
    address = ipaddress.ip_address(args.host)
    if (not isinstance(address, ipaddress.IPv4Address) or not address.is_private
            or address.is_loopback or address.is_link_local):
        parser.error("--host must be a private IPv4 address")
    if not 1 <= args.rtsp_port <= 65535:
        parser.error("--rtsp-port must be 1..65535")
    if not 0.2 <= args.timeout <= 10:
        parser.error("--timeout must be 0.2..10 seconds")
    ports = parse_ports(args.ports)
    if args.rtsp_port not in ports:
        ports.append(args.rtsp_port)

    now = datetime.now(timezone.utc)
    output = args.output or Path(f"carplay-probe-{now:%Y%m%dT%H%M%SZ}.json")
    report = {
        "probe": "read-only TCP connect and one normal RTSP OPTIONS",
        "timestamp_utc": now.isoformat(),
        "host": args.host,
        "local_address": local_address(args.host),
        "connection": linux_connection(args.host, args.interface),
        "tcp_ports": [],
    }
    for port in ports:
        item = check_port(args.host, port, args.timeout)
        report["tcp_ports"].append(item)
        print(f"TCP {port}: {item['state']}")
    report["rtsp_options"] = options_reply(args.host, args.rtsp_port, args.timeout)
    summary = report["rtsp_options"].get("reply_text", "").splitlines()
    print(f"RTSP OPTIONS on {args.rtsp_port}: "
          f"{summary[0] if summary else report['rtsp_options'].get('error', 'no reply')}")
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"Saved {output.resolve()}")
    print("Review the JSON before sharing: the response could contain device identifiers.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print(f"Probe stopped: {exc}", file=sys.stderr)
        sys.exit(1)
