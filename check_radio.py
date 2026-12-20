"""Read-only Spinel/HDLC smoke test. Stop OTBR before running."""
import sys
import time

import serial


def fcs(data):
    value = 0xffff
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0x8408 if value & 1 else 0)
    return value ^ 0xffff


def frame(data):
    result = bytearray([0x7e])
    for byte in data + fcs(data).to_bytes(2, "little"):
        if byte in (0x7e, 0x7d, 0x11, 0x13, 0xf8):
            result.append(0x7d)
            byte ^= 0x20
        result.append(byte)
    result.append(0x7e)
    return result


def get(port, tid, prop):
    header = bytes([0x80 | tid])
    port.write(frame(header + b"\x02" + prop))  # PROP_VALUE_GET
    expected = header + b"\x06" + prop  # PROP_VALUE_IS
    end = time.monotonic() + 3
    buf = bytearray()
    escaped = False
    while time.monotonic() < end:
        raw = port.read()
        if not raw:
            continue
        if raw == b"\x7e":
            if buf.startswith(expected) and buf[-2:] == fcs(buf[:-2]).to_bytes(2, "little"):
                return bytes(buf[len(expected):-2])
            buf.clear()
            escaped = False
        elif raw == b"\x7d":
            escaped = True
        else:
            buf.append(raw[0] ^ (0x20 if escaped else 0))
            escaped = False
    raise TimeoutError(f"No valid Spinel reply for property {prop.hex()}")


if __name__ == "__main__":
    with serial.Serial(sys.argv[1], 460800, timeout=0.2, exclusive=True) as port:
        port.reset_input_buffer()
        print("Spinel:", *get(port, 1, b"\x01"))
        print("Firmware:", get(port, 2, b"\x02").rstrip(b"\0").decode())
        print("EUI-64:", get(port, 3, b"\x08").hex(":"))
        print("RCP API:", *get(port, 4, b"\xb0\x01"))
        print("Supported channels:", *get(port, 5, b"\x22"))
