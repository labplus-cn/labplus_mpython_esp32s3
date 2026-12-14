"""Keyboard interrupts must not be mistaken for malformed camera packets."""
from types import SimpleNamespace
import unittest

from test_k210_mode_switch_race import load_camera


class InterruptedPacket:
    def __init__(self):
        self.calls = 0

    def __len__(self):
        self.calls += 1
        if self.calls == 1:
            return 1
        raise KeyboardInterrupt


class CameraCallbackInterruptTests(unittest.TestCase):
    def test_interrupt_is_not_swallowed_by_recognition_handlers(self):
        for mode_name, attribute in (("COLOE_MODE", "color"),
                                     ("SPEECH_RECOGNIZATION_MODE", "asr")):
            with self.subTest(mode=mode_name):
                camera, namespace = load_camera()
                namespace["DEBUG"] = False
                camera.mode = namespace[mode_name]
                setattr(camera, attribute, SimpleNamespace(id=1, result=1))
                with self.assertRaises(KeyboardInterrupt):
                    camera._dispatch_uart_packet(InterruptedPacket())


if __name__ == "__main__":
    unittest.main()
