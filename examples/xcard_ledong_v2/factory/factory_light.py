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
    camera.factory_light(1)
    try:
        print('LED 已发送打开命令，等待 3 秒')
        time.sleep(3)
    finally:
        if camera.connected:
            camera.factory_light(0)
finally:
    if entered_factory and camera.connected:
        camera.stop()

