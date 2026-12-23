"""果蔬接口联调：0xC50000 当前为占位模型，正式果蔬模型后续替换。"""
from mpython import *
from xcard_camera import XCardCamera
import time

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))

try:
    print('当前使用占位模型，仅供接口联调；正式果蔬模型后续替换。')
    camera.kmodel_init(_komodel_path='0xC50000', width=192, height=192)
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '果蔬分类模式初始化未确认')

    while True:
        if camera.last_error is not None:
            raise RuntimeError(camera.last_error)
        camera.kpu_model.recognize()

        if camera.kpu_model.id is not None:
            print(
                '模型类别ID:', camera.kpu_model.id,
                '模型输出值:', camera.kpu_model.max_score
            )

        time.sleep_ms(50)
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
