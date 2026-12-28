"""Reads the packed model files in SourceArt/Forest. Plain Python, used by the editor setup and by the preview."""
import json
import struct
import zlib

CHANNELS = 18    # position 3, normal 3, then six pairs for UV sets 0 to 5


def _unshuffle(raw, size):
    n = len(raw) // size
    out = bytearray(len(raw))
    for k in range(size):
        out[k::size] = raw[k * n:(k + 1) * n]
    return bytes(out)


class Model:
    def __init__(self, entry, blobs):
        self.name, self.material = entry["name"], entry["material"]
        self.vertices, self.triangles = entry["vertices"], entry["triangles"]
        self._entry, self._blobs = entry, blobs

    def _raw(self, place):
        return zlib.decompress(self._blobs[place["at"]:place["at"] + place["size"]])

    def column(self, k):
        """One number per vertex. Columns the file does not have are zero."""
        columns = self._entry["columns"]
        if k >= len(columns):
            return (0.0,) * self.vertices
        c = columns[k]
        if "value" in c:
            return (c["value"],) * self.vertices
        kind = c["kind"]
        data = struct.unpack("<%d%s" % (self.vertices, kind), _unshuffle(self._raw(c), struct.calcsize(kind)))
        return tuple(x / 127.0 for x in data) if kind == "b" else data

    def corners(self):
        """Vertex numbers, three per triangle, in Unreal's winding."""
        out, at = [], 0
        for step in struct.unpack("<%di" % (self.triangles * 3), _unshuffle(self._raw(self._entry["index"]), 4)):
            at += step
            out.append(at)
        return out


def read(path):
    with open(path, "rb") as f:
        head = json.loads(f.readline())
        blobs = f.read()
    return [Model(e, blobs) for e in head]
