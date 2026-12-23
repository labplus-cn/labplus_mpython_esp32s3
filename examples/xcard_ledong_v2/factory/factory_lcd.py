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
    print('开始 LCD 色块测试，请观察摄像头屏幕')
    camera.factory_lcd()
    print('等待结束；测试结果请以观察为准')
finally:
    if entered_factory and camera.connected:
        camera.stop()

