# 摄像头 MAC 地址读取

连接后调用 `camera.mac_read()`，返回大写冒号分隔的 MAC 字符串。读取时保留当前识别模式。UID 读取失败、无效或串口超时时抛出 `RuntimeError`。

```python
from mpython import *
from xcard_camera import XCardCamera

camera = XCardCamera(tx=Pin.P1, rx=Pin.P0)
if not camera.connected:
    raise RuntimeError(camera.last_error)
print('MAC:', camera.mac_read())
```

K210 根据芯片 UID 派生本地管理单播地址，无需创建或读取 MAC 文件。同一 UID 在派生规则不变时得到相同地址。
