"""乐动掌控 2.0：检查在线录入与离线只读颜色数据。

在运行前核对 TX/RX 接线，并将 xcard_camera.py 放入掌控板文件系统。
根据实际接线修改 TX_PIN 和 RX_PIN；此处沿用项目中的 P1/P0 示例。
离线内置阈值尚未提供，部署后才可执行离线检查。
"""
from machine import Pin
import time
from xcard_camera import XCardCamera, ONLINE, OFFLINE

TX_PIN = Pin.P1
RX_PIN = Pin.P0


def wait_enter(message):
    input(message + ' 然后在终端按回车。')


def record_color(camera, workspace, color_name):
    camera.color_init(workspace=workspace)
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '颜色识别模式初始化未确认')
    print('准备录入', color_name)
    camera.color.add_color(1)
    wait_enter('将' + color_name + '放入中心框，按摄像头 S1，等待录入画面结束')
    camera.stop()


def read_color(camera, color_name):
    wait_enter('将' + color_name + '放入摄像头中心框')
    camera.color.recognize()
    # 等画面变化和旧帧排空，再等待一个新的识别回包。
    time.sleep_ms(1000)
    previous = camera._result_updated_at
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < 5000:
        if camera.last_error is not None:
            raise RuntimeError(camera.last_error)
        updated = camera._result_updated_at
        if updated is not None and updated != previous:
            result = camera.color.id
            print('检测结果:', result)
            return result
        time.sleep_ms(50)
    raise RuntimeError('等待颜色识别回包超时，请检查摄像头和串口')


def check(camera, workspace, expected_color, other_color):
    camera.color_init(workspace=workspace)
    if not camera.mode_init_confirmed:
        raise RuntimeError(camera.last_error or '颜色识别模式初始化未确认')
    if read_color(camera, expected_color) != 0:
        raise RuntimeError('已录入颜色没有匹配，请检查光线或重新标定')
    if read_color(camera, other_color) is not None:
        raise RuntimeError('另一种颜色也匹配，请更换颜色或检查阈值')
    camera.stop()


camera = XCardCamera(tx=TX_PIN, rx=RX_PIN)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))
if not camera.xcard_protocol_supported:
    raise RuntimeError('摄像头工作区协议未确认，请更新 XCard 摄像头固件')

try:
    action = input('输入 1 完整测试；输入 2 仅检查重启后保存的数据：')
    if action == '1':
        print('第一步：在线编程录入红色。')
        record_color(camera, ONLINE, '红色')
        print('第二步：验证在线数据，并记录离线内置绿色的识别 ID。')
        check(camera, ONLINE, '红色', '绿色')
        camera.color_init(workspace=OFFLINE)
        if not camera.mode_init_confirmed:
            raise RuntimeError(camera.last_error or '离线内置颜色数据未部署或初始化失败')
        before = read_color(camera, '产品内置的绿色')
        if before is None:
            raise RuntimeError('未识别到内置绿色，请检查数据和光线')
        camera.stop()
        print('第三步：仅在在线编程重新录入蓝色。')
        record_color(camera, ONLINE, '蓝色')
        check(camera, ONLINE, '蓝色', '红色')
        camera.color_init(workspace=OFFLINE)
        if not camera.mode_init_confirmed:
            raise RuntimeError(camera.last_error or '离线颜色模式初始化失败')
        if read_color(camera, '产品内置的绿色') != before:
            raise RuntimeError('离线内置颜色的识别结果变化，请检查光线和数据')
        camera.stop()
        print('切换与覆盖检查完成。重启后运行本程序并输入 2 检查持久化。')
    elif action == '2':
        check(camera, ONLINE, '蓝色', '绿色')
        camera.color_init(workspace=OFFLINE)
        if not camera.mode_init_confirmed:
            raise RuntimeError(camera.last_error or '离线内置颜色数据未部署或初始化失败')
        print('请对照重启前记录的离线绿色 ID:', read_color(camera, '产品内置的绿色'))
        camera.stop()
    else:
        raise ValueError('请输入 1 或 2')
finally:
    if camera.connected and camera.mode != 1:
        camera.stop()
