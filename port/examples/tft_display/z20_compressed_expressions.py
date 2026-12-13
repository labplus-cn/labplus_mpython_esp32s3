"""Play compressed RGB565 tiles cached in Z20 PSRAM; Ctrl-C to stop."""
import deflate
import framebuf
import gc
import io
import lcd
import time
import uctypes

W, H = 320, 240
TW, TH = 80, 60
BLACK, CYAN, LIGHT = 0x0000, 0x07ff, 0xafff
NAMES = ('happy', 'surprised', 'sleepy', 'crying')
ROOT = '/z20_face_tiles/'
EYES = ((32, 40, 112, 130), (176, 40, 112, 130))


def psram(data):
    # ESP32-S3 external RAM address window (SOC_EXTRAM_DATA_LOW/HIGH).
    addr = uctypes.addressof(data)
    return 0x3c000000 <= addr and addr + len(data) <= 0x3e000000


def load(name):
    tiles = [None] * 16
    with open(ROOT + name + '.zft', 'rb') as f:
        header = f.read(5)
        if len(header) != 5 or header[:4] != b'ZFT1' or header[4] > 16:
            raise ValueError('invalid tile header: ' + name)
        for _ in range(header[4]):
            entry = f.read(5)
            if len(entry) != 5:
                raise ValueError('truncated tile header')
            index = entry[0]
            size = int.from_bytes(entry[1:5], 'little')
            if index >= 16 or tiles[index] is not None or size == 0 or size > 12000:
                raise ValueError('invalid tile entry')
            compressed = f.read(size)
            if len(compressed) != size:
                raise ValueError('truncated compressed tile')
            raw = bytearray(TW * TH * 2)
            if not psram(raw):
                raise MemoryError('tile buffer is not in PSRAM')
            stream = deflate.DeflateIO(io.BytesIO(compressed), deflate.ZLIB, 10)
            offset = 0
            view = memoryview(raw)
            while offset < len(raw):
                count = stream.readinto(view[offset:])
                if not count:
                    raise ValueError('truncated tile data')
                offset += count
            if stream.read(1):
                raise ValueError('oversized tile data')
            stream.close()
            tiles[index] = (raw, framebuf.FrameBuffer(raw, TW, TH, framebuf.RGB565))
    return tiles


gc.collect()
screen_data = bytearray(W * H * 2)
if not psram(screen_data):
    raise MemoryError('screen buffer is not in PSRAM')
screen = framebuf.FrameBuffer(screen_data, W, H, framebuf.RGB565)
started = time.ticks_ms()
cache = {name: load(name) for name in NAMES}
gc.collect()
tile_count = sum(sum(1 for tile in cache[name] if tile is not None) for name in NAMES)
print('Cached %d tiles in PSRAM (%d bytes) in %d ms; free heap %d' %
      (tile_count, tile_count * TW * TH * 2, time.ticks_diff(time.ticks_ms(), started), gc.mem_free()))


def paint_tile(index, tile):
    x, y = (index % 4) * TW, (index // 4) * TH
    if tile is None:
        screen.fill_rect(x, y, TW, TH, BLACK)
    else:
        screen.blit(tile[1], x, y)


def show_expression(name, previous):
    tiles = cache[name]
    old = cache[previous] if previous else None
    for index in range(16):
        tile = tiles[index]
        # Compare actual pixels, not compressed streams.
        same = old is not None and ((tile is None and old[index] is None) or
               (tile is not None and old[index] is not None and tile[0] == old[index][0]))
        if not same:
            paint_tile(index, tile)
            lcd.show_rect(screen_data, (index % 4) * TW, (index // 4) * TH, TW, TH)


def blink(name):
    for x, y, w, h in EYES:
        screen.fill_rect(x, y, w, h, BLACK)
        screen.ellipse(x + w // 2, 105, 34, 5, CYAN, True)
        screen.ellipse(x + w // 2, 104, 27, 2, LIGHT, True)
        lcd.show_rect(screen_data, x, y, w, h)
    time.sleep_ms(140)
    # Restore from PSRAM, without file reads or decompression.
    for index in range(12):  # Only tile rows intersecting the eye rectangles.
        paint_tile(index, cache[name][index])
    for x, y, w, h in EYES:
        lcd.show_rect(screen_data, x, y, w, h)


screen.fill(BLACK)
lcd.show(screen_data)
print('Compressed tile expressions running. Press Ctrl-C to stop.')
previous = None
while True:
    for name in NAMES:
        show_expression(name, previous)
        previous = name
        time.sleep_ms(1500)
        if name != 'sleepy':
            start = time.ticks_ms()
            blink(name)
            print('blink including 140 ms hold: %d ms' % time.ticks_diff(time.ticks_ms(), start))
        time.sleep_ms(1200)
