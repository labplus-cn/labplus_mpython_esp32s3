"""Play one converted ZAN animation from /z20_apng/01.zan; Ctrl-C stops."""
import deflate
import framebuf
import gc
import io
import lcd
import struct
import time
import uctypes

PATH = '/z20_apng/01.zan'
W, H = 320, 240


def in_psram(buf):
    address = uctypes.addressof(buf)
    return 0x3c000000 <= address and address + len(buf) <= 0x3e000000


gc.collect()
with open(PATH, 'rb') as f:
    f.seek(0, 2)
    size = f.tell()
    f.seek(0)
    asset = bytearray(size)
    if f.readinto(asset) != size:
        raise ValueError('incomplete animation')
screen = bytearray(W * H * 2)
scratch = bytearray(W * H * 2)
if not (in_psram(asset) and in_psram(screen) and in_psram(scratch)):
    raise MemoryError('animation buffers are not all in PSRAM')
if asset[:4] != b'ZAN1':
    raise ValueError('invalid animation')
width, count = struct.unpack_from('<HH', asset, 4)
if width != W or count == 0:
    raise ValueError('unsupported dimensions or frame count')
temp = memoryview(scratch)
lcd.show(screen)
print('ZAN: %d frames, %d bytes compressed; PSRAM buffers %d bytes' %
      (count, size, len(asset) + len(screen) + len(scratch)))
gc.collect()
print('free MicroPython heap:', gc.mem_free())

while True:
    pos = 8
    start = time.ticks_ms()
    work = 0
    decode_time = 0
    refresh_time = 0
    missed = 0
    dirty = 0
    for frame in range(count):
        begin = time.ticks_ms()
        if pos + 14 > size:
            raise ValueError('truncated frame header')
        x, y, w, h, delay, length = struct.unpack_from('<HHHHHI', asset, pos)
        pos += 14
        if pos + length > size or x + w > W or y + h > H:
            raise ValueError('invalid frame')
        if length:
            if not w or not h:
                raise ValueError('empty rectangle')
            stream = deflate.DeflateIO(io.BytesIO(memoryview(asset)[pos:pos + length]), deflate.ZLIB, 10)
            need = w * h * 2
            offset = 0
            while offset < need:
                got = stream.readinto(temp[offset:need])
                if not got:
                    raise ValueError('truncated frame')
                offset += got
            if stream.read(1):
                raise ValueError('oversized frame')
            stream.close()
            decode_time += time.ticks_diff(time.ticks_ms(), begin)
            refresh_start = time.ticks_ms()
            lcd.show_rect_data(temp[:need], x, y, w, h)
            refresh_time += time.ticks_diff(time.ticks_ms(), refresh_start)
            dirty += w * h
        pos += length
        elapsed = time.ticks_diff(time.ticks_ms(), begin)
        work += elapsed
        if elapsed > delay:
            missed += 1
        elif delay > elapsed:
            time.sleep_ms(delay - elapsed)
    if pos != size:
        raise ValueError('unexpected trailing data')
    total = time.ticks_diff(time.ticks_ms(), start)
    print('playback %.1f fps; work %.1f ms/frame; missed %d/%d; average dirty %.0f pixels' %
          (count * 1000 / total, work / count, missed, count, dirty / count))
    print('decompress %.1f ms/frame; refresh %.1f ms/frame' % (decode_time / count, refresh_time / count))
