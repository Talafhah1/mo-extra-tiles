"""Minimal Red Alert 2 / Yuri's Revenge .MIX reader and writer (standard library only)."""
import base64
import mmap
import os
import struct
import zlib

_PUBKEY = "AihRvNoIbTn85FZRYNZRcT+i6KpU+maCsEqr3Q5q+LDB5tH7Tz2qQ38V"


def mix_id(name):
    """RA2 file id: CRC32 of the upper-case name with Westwood's odd padding."""
    s = name.upper().encode("latin-1")
    n = len(s)
    if n & 3:
        a = n >> 2 << 2
        s += bytes([n - a])
        s += bytes([s[a]]) * (3 - (n & 3))
    return zlib.crc32(s) & 0xFFFFFFFF


def _pi_words(count):
    """Fractional hex digits of pi (the Blowfish constants), 32 bits per word."""
    bits = 32 * count + 64
    one = 1 << bits

    def arctan_inv(x):
        t = total = one // x
        n, sign = 3, -1
        while t:
            t //= x * x
            total += sign * (t // n)
            sign, n = -sign, n + 2
        return total

    frac = (4 * (4 * arctan_inv(5) - arctan_inv(239)) - 3 * one) >> 64
    return [(frac >> (32 * (count - 1 - i))) & 0xFFFFFFFF for i in range(count)]


_INIT = None


class Blowfish:
    def __init__(self, key):
        global _INIT
        if _INIT is None:
            _INIT = _pi_words(18 + 1024)
        self.p = _INIT[:18]
        self.s = [_INIT[18 + 256 * i:274 + 256 * i] for i in range(4)]
        for i in range(18):
            w = 0
            for j in range(4):
                w = w << 8 | key[(i * 4 + j) % len(key)]
            self.p[i] ^= w
        l = r = 0
        for i in range(0, 18, 2):
            l, r = self._enc(l, r)
            self.p[i], self.p[i + 1] = l, r
        for box in self.s:
            for i in range(0, 256, 2):
                l, r = self._enc(l, r)
                box[i], box[i + 1] = l, r

    def _f(self, x):
        s = self.s
        return ((((s[0][x >> 24] + s[1][x >> 16 & 255]) & 0xFFFFFFFF)
                 ^ s[2][x >> 8 & 255]) + s[3][x & 255]) & 0xFFFFFFFF

    def _enc(self, l, r):
        for i in range(16):
            l ^= self.p[i]
            r ^= self._f(l)
            l, r = r, l
        l, r = r, l
        return l ^ self.p[17], r ^ self.p[16]

    def decrypt(self, data):
        out = bytearray()
        for i in range(0, len(data) - 7, 8):
            l, r = struct.unpack_from(">II", data, i)
            for k in range(17, 1, -1):
                l ^= self.p[k]
                r ^= self._f(l)
                l, r = r, l
            l, r = r, l
            out += struct.pack(">II", l ^ self.p[0], r ^ self.p[1])
        return bytes(out)


def _blowfish_key(source):
    der = base64.b64decode(_PUBKEY)
    modulus = int.from_bytes(der[2:2 + der[1]], "big")
    out = b""
    for i in (0, 40):
        block = int.from_bytes(source[i:i + 40], "little")
        out += pow(block, 0x10001, modulus).to_bytes(39, "little")
    return out[:56]


class Mix:
    def __init__(self, source, base=0, size=None, name=""):
        """source: a path, or a buffer in which the mix occupies [base, base+size)."""
        self.name = name or (os.path.basename(source) if isinstance(source, str) else "")
        if isinstance(source, str):
            with open(source, "rb") as f:
                source = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        self.buf = b = source
        size = len(b) - base if size is None else size
        first, flags = struct.unpack_from("<HH", b, base)
        if first == 0 and flags & 2:                      # encrypted header
            bf = Blowfish(_blowfish_key(b[base + 4:base + 84]))
            head = bf.decrypt(b[base + 84:base + 92])
            count = struct.unpack_from("<H", head)[0]
            hlen = (6 + 12 * count + 7) // 8 * 8
            head = bf.decrypt(b[base + 84:base + 84 + hlen])
            table, start = head[6:], base + 84 + hlen
        else:
            p = base + (4 if first == 0 else 0)
            count = struct.unpack_from("<H", b, p)[0]
            table, start = b[p + 6:p + 6 + 12 * count], p + 6 + 12 * count
        if len(table) < 12 * count:
            raise ValueError("truncated mix")
        self.files = {}
        self.bad = 0        # some mods add junk index entries; skip them
        for i in range(count):
            fid, off, ln = struct.unpack_from("<III", table, 12 * i)
            if start + off + ln > base + size:
                self.bad += 1
                continue
            self.files[fid] = (start + off, ln)

    def __contains__(self, name):
        return (mix_id(name) if isinstance(name, str) else name) in self.files

    def read(self, name):
        off, ln = self.files[mix_id(name) if isinstance(name, str) else name]
        return bytes(self.buf[off:off + ln])

    def sub(self, name):
        off, ln = self.files[mix_id(name) if isinstance(name, str) else name]
        return Mix(self.buf, off, ln, name if isinstance(name, str) else f"{self.name}/{name:08X}")


def write_mix(path, files):
    """Write {name: bytes} as an unencrypted RA2 mix."""
    ids = {}
    for name, data in files.items():
        i = mix_id(name)
        if i in ids:
            raise ValueError(f"id collision: {name}")
        ids[i] = data
    table, body = b"", bytearray()
    # The engine binary-searches the index using signed ids.
    for i in sorted(ids, key=lambda v: v - (1 << 32) if v >> 31 else v):
        body += b"\0" * (-len(body) % 16)
        table += struct.pack("<III", i, len(body), len(ids[i]))
        body += ids[i]
    with open(path, "wb") as f:
        f.write(struct.pack("<IHI", 0, len(ids), len(body)) + table + body)
