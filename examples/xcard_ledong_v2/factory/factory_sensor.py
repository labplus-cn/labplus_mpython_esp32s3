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
    camera.factory_sensor()
    print('摄像头预览 10 秒')
    time.sleep(10)
finally:
    if entered_factory and camera.connected:
        camera.stop()

