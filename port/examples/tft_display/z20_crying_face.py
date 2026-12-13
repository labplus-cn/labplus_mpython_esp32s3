"""Animated crying face for the 320x240 Z20 display. Stop with Ctrl-C."""
import framebuf
import lcd
import time

W, H = 320, 240
BLACK = 0x0000
WHITE = 0xffff
EYE_WHITE = 0xef7d
LID = 0x18e3
SHADOW = 0x2945
IRIS = 0x52aa
IRIS_LIGHT = 0x7bef
TEAR_EDGE = 0xdf9f
TEAR = 0x8d9d
TEAR_LIGHT = 0xc75f
MOUTH = 0xff7d

pixels = bytearray(W * H * 2)
screen = framebuf.FrameBuffer(pixels, W, H, framebuf.RGB565)


def oval(x, y, rx, ry, color):
    screen.ellipse(x, y, rx, ry, color, True)


def eye(cx, side):
    # The dark sloping lids give the eyes their worried shape.
    oval(cx, 91, 47, 55, EYE_WHITE)
    oval(cx, 91, 36, 47, BLACK)
    oval(cx, 113, 29, 17, SHADOW)
    oval(cx + side * 3, 118, 23, 13, IRIS)
    oval(cx + side * 4, 120, 18, 9, IRIS_LIGHT)
    oval(cx - side * 11, 72, 15, 14, WHITE)
    oval(cx + side * 23, 103, 5, 4, 0xbdf7)
    # Mask the upper edge on a slope, with a subtle eyebrow above it.
    if side < 0:
        screen.fill_triangle(cx - 50, 30, cx + 50, 30, cx - 50, 76, BLACK)
        screen.line(cx - 48, 54, cx + 43, 29, LID)
        screen.line(cx - 47, 55, cx + 43, 30, LID)
    else:
        screen.fill_triangle(cx - 50, 30, cx + 50, 30, cx + 50, 76, BLACK)
        screen.line(cx - 43, 29, cx + 48, 54, LID)
        screen.line(cx - 43, 30, cx + 47, 55, LID)


def tears(cx, side, phase):
    # The waterline moves gently; the falling droplet loops independently.
    ripple = (phase // 5) % 3 - 1
    oval(cx + side * 20, 128 + ripple, 24, 7, TEAR_EDGE)
    oval(cx + side * 21, 127 + ripple, 21, 5, TEAR)
    oval(cx + side * 29, 125 + ripple, 6, 2, WHITE)
    fall = (phase + (13 if side > 0 else 0)) % 64
    if fall < 48:
        y = 136 + fall * 2
        x = cx + side * (35 + fall // 16)
        oval(x, y, 5, 8, TEAR_EDGE)
        oval(x, y - 1, 4, 6, TEAR)
        oval(x - 1, y - 3, 1, 2, WHITE)


screen.fill(BLACK)
eye(85, -1)
eye(235, 1)
# A small frown, built from concentric ellipses so it stays smooth.
oval(160, 214, 34, 13, MOUTH)
oval(160, 219, 34, 12, BLACK)
background = bytes(pixels)


def draw(phase):
    pixels[:] = background
    tears(85, -1, phase)
    tears(235, 1, phase)
    lcd.show(pixels)


print('Crying face running. Press Ctrl-C to stop.')
phase = 0
started = time.ticks_ms()
frames = 0
while True:
    frame_start = time.ticks_ms()
    draw(phase)
    phase = (phase + 1) % 320
    frames += 1
    if frames == 120:
        elapsed = time.ticks_diff(time.ticks_ms(), started)
        print('Animation: %.1f fps' % (frames * 1000 / elapsed))
    remaining = 33 - time.ticks_diff(time.ticks_ms(), frame_start)
    if remaining > 0:
        time.sleep_ms(remaining)
