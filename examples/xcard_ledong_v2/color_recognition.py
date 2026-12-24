from mpython import *
import time
from xcard_camera import XCardCamera, ONLINE, OFFLINE

WORKSPACE = ONLINE        # OFFLINE 内置数据尚未提供
RECORD_COLORS = False     # True 会覆盖在线颜色数据
COLOR_COUNT = 3           # 单轮录入 1～3 种颜色

if WORKSPACE == OFFLINE and RECORD_COLORS:
    raise ValueError('离线内置颜色数据只读')

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))
if not camera.xcard_protocol_supported:
    raise RuntimeError('摄像头工作区协议未确认，请更新 XCard 摄像头固件')

try:
    camera.color_init(workspace=WORKSPACE)
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '颜色识别模式初始化未确认')

    if RECORD_COLORS:
        camera.color.add_color(COLOR_COUNT)
        input('把待录颜色放入画面中心并按摄像头 S1；录完后按回车：')

    while True:
        if camera.last_error is not None:
            raise RuntimeError(camera.last_error)
        camera.color.recognize()

        if camera.color.id is not None:
            print('匹配到颜色 ID:', camera.color.id)

        time.sleep_ms(50)
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
