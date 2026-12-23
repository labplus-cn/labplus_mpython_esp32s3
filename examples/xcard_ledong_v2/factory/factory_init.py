from mpython import *
from xcard_camera import XCardCamera
import time

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))

entered_factory = False
try:
    result = camera.factory_init()
    entered_factory = True
    print('工厂模式初始化结果:', result)
finally:
    if entered_factory and camera.connected:
        camera.stop()

