# 颜色识别

运行 `color_recognition.py` 可加载当前场景保存的颜色阈值并查询匹配 ID。把 `WORKSPACE` 设为 `ONLINE` 或 `OFFLINE`，即可分别读写在线编程/数据检测或离线作品的数据。`COLOR_COUNT` 范围为 1～3。

默认不录入。将 `RECORD_COLORS` 改为 `True` 会开始一次新录入，并清空当前场景旧的颜色记录。把目标颜色放在摄像头画面中心框内，按 S1 录入；一轮最多录入三种颜色。完成后可通过 `camera.color.id` 读取匹配结果，其取值见下表。

## 接口参数

| 参数 / 调用 | 取值 | 说明 |
| --- | --- | --- |
| `workspace` | `ONLINE=2` 或 `OFFLINE=1` | 选择自由创作/数据检测或离线作品的数据区。 |
| `camera.color.add_color(num)` | `num` 为整数 `1..3` | 录入颜色数量；颜色编号按录入顺序从 `0` 开始。每次录入覆盖所选工作区原有颜色。 |
| `camera.color.recognize()` | 无 | 请求更新颜色匹配结果。 |
| `RECORD_COLORS` | `True` / `False` | 示例开关；设为 `True` 才运行录入步骤。 |
| `COLOR_COUNT` | 整数 `1..3` | 示例中的录入数量，传给 `add_color(num)`。 |

## 返回值

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `camera.color.id` | `int` 或 `None` | 已匹配颜色的编号，从 `0` 开始；没有匹配、尚未收到结果或结果过期时为 `None`。 |

`camera.color.recognize()` 的返回值类型为 `None`；识别结果通过 `camera.color.id` 读取。

颜色识别使用摄像头端 LAB 阈值，不占用 KPU 模型地址。颜色灯光、距离、背景都会影响匹配，建议使用固定照明和纯色卡验证。重新录入或录入中断只影响当前场景，且中断恢复能力尚未验证。

配套摄像头只有一个，驱动内部使用默认摄像头参数；示例不需要传 `choice`。

完整调用流程见 [color_recognition.py](color_recognition.py)。识别请求发送后，结果属性由后台异步更新；刚发送请求时可能尚未收到新结果，或暂时保留上一帧。
