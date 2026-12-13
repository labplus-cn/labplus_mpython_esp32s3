"""Benchmark image playback on Z20; run after installing face_assets."""
import lcd
import time

pixels = bytearray(320 * 240 * 2)
with open('/z20_face_images/happy.rgb565', 'rb') as f:
    if f.readinto(pixels) != len(pixels):
        raise ValueError('incomplete image')

lcd.show(pixels)
lcd.show_rect(pixels, 0, 0, 1, 1)  # Wait for the initial full-screen transfer.
n = 60
start = time.ticks_ms()
for _ in range(n):
    lcd.show(pixels)
lcd.show_rect(pixels, 0, 0, 1, 1)  # Include the final asynchronous transfer.
elapsed = time.ticks_diff(time.ticks_ms(), start)
print('full screen: %.1f fps, %.1f ms/frame' % (n * 1000 / elapsed, elapsed / n))

start = time.ticks_ms()
for _ in range(n):
    lcd.show_rect(pixels, 32, 40, 112, 130)
    lcd.show_rect(pixels, 176, 40, 112, 130)
elapsed = time.ticks_diff(time.ticks_ms(), start)
print('both eye regions: %.1f fps, %.1f ms/pair' % (n * 1000 / elapsed, elapsed / n))

# Measure the image reload plus the two transfers used to restore opened eyes.
n = 20
start = time.ticks_ms()
for _ in range(n):
    with open('/z20_face_images/happy.rgb565', 'rb') as f:
        if f.readinto(pixels) != len(pixels):
            raise ValueError('incomplete image')
    lcd.show_rect(pixels, 32, 40, 112, 130)
    lcd.show_rect(pixels, 176, 40, 112, 130)
elapsed = time.ticks_diff(time.ticks_ms(), start)
print('reload image + both eyes: %.1f fps, %.1f ms/update' % (n * 1000 / elapsed, elapsed / n))
