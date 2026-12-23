from mpython import *
from xcard_camera import XCardCamera
import time

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))

try:
    camera.cnn_mnist_init()
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or 'CNN 数字模式初始化未确认')

    while True:
        if camera.last_error is not None:
            raise RuntimeError(camera.last_error)
        camera.cnn_mnist.recognize()

        if camera.cnn_mnist.id is not None:
            print(
                '数字:', camera.cnn_mnist.id,
                '概率:', camera.cnn_mnist.max_score
            )

        time.sleep_ms(50)
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
