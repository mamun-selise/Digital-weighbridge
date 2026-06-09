"""Serial scale reader for weighbridge machines."""

from __future__ import annotations

import re
import time
from typing import Any

try:
    import serial
    from serial.tools import list_ports
except ModuleNotFoundError:
    serial = None  # type: ignore[assignment]
    list_ports = None  # type: ignore[assignment]

WEIGHT_PATTERNS = (
    re.compile(r"[-+]?\d+(?:\.\d+)?\s*(?:kg|kgs|lb|lbs)?", re.IGNORECASE),
    re.compile(r"(?:ST|GS|NT|WT)[,\s]+[-+]?\d+(?:\.\d+)?", re.IGNORECASE),
    re.compile(r"[-+]?\d+(?:\.\d+)?"),
)

POLL_COMMANDS = (b"\r", b"\x05", b"W\r\n", b"P\r\n")


def list_available_ports() -> list[str]:
    """Return available serial port names on this computer."""
    if list_ports is None:
        return []

    return [port.device for port in list_ports.comports()]


def _get_parity(parity: str) -> str:
    if serial is None:
        return "N"

    mapping = {
        "None": serial.PARITY_NONE,
        "Even": serial.PARITY_EVEN,
        "Odd": serial.PARITY_ODD,
        "Mark": serial.PARITY_MARK,
        "Space": serial.PARITY_SPACE,
    }
    return mapping.get(parity, serial.PARITY_NONE)


def _get_stop_bits(stop_bits: str) -> float:
    if serial is None:
        return 1

    mapping = {
        "1": serial.STOPBITS_ONE,
        "1.5": serial.STOPBITS_ONE_POINT_FIVE,
        "2": serial.STOPBITS_TWO,
    }
    return mapping.get(stop_bits, serial.STOPBITS_ONE)


def _parse_weight(text: str) -> float | None:
    cleaned = text.strip()
    if not cleaned:
        return None

    for pattern in WEIGHT_PATTERNS:
        match = pattern.search(cleaned)
        if not match:
            continue

        number_match = re.search(r"[-+]?\d+(?:\.\d+)?", match.group(0))
        if number_match:
            return abs(float(number_match.group(0)))

    return None


def _collect_serial_data(connection: serial.Serial, timeout: float) -> list[str]:
    chunks: list[str] = []
    deadline = time.time() + timeout

    while time.time() < deadline:
        waiting = connection.in_waiting
        if waiting:
            raw = connection.read(waiting)
            if raw:
                chunks.append(raw.decode(errors="ignore"))

        line = connection.readline().decode(errors="ignore")
        if line:
            chunks.append(line)

        if chunks:
            break

        time.sleep(0.05)

    if not chunks:
        for command in POLL_COMMANDS:
            connection.reset_input_buffer()
            connection.write(command)
            connection.flush()
            time.sleep(0.2)

            waiting = connection.in_waiting
            if waiting:
                chunks.append(connection.read(waiting).decode(errors="ignore"))

            line = connection.readline().decode(errors="ignore")
            if line:
                chunks.append(line)

            if chunks:
                break

    return chunks


def read_weight_from_scale(
    port: str,
    baud_rate: int | str = 9600,
    stop_bits: str = "1",
    parity: str = "None",
    timeout: float = 3.0,
) -> float:
    """Read a weight value from a serial weighbridge scale."""
    if serial is None:
        raise RuntimeError("pyserial is not installed. Run: pip install pyserial")

    port = port.strip()
    if not port:
        raise ValueError("Connection port is not configured.")

    available_ports = list_available_ports()
    if available_ports and port not in available_ports:
        ports_text = ", ".join(available_ports)
        raise ValueError(f"Port {port} not found. Available ports: {ports_text}")

    try:
        connection = serial.Serial(
            port=port,
            baudrate=int(baud_rate),
            bytesize=serial.EIGHTBITS,
            parity=_get_parity(parity),
            stopbits=_get_stop_bits(stop_bits),
            timeout=0.2,
        )
    except serial.SerialException as exc:
        raise ValueError(f"Could not open {port}: {exc}") from exc

    try:
        connection.reset_input_buffer()
        connection.reset_output_buffer()
        chunks = _collect_serial_data(connection, timeout)
    finally:
        connection.close()

    raw_text = "".join(chunks).strip()
    if not raw_text:
        raise ValueError(
            f"No data received from {port}. Check cable, baud rate ({baud_rate}), "
            f"stop bits ({stop_bits}), and parity ({parity})."
        )

    weight = _parse_weight(raw_text)
    if weight is None:
        raise ValueError(f"Could not parse weight from scale response: {raw_text!r}")

    return weight


def get_serial_settings(machine: dict[str, Any] | None) -> dict[str, Any]:
    """Return serial settings from a machine document or defaults."""
    if machine is None:
        return {
            "ConnectionPort": "",
            "BaudRate": 9600,
            "StopBits": "1",
            "Parity": "None",
        }

    return {
        "ConnectionPort": str(machine.get("ConnectionPort", "")).strip(),
        "BaudRate": machine.get("BaudRate", 9600),
        "StopBits": str(machine.get("StopBits", "1")),
        "Parity": str(machine.get("Parity", "None")),
    }
