"""Reads which shared libraries a Linux binary needs, from any system."""
import struct


def needed(data: bytes) -> tuple[list[str], list[str]]:
    """Return the needed library names and the run paths of a 64-bit ELF file."""
    if data[:5] != b"\x7fELF\x02":
        return [], []
    offset, size, count = *struct.unpack_from("<Q", data, 32), *struct.unpack_from("<HH", data, 54)
    segments = [struct.unpack_from("<IIQQQQ", data, offset + index * size) for index in range(count)]
    loaded = [(start, position, length) for kind, _, position, start, _, length in segments if kind == 1]
    dynamic = next((segment for segment in segments if segment[0] == 2), None)
    if dynamic is None:
        return [], []
    entries = []
    for position in range(dynamic[2], dynamic[2] + dynamic[5], 16):
        tag, value = struct.unpack_from("<QQ", data, position)
        if tag == 0:
            break
        entries.append((tag, value))
    table = dict(entries)[5]
    strings = next(position + table - start for start, position, length in loaded
                   if start <= table < start + length)

    def text(value: int) -> str:
        begin = strings + value
        return data[begin:data.index(b"\0", begin)].decode()

    paths = [part for tag, value in entries if tag in (15, 29) for part in text(value).split(":")]
    return [text(value) for tag, value in entries if tag == 1], paths
