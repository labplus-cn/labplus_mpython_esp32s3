"""Display image-based Z20 expressions from /z20_face_images; Ctrl-C to stop."""
import framebuf
import lcd
import time

W, H = 320, 240
BLACK = 0x0000
CYAN = 0x07ff
LIGHT = 0xafff
pixels = bytearray(W * H * 2)
screen = framebuf.FrameBuffer(pixels, W, H, framebuf.RGB565)
EYES = ((32, 40, 112, 130), (176, 40, 112, 130))
NAMES = ('happy', 'surprised', 'sleepy', 'crying')


def load(name):
    with open('/z20_face_images/' + name + '.rgb565', 'rb') as f:
        if f.readinto(pixels) != len(pixels):
            raise ValueError('incomplete image: ' + name)
    lcd.show(pixels)


def blink(name):
    # Reload the original image after drawing closed lids, so no black pixels
    # or highlights accumulate when the animation repeats.
    for x, y, w, h in EYES:
        screen.fill_rect(x, y, w, h, BLACK)
        screen.ellipse(x + w // 2, 105, 34, 5, CYAN, True)
        screen.ellipse(x + w // 2, 104, 27, 2, LIGHT, True)
        lcd.show_rect(pixels, x, y, w, h)
    time.sleep_ms(140)
    with open('/z20_face_images/' + name + '.rgb565', 'rb') as f:
        if f.readinto(pixels) != len(pixels):
            raise ValueError('incomplete image: ' + name)
    for x, y, w, h in EYES:
        lcd.show_rect(pixels, x, y, w, h)


print('Image expressions running. Press Ctrl-C to stop.')
while True:
    for name in NAMES:
        load(name)
        time.sleep_ms(1500)
        if name != 'sleepy':
            blink(name)
        time.sleep_ms(1200)
