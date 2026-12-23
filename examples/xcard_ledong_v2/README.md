# ESP32-S3 / 乐动掌控 2.0：XCard K210 摄像头示例

本目录属于 `labplus_mpython_esp32s3` 项目，提供乐动掌控 2.0 调用 XCard K210 摄像头固件的 Python 示例。它和 XCard 项目的 `ai_camera.AICamera` 是两套主控 API：这里使用 `XCardCamera`（扩展 `smartcamera_new.SmartCamera`），按模型初始化后调用 `recognize()` / `predict()` 并读取对象属性；XCard 的 `AICamera` 则使用 `connect()`、`set_mode()`、`recognize()` 和 `poll()`。两者任务逻辑相近，但接口不能混用。

## 运行前准备

1. 摄像头烧录 XCard 版 K210 固件。ESP32-S3 项目固件文件系统提供 `smartcamera_new.py`、`common/lib/k210_ai/` 和 `xcard_camera.py`。
2. 按实物接线设置 TX/RX。下例使用掌控板 TX=`P1`、RX=`P0`，串口波特率由驱动配置为 1152000。
3. 每个脚本中的 `WORKSPACE` 只对人脸、颜色和自学习录入数据有效：`ONLINE` 为自由创作/数据检测，`OFFLINE` 为离线作品。每种场景每项功能保留最近一套数据；重新录入会覆盖对应场景。
4. 在掌控板运行某一个 `.py` 脚本。示例是常驻识别循环，按掌控板运行环境的停止操作结束。

配套摄像头只有一个，`choice` 由驱动内部默认，不需要在作品代码里设置。

## 工厂测试接口

工厂接口由 `XCardCamera` 继承提供。先调用 `camera.factory_init()` 进入工厂模式；成功返回表示主控已收到摄像头状态和 SN 帧。接口如下：

| 调用 | 行为与返回 |
| --- | --- |
| `camera.factory_status()` | 等待新状态帧，返回含 `button_a`、`button_b`、`sd`、`sn` 的字典；状态值为 `0` 或 `1`，`sn` 为字符串。 |
| `camera.sn_read()` | 等待新状态帧并返回 SN 字符串；也可使用别名 `factory_read_sn()`。 |
| `camera.factory_write_sn('SN-001')` | 写入 Flash 并等待摄像头回传相同 SN，成功时返回该字符串；超时或摄像头报错会抛出异常。 |
| `camera.factory_lcd()` | 运行完整 LCD 色块测试，约 6 秒后返回。 |
| `camera.factory_sensor()` | 开始实时摄像头预览；退出工厂模式后停止。 |
| `camera.factory_light(0)` / `camera.factory_light(1)` | 关闭 / 打开板载 LED。 |
| `camera.factory_led_test()` | 运行摄像头端 LED 闪测，约 3 秒后返回。 |
| `camera.factory_rgb(...)` | XCard 没有 RGB LED，调用会抛出 `RuntimeError`。 |

除 `factory_init()` 外，其余工厂测试接口要求当前仍处于工厂模式。退出可调用 `camera.stop()`。

需要在线/离线数据选择的人脸、颜色和自学习示例使用以下扩展类：

```python
from machine import Pin
from xcard_camera import XCardCamera, ONLINE, OFFLINE

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError(camera.last_error)
if not camera.xcard_protocol_supported:
    raise RuntimeError('摄像头协议未确认，请检查接线并更新摄像头固件')
```

## 六种模型功能及主控接口

| 中文功能名称 | 主控调用接口 | 示例 | 参数与结果说明 |
| --- | --- | --- | --- |
| 20 类物体识别 | `yolo_detect_init()` → `yolo_detect.recognize()` | [示例](yolo_20_objects.py) | [说明](yolo_20_objects.md) |
| 人脸识别 | `face_recognize_init(face_num, accuracy, workspace)` → `fcr.add_face()` / `fcr.recognize()` | [示例](face_recognition.py) | [说明](face_recognition.md) |
| CNN 手写数字识别 | `cnn_mnist_init()` → `cnn_mnist.recognize()` | [示例](cnn_digits.py) | [说明](cnn_digits.md) |
| 颜色识别 | `color_init(workspace)` → `color.add_color(num)` / `color.recognize()` | [示例](color_recognition.py) | [说明](color_recognition.md) |
| 果蔬分类接口（当前为占位模型） | `kmodel_init(_komodel_path='0xC50000', width, height)` → `kpu_model.recognize()` | [示例](fruit_classifier.py) | [说明](fruit_classifier.md) |
| 自学习二分类 | `self_learning_classifier_init(class_num=2, training_photos, workspace)` → `slc.add_class_img()` / `slc.predict()` | [示例](self_learning_binary.py) | [说明](self_learning_binary.md) |

每个脚本都会检查摄像头连接；使用工作区的人脸、颜色和自学习示例还会检查 XCard 工作区协议。六个示例退出时在连接有效的情况下调用 `camera.stop()`，请求摄像头释放运行资源并保留已保存数据。识别请求只负责发送指令，结果由后台接收并更新属性；读取到的是最近一次结果，可能尚未收到新回包或暂时保留上一帧，不能把一次读取当成此次请求已完成。

`workspaces_color_test.py` 是两套颜色数据隔离验证脚本，不属于六种模型功能清单。
