from mpython import *
import time
from xcard_camera import (XCardCamera, ONLINE, OFFLINE, FACE_DATA_USER,
                          FACE_DATA_BUILTIN, FACE_REGISTERED)

# 每次运行选择一个库：ONLINE/USER、OFFLINE/USER 或 OFFLINE/BUILTIN。
WORKSPACE = OFFLINE
FACE_SOURCE = FACE_DATA_USER
REGISTER = False  # True 会清空并重新录入当前用户库，内置库只能设为 False
FACE_COUNT = 1     # 录入人数：1 或 2

if REGISTER and FACE_SOURCE == FACE_DATA_BUILTIN:
    raise ValueError('内置库只读，不能录入')

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
try:
    if not camera.connected:
        raise RuntimeError('摄像头连接失败：' + str(camera.last_error))
    if not camera.xcard_protocol_supported:
        raise RuntimeError('摄像头工作区协议未确认')
    camera.face_recognize_init(face_num=FACE_COUNT, workspace=WORKSPACE,
                               face_source=FACE_SOURCE)
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '人脸模式初始化未确认')
    if REGISTER:
        camera.fcr.add_face()
        input('按摄像头提示用 S1 完成录入，结束后按回车：')
    while True:
        if camera.last_error is not None:
            raise RuntimeError(camera.last_error)
        camera.fcr.recognize()
        if camera.fcr.status is not None:
            print('状态:', camera.fcr.status, 'ID:', camera.fcr.id,
                  '来源:', camera.fcr.source if camera.fcr.status == FACE_REGISTERED else None,
                  '相似度:', camera.fcr.max_score)
        time.sleep_ms(100)
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
