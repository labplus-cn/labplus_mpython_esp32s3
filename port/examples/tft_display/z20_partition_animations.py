"""Play 21 Z20 expressions from the dedicated face_anim flash partition."""
import deflate
import esp32
import gc
import io
import lcd
import struct
import time
import uctypes

W, H = 320, 240
LABEL = 'face_anim'


def in_psram(buf):
    p = uctypes.addressof(buf)
    return 0x3c000000 <= p and p + len(buf) <= 0x3e000000


class Player:
    def __init__(self):
        self.partition = esp32.Partition(LABEL)
        self.part_size = self.partition.info()[3]
        self.index = bytearray(8 + 21 * 8)
        self.partition.readblocks(0, self.index, 0)
        if self.index[:4] != b'ZPK1' or struct.unpack_from('<I', self.index, 4)[0] != 21:
            raise ValueError('invalid animation partition')
        self.screen = bytearray(W * H * 2)
        self.scratch = bytearray(W * H * 2)
        if not in_psram(self.screen) or not in_psram(self.scratch):
            raise MemoryError('display buffers must be in PSRAM')
        self.temp = memoryview(self.scratch)
        lcd.show(self.screen)
        self.asset = None

    def load(self, number):
        if number < 1 or number > 21:
            raise ValueError('expression must be 1 to 21')
        offset, length = struct.unpack_from('<II', self.index, 8 + (number - 1) * 8)
        in_vfs = bool(offset & 0x80000000)
        if length < 8 or (not in_vfs and (offset < len(self.index) or offset + length > self.part_size)):
            raise ValueError('invalid animation index')
        self.asset = None
        gc.collect()
        asset = bytearray(length)
        if not in_psram(asset):
            raise MemoryError('animation must be in PSRAM')
        if in_vfs:
            with open('/z20_apng_hq/%02d.zan' % number, 'rb') as f:
                if f.readinto(asset) != length:
                    raise ValueError('incomplete animation file')
        else:
            self.partition.readblocks(0, asset, offset)
        if asset[:4] != b'ZAN1':
            raise ValueError('invalid animation')
        width, count = struct.unpack_from('<HH', asset, 4)
        if width != W or count != 48:
            raise ValueError('unsupported animation')
        self.asset = asset
        return length

    def play(self, max_frames=None):
        asset = self.asset
        if asset is None:
            raise ValueError('load an expression first')
        pos = 8
        start = time.ticks_ms()
        work = 0
        late = 0
        count = 48 if max_frames is None else min(max_frames, 48)
        if count < 1:
            raise ValueError('max_frames must be positive')
        for _ in range(count):
            begin = time.ticks_ms()
            if pos + 14 > len(asset):
                raise ValueError('truncated frame')
            x, y, w, h, delay, length = struct.unpack_from('<HHHHHI', asset, pos)
            pos += 14
            if pos + length > len(asset) or x + w > W or y + h > H:
                raise ValueError('invalid frame')
            if length:
                if not w or not h:
                    raise ValueError('empty rectangle')
                z = deflate.DeflateIO(io.BytesIO(memoryview(asset)[pos:pos + length]), deflate.ZLIB, 15)
                need = w * h * 2
                got = 0
                while got < need:
                    n = z.readinto(self.temp[got:need])
                    if not n:
                        raise ValueError('truncated compressed frame')
                    got += n
                if z.read(1):
                    raise ValueError('oversized frame')
                z.close()
                lcd.show_rect_data(self.temp[:need], x, y, w, h)
            pos += length
            elapsed = time.ticks_diff(time.ticks_ms(), begin)
            work += elapsed
            if elapsed > delay:
                late += 1
            elif delay > elapsed:
                time.sleep_ms(delay - elapsed)
        if count == 48 and pos != len(asset):
            raise ValueError('trailing frame data')
        elapsed = time.ticks_diff(time.ticks_ms(), start)
        return count * 1000 / max(elapsed, 1), work / count, late


if __name__ == '__main__':
    player = Player()
    print('Running 21 flash-partition animations; Ctrl-C to stop.')
    while True:
        for number in range(1, 22):
            before = time.ticks_ms()
            size = player.load(number)
            load_ms = time.ticks_diff(time.ticks_ms(), before)
            fps, work_ms, late = player.play()
            print('%02d: %d bytes, load %d ms, %.1f fps, %.1f ms/frame, late %d/48, free %d' %
                  (number, size, load_ms, fps, work_ms, late, gc.mem_free()))
