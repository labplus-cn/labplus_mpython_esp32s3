from mpython import *
import time
from xcard_camera import XCardCamera, ONLINE, OFFLINE

WORKSPACE = ONLINE
CLASS_NUM = 2              # 类别数，默认 2
TRAINING_PHOTOS = 20       # 训练样本数 20、30 或 40，另采 CLASS_NUM 张类别图片
TRAIN_NEW_MODEL = False    # True 会重新训练并覆盖当前场景分类器

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))
if not camera.xcard_protocol_supported:
    raise RuntimeError('摄像头工作区协议未确认，请更新 XCard 摄像头固件')

try:
    camera.self_learning_classifier_init(class_num=CLASS_NUM, training_photos=TRAINING_PHOTOS,
                                         workspace=WORKSPACE)
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '自学习分类模式初始化未确认')

    if TRAIN_NEW_MODEL:
        camera.slc.add_class_img()
        print('按摄像头提示用 S1 依次采集类别图片，再用 S2 采集训练样本。')
        while camera.slc.saved is not True:
            if camera.last_error is not None:
                raise RuntimeError(camera.last_error)
            time.sleep_ms(50)

    while True:
        if camera.last_error is not None:
            raise RuntimeError(camera.last_error)
        camera.slc.predict()

        if camera.slc.id is not None:
            print('类别 ID:', camera.slc.id,
                  '特征距离:', camera.slc.max_score)

        time.sleep_ms(50)
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
