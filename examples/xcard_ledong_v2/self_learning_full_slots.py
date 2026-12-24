"""乐动掌控 2.0 测试摄像头自学习槽位全部占用。"""
from mpython import *
import time
from xcard_camera import XCardCamera, ONLINE, OFFLINE

WORKSPACE = OFFLINE  # 要与摄像头端准备的工作区一致
TIMEOUT_MS = 10000
EXPECTED = 'no safe save slot'

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
try:
    if not camera.connected:
        raise RuntimeError('摄像头连接失败：' + str(camera.last_error))
    if not camera.xcard_protocol_supported:
        raise RuntimeError('摄像头工作区协议未确认')
    camera.self_learning_classifier_init(class_num=2, training_photos=20,
                                         workspace=WORKSPACE)
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '自学习模式初始化未确认')
    print('发送开始训练命令，等待摄像头检查槽位')
    camera.slc.add_class_img()
    started = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), started) < TIMEOUT_MS:
        if camera.last_error is not None:
            print('摄像头错误:', camera.last_error, '模式:', camera.last_error_mode)
            if camera.last_error_mode == 6 and EXPECTED in camera.last_error:
                print('通过：训练前报告无安全槽，请核对摄像头文件指纹')
            else:
                print('未通过：收到其他错误')
            break
        if camera.slc.saved is True:
            print('未通过：意外收到保存成功')
            break
        time.sleep_ms(50)
    else:
        print('结果不确定：未收到错误，请检查连接、固件及测试准备')
finally:
    if camera.connected and camera.mode != 1:
        try:
            camera.stop()
        except Exception as error:
            print('退出未确认:', error)
