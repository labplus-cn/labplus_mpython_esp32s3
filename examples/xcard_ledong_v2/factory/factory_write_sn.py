from mpython import *
from xcard_camera import XCardCamera

# 填入实际设备 SN；留空时不会写入。
SN = ''
if not SN:
    raise ValueError('请先填写实际设备 SN')

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))

entered_factory = False
try:
    camera.factory_init()
    entered_factory = True
    print('写入并确认 SN:', camera.factory_write_sn(SN))
finally:
    if entered_factory and camera.connected:
        camera.stop()

