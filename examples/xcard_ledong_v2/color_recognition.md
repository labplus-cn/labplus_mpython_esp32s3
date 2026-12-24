# 颜色识别

运行 `color_recognition.py` 可加载所选场景的颜色阈值并查询匹配 ID。`ONLINE` 为自由创作与数据检测共用的用户数据，支持录入；`OFFLINE` 为离线作品的只读内置数据。录入数量默认是 3，可通过 `COLOR_COUNT` 或 `add_color(num)` 调整为 1～3。

离线内置颜色数据目前为占位设计，K210 预留文件 `/flash/xcard_color_offline.txt`，产品阈值及部署方式后续确定。文件缺失或为空时，离线颜色模式初始化失败。离线内置数据不支持学生录入。

示例默认不录入。在 `ONLINE` 场景将 `RECORD_COLORS` 改为 `True` 会开始新录入，并清空在线旧记录。把目标颜色放在摄像头画面中心框内，按 S1 录入；一轮最多录入三种颜色。完成后可通过 `camera.color.id` 读取匹配结果，其取值见下表。

## 接口参数

| 参数 / 调用 | 取值 | 说明 |
| --- | --- | --- |
| `workspace` | `ONLINE=2` 或 `OFFLINE=1` | 选择自由创作/数据检测或离线作品的数据区。 |
| `camera.color.add_color(num=3)` | `num` 为整数 `1..3`，默认 `3` | 在线场景录入颜色数量；可传 `1` 或 `2` 调整。颜色编号按录入顺序从 `0` 开始。每次录入覆盖在线原有颜色。 |
| `camera.color.recognize()` | 无 | 请求更新颜色匹配结果。 |
| `RECORD_COLORS` | `True` / `False` | 示例开关；设为 `True` 才运行录入步骤。 |
| `COLOR_COUNT` | 整数 `1..3`；默认 `3` | 示例中的录入数量，传给 `add_color(num)`。 |

## 返回值

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `camera.color.id` | `int` 或 `None` | 已匹配颜色的编号，从 `0` 开始；没有匹配、尚未收到结果或结果过期时为 `None`。 |

`camera.color.recognize()` 的返回值类型为 `None`；识别结果通过 `camera.color.id` 读取。

颜色识别使用摄像头端 LAB 阈值，不占用 KPU 模型地址。颜色灯光、距离、背景都会影响匹配，建议使用固定照明和纯色卡验证。在线录入中断后的恢复能力尚未验证。

配套摄像头只有一个，驱动内部使用默认摄像头参数；示例不需要传 `choice`。

完整调用流程见 [color_recognition.py](color_recognition.py)。识别请求发送后，结果属性由后台异步更新；刚发送请求时可能尚未收到新结果，或暂时保留上一帧。

使用 `camera.switcher_mode(7)` 切回颜色识别前，须先成功调用 `camera.color_init(workspace=...)`；通用切换会沿用上次成功选择的工作区。需要更换工作区时，重新调用 `color_init(workspace=...)`。
