"""Pi -> microcontroller text frames: $body*CRC8\\n
 H,seq                         heartbeat
 V,seq,odo_capture,valid,d:conf%;...   one vision result (mm, integer)"""
def crc8(data: bytes) -> int:
    c = 0
    for b in data:
        c ^= b
        for _ in range(8):
            c = ((c << 1) ^ 0x07) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c

def encode(body: str) -> bytes:
    return f"${body}*{crc8(body.encode()):02X}\n".encode()

def decode(line: bytes):
    try:
        t = line.decode("ascii").strip()
        if not t.startswith("$"):
            return None
        body, c = t[1:].rsplit("*", 1)
        return body if int(c, 16) == crc8(body.encode()) else None
    except (UnicodeDecodeError, ValueError):
        return None
