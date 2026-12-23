from mpython import *
from xcard_camera import XCardCamera
import time

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))

try:
    camera.yolo_detect_init()
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '20 类物体识别模式初始化未确认')

    while True:
        if camera.last_error is not None:
            raise RuntimeError(camera.last_error)
        camera.yolo_detect.recognize()

        if camera.yolo_detect.id is not None:
            object_id = camera.yolo_detect.id
            names = camera.yolo_detect.category_list
            name = names[object_id] if object_id < len(names) else '未知类别'
            print(
                '物体:', name,
                '类别ID:', object_id,
                '分数:', camera.yolo_detect.max_score,
                '数量:', camera.yolo_detect.objnum
            )

        time.sleep_ms(50)
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
