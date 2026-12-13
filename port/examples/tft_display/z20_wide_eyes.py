"""Colorful wide-eyed surprise on Z20. Stop from the REPL with Ctrl-C."""
import framebuf
import lcd
import time

W, H = 320, 240
BLACK = 0x0000
WHITE = 0xffff
EYE_WHITE = 0xf7be
BLUE = 0x04ff
BLUE_DARK = 0x21bf
PUPIL = 0x0868
CYAN = 0x7fff
PINK = 0xfb9a
MOUTH = 0xfc1a

pixels = bytearray(W * H * 2)
screen = framebuf.FrameBuffer(pixels, W, H, framebuf.RGB565)


def oval(x, y, rx, ry, color):
    screen.ellipse(x, y, rx, ry, color, True)


def draw(frame):
    # Hold, open quickly, stay surprised, then return to a calm expression.
    t = frame % 100
    if t < 18:
        level = 0
    elif t < 23:
        level = (t - 18) * 3
    elif t < 72:
        level = 15
    elif t < 82:
        level = (82 - t) * 3 // 2
    else:
        level = 0

    screen.fill(BLACK)
    for x in (88, 232):
        # Larger eye whites and smaller pupils emphasize the sudden stare.
        oval(x, 98, 42 + level // 3, 45 + level, EYE_WHITE)
        oval(x, 101, 24, 32, BLUE_DARK)
        oval(x, 101, 20, 28, BLUE)
        oval(x, 99, 14 - level // 4, 21 - level // 3, PUPIL)
        oval(x, 116, 14, 8, CYAN)
        oval(x - 7, 83, 8, 8, WHITE)
        oval(x + 11, 106, 3, 3, WHITE)
    oval(46, 168, 15, 5, PINK)
    oval(274, 168, 15, 5, PINK)
    # Mouth opens with the eyes, keeping the same pink outline.
    oval(160, 196, 16, 5 + level // 2, MOUTH)
    oval(160, 195, 11, 2 + level // 2, PUPIL)
    lcd.show(pixels)


print('Wide-eyed animation running. Press Ctrl-C to stop.')
frame = 0
start = time.ticks_ms()
while True:
    before = time.ticks_ms()
    draw(frame)
    frame += 1
    if frame == 120:
        print('Animation: %.1f fps' % (120000 / time.ticks_diff(time.ticks_ms(), start)))
    delay = 40 - time.ticks_diff(time.ticks_ms(), before)
    if delay > 0:
        time.sleep_ms(delay)
