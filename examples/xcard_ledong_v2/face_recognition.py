from mpython import *
import time
from xcard_camera import (
    XCardCamera, ONLINE, OFFLINE,
    FACE_NO_FACE, FACE_UNREGISTERED, FACE_REGISTERED,
    FACE_DATA_USER, FACE_DATA_BUILTIN, FACE_DATA_BOTH
)

# 三个空间的选择示例：
# 1) 离线用户库：OFFLINE + USER；录入只覆盖离线用户库。
# 2) 离线内置库：OFFLINE + BUILTIN；只读，不调用 add_face()。
# 3) 在线用户库：ONLINE + USER；自由创作和数据检测共用此库。
# FACE_DATA_BOTH 只用于 ONLINE 的可选合并查询；add_face() 仍只写在线用户库。
WORKSPACE = OFFLINE
FACE_SOURCE = FACE_DATA_USER
REGISTER_FACES = True  # 用户库配置时重新录入；切换到 BUILTIN 后设为 False

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))
if not camera.xcard_protocol_supported:
    raise RuntimeError('摄像头工作区和人脸三态协议未确认，请更新 XCard 摄像头固件')

try:
    camera.face_recognize_init(face_num=2, accuracy=80, workspace=WORKSPACE,
                               face_source=FACE_SOURCE)
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '人脸识别模式初始化未确认')

    if REGISTER_FACES:
        camera.fcr.add_face()
        input('按摄像头提示用 S1 录入两张人脸；完成后按回车开始识别：')

    while True:
        if camera.last_error is not None:
            raise RuntimeError(camera.last_error)
        camera.fcr.recognize()

        if camera.fcr.status == FACE_NO_FACE:
            print('未识别到人脸')
        elif camera.fcr.status == FACE_UNREGISTERED:
            print('识别到未标注人脸，概率:', camera.fcr.max_score)
        elif camera.fcr.status == FACE_REGISTERED:
            source_name = ('内置库' if camera.fcr.source == FACE_DATA_BUILTIN
                           else '用户库')
            print('识别到已标注人脸，来源:', source_name,
                  'ID:', camera.fcr.id,
                  '概率:', camera.fcr.max_score)

        time.sleep_ms(50)
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
