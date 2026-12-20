"""Optional Python 3.14+ lossless recompression of Blender's seekable Zstandard files."""
from compression import zstd
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from
from tempfile import NamedTemporaryFile

MODELS = Path(__file__).resolve().parents[1]/'models/blender'


def optimize(path):
    src = path.read_bytes()
    frames, flags, magic = unpack_from('<IBI', src, len(src)-9)
    assert flags == 0 and magic == 0x8F92EAB1
    start = len(src)-17-frames*8
    assert unpack_from('<II', src, start) == (0x184D2A5E, frames*8+9)
    idx = bytearray()
    pos = 0
    digest = sha256()
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        for i in range(frames):
            length, size = unpack_from('<II', src, start+8+i*8)
            original = src[pos:pos+length]
            raw = zstd.decompress(original)
            assert len(raw) == size
            digest.update(raw)
            frame = min(original, zstd.compress(raw, level=12), key=len)
            assert zstd.decompress(frame) == raw
            tmp.write(frame)
            idx.extend(pack('<II', len(frame), size))
            pos += length
        assert pos == start
        tmp.write(src[start:start+8]+idx+src[-9:])
    result = Path(tmp.name)
    with zstd.open(result, 'rb') as f:
        verify = sha256()
        while chunk := f.read(2**20):
            verify.update(chunk)
    assert digest.digest() == verify.digest()
    print(path.name, len(src), result.stat().st_size, digest.hexdigest(), flush=True)
    result.replace(path)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Verification requires assertions')
    for stem in ('STREAM','Zhonghua_Yuhua','STREAM_Modules'):
        optimize(MODELS/f'{stem}_V6_8_1.blend')
