# 乐动掌控 2.0：XCard K210 摄像头工厂测试接口

本文适用于乐动掌控 2.0 的 `XCardCamera` 和配套 XCard 版 K210 固件。连接摄像头后，调用 `factory_init()` 进入工厂模式；这会退出当前识别模式。除 `factory_init()`、`sn_read()` 和 `factory_read_sn()` 外，以下工厂测试调用需要保持在工厂模式。

## 接口、参数与返回值

| 接口 | 参数 | 返回值与说明 |
| --- | --- | --- |
| `camera.factory_init()` | 无 | `bool`：成功返回 `True`，并已收到摄像头状态和 SN 帧；失败抛出异常。 |
| `camera.factory_status()` | 无 | `dict`：等待新状态帧，返回按键、SD 卡和 SN 信息，字段见下表；超时抛出 `RuntimeError`。 |
| `camera.factory_write_sn(sn='sn')` | `sn`：`str`，默认 `'sn'`，不能包含换行符。序列化后的 `str([sn]).encode('utf-8')` 不得超过 255 字节。 | `str`：写入摄像头 Flash 后，等待摄像头回传相同 SN 并返回。参数无效、写入失败或确认超时会抛出异常。此操作会覆盖已有 SN。 |
| `camera.factory_lcd()` | 无 | `None`：发送 LCD 色块测试命令，等待约 6.1 秒；不确认测试是否完成。 |
| `camera.factory_sensor()` | 无 | `None`：发送实时摄像头预览命令；预览持续到切换或退出工厂模式。 |
| `camera.factory_light(light=1)` | `light`：`int` 或 `bool`，只能为 `0` / `False`（关闭）或 `1` / `True`（打开），默认 `1`。 | `None`：发送板载 LED 控制命令，不等待执行确认。 |
| `camera.factory_led_test()` | 无 | `None`：发送板载 LED 闪测命令，等待约 3.2 秒；不确认测试是否完成。 |
| `camera.factory_rgb(r=0, g=0, b=0)` | `r`、`g`、`b`：RGB 参数，默认均为 `0`。 | XCard 摄像头不支持 RGB LED；在工厂模式调用会抛出 `RuntimeError`。 |
| `camera.stop()` | 无 | `bool`：成功退出当前模式并释放摄像头运行资源时返回 `True`；失败抛出异常。 |
| `camera.sn_read()` / `camera.factory_read_sn()` | 无 | `str`：返回 SN；未写入时为 `''`。普通模式不切换模式，工厂模式等待工厂状态帧。读取失败或超时抛出异常。普通模式需配套新版 K210 固件和主控驱动。 |

`factory_status()` 返回的字段：

| 字段 | 类型 | 含义 |
| --- | --- | --- |
| `button_a` | `int` | 摄像头 A / S1 按键状态：`1` 已按下，`0` 未按下。 |
| `button_b` | `int` | 摄像头 B / S2 按键状态：`1` 已按下，`0` 未按下。 |
| `sd` | `int` | `1` 表示进入工厂模式时 SD 卡检测通过，`0` 表示未通过；不是热插拔实时状态。检测会尝试在 SD 卡写入 `_sd.txt`。 |
| `sn` | `str` | 摄像头保存的 SN；未写入时为 `''`。 |

状态和确认帧等待超时、摄像头未连接或当前模式不符合要求时，接口会抛出 `RuntimeError`。`factory_write_sn()` 的类型或取值不合法时会抛出 `TypeError` 或 `ValueError`。显示和 LED 命令的固定等待时间不是设备执行结果确认。

## 单独调用示例

每个脚本可单独运行，默认使用 P1 / P0；工厂测试脚本会在结束时请求退出工厂模式。写入 SN 示例需要先填写实际设备编号。`factory_rgb()` 的示例用于展示设备不支持时的提示。

| 接口 | 示例 |
| --- | --- |
| `factory_init()` | [进入工厂模式](factory/factory_init.py) |
| `factory_status()` | [读取工厂状态](factory/factory_status.py) |
| `factory_write_sn()` | [写入 SN](factory/factory_write_sn.py) |
| `factory_lcd()` | [LCD 测试](factory/factory_lcd.py) |
| `factory_sensor()` | [摄像头预览](factory/factory_sensor.py) |
| `factory_light()` | [LED 开关](factory/factory_light.py) |
| `factory_led_test()` | [LED 闪测](factory/factory_led_test.py) |
| `factory_rgb()` | [RGB 不支持提示](factory/factory_rgb.py) |
| `stop()` | [退出工厂模式](factory/factory_stop.py) |
| `sn_read()` | [普通模式读取 SN](factory/sn_read.py) |
| `factory_read_sn()` | [工厂模式读取 SN](factory/factory_read_sn.py) |

## 工厂测试示例

```python
from mpython import *
from xcard_camera import XCardCamera

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError('摄像头连接失败：' + str(camera.last_error))

entered_factory = False
try:
    camera.factory_init()
    entered_factory = True
    status = camera.factory_status()
    print('S1:', status['button_a'], 'S2:', status['button_b'])
    print('SD 检测:', status['sd'], 'SN:', status['sn'])

    camera.factory_light(1)
    camera.factory_led_test()
    camera.factory_light(0)
    camera.factory_lcd()
    camera.factory_sensor()  # 退出工厂模式前保持预览
finally:
    if entered_factory and camera.connected:
        camera.stop()
```

此示例在请求预览后立即退出；如需观察预览，请在 `camera.factory_sensor()` 后按实际测试流程等待。示例不写入 SN；需要写入时，在工厂模式中调用 `camera.factory_write_sn('SN-001')`，并使用实际设备的 SN。

`camera.sn_read()` 和别名 `camera.factory_read_sn()` 可在连接成功后读取 SN，无须进入工厂模式。普通模式读取见 [SN 读取示例](factory/sn_read.py)；未写入 SN 时返回空字符串，旧版摄像头固件不支持普通模式读取时会超时。摄像头采集或训练期间可能不能及时处理请求，可在操作结束后重试。
