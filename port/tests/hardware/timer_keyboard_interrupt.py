"""Run on the board to check that a timer cannot consume Ctrl+C.

The callback raises the same exception that the VM injects when Ctrl+C is
received while a scheduled callback is running. No camera is required.
"""
from machine import Timer
import time


def interrupt_callback(_):
    raise KeyboardInterrupt


timer = Timer(0)
interrupted = False
try:
    timer.init(period=50, mode=Timer.ONE_SHOT, callback=interrupt_callback)
    for _ in range(40):
        time.sleep_ms(50)
except KeyboardInterrupt:
    interrupted = True
finally:
    timer.deinit()

if not interrupted:
    raise AssertionError("timer callback consumed KeyboardInterrupt")
print("PASS: timer interrupt reached foreground")
