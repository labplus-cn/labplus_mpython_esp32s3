from mpython import *
import time
from xcard_camera import (
    XCardCamera, ONLINE, OFFLINE,
    FACE_NO_FACE, FACE_UNREGISTERED, FACE_REGISTERED
)

WORKSPACE = ONLINE       # 改为 OFFLINE 测试离线作品数据
REGISTER_FACES = False   # True 会覆盖当前场景的人脸数据

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))
if not camera.xcard_protocol_supported:
    raise RuntimeError('摄像头工作区和人脸三态协议未确认，请更新 XCard 摄像头固件')

try:
    camera.face_recognize_init(face_num=2, accuracy=80, workspace=WORKSPACE)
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
            print('识别到未标注人脸，相似度:', camera.fcr.max_score)
        elif camera.fcr.status == FACE_REGISTERED:
            print('识别到已标注人脸，ID:', camera.fcr.id,
                  '相似度:', camera.fcr.max_score)

        time.sleep_ms(50)
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
