"""Knock-triggered surprised expression for Z20. Ctrl-C stops the demo.

Uses the SC7U22 and ES8311. Button A is a manual preview.
Copy z20_partition_animations.py to /lib and z20_dog_bark_cute.wav to /.
Candidate mirror: https://www.soundboardbox.com/sounds/sb_11283
"""
import time
from machine import Pin
import audio
import z20_sensors
from z20_partition_animations import Player

READY = 1
SURPRISED = 19
THRESHOLD_G = 0.35
SAMPLE_MS = 5
COOLDOWN_MS = 1000
SURPRISE_SOUND = 'z20_dog_bark_cute.wav'


def get_motion():
    try:
        z20_sensors.motion()
    except OSError:
        print('SC7U22 unavailable; button A is manual preview only.')
        return None
    print('SC7U22 detected; knock threshold %.2f g.' % THRESHOLD_G)
    return True


def xyz():
    return z20_sensors.motion()[0]


def main():
    motion = get_motion()
    button = Pin(0, Pin.IN, Pin.PULL_UP)
    player = Player()
    try:
        with open('/' + SURPRISE_SOUND, 'rb'):
            pass
        audio.__init__()
        audio.player_init()
        audio.set_volume(85)
        sound_ready = True
    except (OSError, RuntimeError) as err:
        sound_ready = False
        print('WAV audio unavailable:', err)

    def show_ready():
        player.load(READY)
        player.play(1)  # Full first frame; sample the accelerometer while idle.

    def startled():
        player.load(SURPRISED)
        if sound_ready:
            # The audio player streams asynchronously while frames are drawn.
            audio.play(SURPRISE_SOUND)
        fps, _, _ = player.play()
        print('Surprised animation played at %.1f fps' % fps)

    # One short startup preview makes the reaction visible even without a sensor.
    print('Startup surprise preview...')
    startled()
    show_ready()
    print('Ready. Knock the board, or press A for a manual preview.')
    base = xyz() if motion else None
    last = time.ticks_add(time.ticks_ms(), -COOLDOWN_MS)
    last_button = button.value()
    while True:
        current_button = button.value()
        hit = last_button == 1 and current_button == 0
        last_button = current_button
        if motion:
            sample = xyz()
            dx, dy, dz = sample[0] - base[0], sample[1] - base[1], sample[2] - base[2]
            hit = hit or (dx * dx + dy * dy + dz * dz >= THRESHOLD_G * THRESHOLD_G)
            # Slow gravity estimate removes orientation changes and DC offsets.
            base = tuple(base[i] + (sample[i] - base[i]) * 0.05 for i in range(3))
        now = time.ticks_ms()
        if hit and time.ticks_diff(now, last) >= COOLDOWN_MS:
            print('Knock detected' if motion and current_button else 'Button A preview')
            last = now
            startled()
            show_ready()
            if motion:
                base = xyz()
            last_button = button.value()
        time.sleep_ms(SAMPLE_MS)


main()
