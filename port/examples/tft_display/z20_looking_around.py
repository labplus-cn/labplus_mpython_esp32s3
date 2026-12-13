"""Animated looking-around face for Z20. Stop from the REPL with Ctrl-C."""
import framebuf
import lcd
import time

W, H = 320, 240
BLACK = 0x0000
WHITE = 0xffff
SOFT_WHITE = 0xef7d
EYELID = 0x2104
IRIS_OUTER = 0x21bf
IRIS = 0x04ff
IRIS_LIGHT = 0x7fff
PUPIL = 0x0868
HIGHLIGHT = 0xdfff
CHEEK = 0xf9d1
CHEEK_LIGHT = 0xfb9a
MOUTH = 0xfc1a

pixels = bytearray(W * H * 2)
screen = framebuf.FrameBuffer(pixels, W, H, framebuf.RGB565)


def oval(x, y, rx, ry, color):
    screen.ellipse(x, y, rx, ry, color, True)


def eye(cx, dx, blink):
    if blink:
        # Narrow rounded eyelids during the blink.
        oval(cx, 100, 46, 5, EYELID)
        oval(cx, 99, 42, 2, SOFT_WHITE)
        return
    oval(cx, 95, 46, 55, SOFT_WHITE)
    oval(cx + dx, 99, 27, 39, IRIS_OUTER)
    oval(cx + dx, 100, 23, 34, IRIS)
    oval(cx + dx, 97, 17, 27, PUPIL)
    oval(cx + dx, 119, 17, 10, IRIS_LIGHT)
    oval(cx + dx - 8, 78, 10, 10, WHITE)
    oval(cx + dx + 12, 106, 4, 4, HIGHLIGHT)


# Ease between left and right, with a pause at both ends.
GAZE = (-14,) * 18 + (-12, -10, -7, -4, 0, 4, 7, 10, 12) + (14,) * 18 + (12, 10, 7, 4, 0, -4, -7, -10, -12)


def draw(frame):
    dx = GAZE[frame % len(GAZE)]
    blink = frame % 150 in (112, 113, 114)
    screen.fill_rect(43, 39, 95, 113, BLACK)
    screen.fill_rect(183, 39, 95, 113, BLACK)
    eye(90, dx, blink)
    eye(230, dx, blink)
    screen.fill_rect(130, 174, 60, 25, BLACK)
    # The smile follows the gaze slightly, and opens during a blink.
    mouth_x = 160 + dx // 4
    if blink:
        oval(mouth_x, 185, 18, 9, MOUTH)
        oval(mouth_x, 182, 13, 5, PUPIL)
    else:
        mouth_y = 185 + (frame % 24 // 12)
        oval(mouth_x, mouth_y, 23, 8, MOUTH)
        oval(mouth_x, mouth_y - 4, 24, 8, BLACK)
    lcd.show_rect(pixels, 43, 39, 95, 113)
    lcd.show_rect(pixels, 183, 39, 95, 113)
    lcd.show_rect(pixels, 130, 174, 60, 25)


print('Looking-around animation running. Press Ctrl-C to stop.')
screen.fill(BLACK)
oval(46, 161, 18, 6, CHEEK)
oval(274, 161, 18, 6, CHEEK)
oval(43, 159, 8, 2, CHEEK_LIGHT)
oval(271, 159, 8, 2, CHEEK_LIGHT)
lcd.show(pixels)  # Clear the entire screen once; subsequent frames are partial.
frame = 0
start = time.ticks_ms()
while True:
    before = time.ticks_ms()
    draw(frame)
    frame += 1
    if frame == 120:
        elapsed = time.ticks_diff(time.ticks_ms(), start)
        print('Animation: %.1f fps' % (120000 / elapsed))
    delay = 33 - time.ticks_diff(time.ticks_ms(), before)
    if delay > 0:
        time.sleep_ms(delay)
