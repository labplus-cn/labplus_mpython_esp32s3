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
    status = camera.factory_status()
    print('S1:', status['button_a'], 'S2:', status['button_b'])
    print('SD 检测:', status['sd'], 'SN:', status['sn'])
finally:
    if entered_factory and camera.connected:
        camera.stop()

