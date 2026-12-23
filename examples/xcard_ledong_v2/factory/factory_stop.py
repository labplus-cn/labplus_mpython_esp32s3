from mpython import *
from xcard_camera import XCardCamera
import time

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))

entered_factory = False
try:
    camera.factory_init()
    entered_factory = True
    print('已进入工厂模式')
    print('退出结果:', camera.stop())
    entered_factory = False
finally:
    if entered_factory and camera.connected:
        camera.stop()

