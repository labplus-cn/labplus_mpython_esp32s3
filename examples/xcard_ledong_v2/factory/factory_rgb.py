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
    try:
        camera.factory_rgb(255, 0, 0)
    except RuntimeError as error:
        if str(error) != 'RGB LED unavailable on XCard camera':
            raise
        print('XCard 摄像头不支持 RGB LED:', error)
finally:
    if entered_factory and camera.connected:
        camera.stop()

