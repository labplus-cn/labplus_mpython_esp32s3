"""Z20 LCD test: RGB blocks, eight-step ramps, grey ramp and checkerboard.

Run with mpremote; the image remains on screen after the script exits.
Colours are standard RGB565 values passed through the normal lcd.show path.
"""
import framebuf
import lcd

WIDTH = 320
HEIGHT = 240
BLACK = 0x0000
WHITE = 0xffff

buf = bytearray(WIDTH * HEIGHT * 2)
fb = framebuf.FrameBuffer(buf, WIDTH, HEIGHT, framebuf.RGB565)
fb.fill(BLACK)

# Labels are placed above the blocks so their colour cannot obscure the test.
for i, (label, color) in enumerate((('RED', 0xf800), ('GREEN', 0x07e0),
                                     ('BLUE', 0x001f), ('WHITE', WHITE))):
    x = i * 80
    fb.text(label, x + 4, 4, WHITE)
    fb.fill_rect(x + 2, 16, 76, 38, color)

# Each ramp progresses from black at the left to full intensity at the right.
for row, label in enumerate(('R', 'G', 'B', 'GRAY')):
    y = 64 + row * 27
    fb.text(label, 2, y + 7, WHITE)
    for step in range(8):
        r = (step * 31 // 7) if row in (0, 3) else 0
        g = (step * 63 // 7) if row in (1, 3) else 0
        b = (step * 31 // 7) if row in (2, 3) else 0
        fb.fill_rect(40 + step * 35, y, 33, 22, (r << 11) | (g << 5) | b)

# Top-left square is black; adjacent squares alternate black and white.
fb.text('BLACK / WHITE', 2, 181, WHITE)
for y in range(2):
    for x in range(16):
        fb.fill_rect(x * 20, 200 + y * 20, 20, 20,
                     WHITE if (x + y) % 2 else BLACK)

lcd.show(buf)
print('Z20 LCD test displayed: RGB blocks, ramps, checkerboard')
