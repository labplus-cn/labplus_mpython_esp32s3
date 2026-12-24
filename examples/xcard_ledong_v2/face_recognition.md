# 人脸识别

三个人脸数据空间的切换和隔离实机操作见 [人脸库切换测试](face_database_switch.md)。

运行 `face_recognition.py` 可读取当前场景的人脸数据并识别。修改文件顶部的 `WORKSPACE`，选择 `ONLINE`（自由创作与数据检测共用）或 `OFFLINE`（离线作品）。每个用户数据区最多保存两张人脸；唯一内置库的记录数由产品数据决定。

## 三个人脸数据空间

| 数据空间 | 示例配置 | 使用与覆盖规则 |
| --- | --- | --- |
| 唯一内置库 | `face_source=FACE_DATA_BUILTIN` | 在线、离线共用同一份只读数据；不能通过 `add_face()` 修改。 |
| 离线用户库 | `workspace=OFFLINE, face_source=FACE_DATA_USER` | 只供离线作品使用；重新录入只覆盖离线用户库。离线识别不能同时查询内置库。 |
| 在线用户库 | `workspace=ONLINE`，省略 `face_source` 或传 `FACE_DATA_USER` | 自由创作与数据检测共用；重新录入只覆盖在线用户库。 |

对应的三个存储空间配置如下。在线组合查询是读取选项，不会增加新的存储空间：

```python
# 离线作品：录入/查询离线用户库
camera.face_recognize_init(face_num=2, accuracy=80,
                           workspace=OFFLINE, face_source=FACE_DATA_USER)

# 离线作品：只查询共享内置库，不录入
camera.face_recognize_init(face_num=2, accuracy=80,
                           workspace=OFFLINE, face_source=FACE_DATA_BUILTIN)

# 自由创作与数据检测：共用在线用户库，face_source 默认 USER
camera.face_recognize_init(face_num=2, accuracy=80, workspace=ONLINE)
```

每次识别只查询所选空间。录入动作只写当前工作区用户库，不会更改唯一内置库。

离线作品必须在用户库和内置库中二选一，不能同时查询。示例默认选择用户库并在每次启动时按摄像头提示让两人分别按 S1 完成人脸标注，再回到主控终端按回车开始识别。重新录入会清空并覆盖当前场景的用户数据，不会影响另一场景或唯一内置库。将 `FACE_SOURCE` 改为 `FACE_DATA_BUILTIN` 后，示例只查询内置库且不录入。

自由创作和数据检测使用 `workspace=ONLINE`，可省略 `face_source`，驱动默认只查询在线用户库：

```python
camera.face_recognize_init(face_num=2, accuracy=80, workspace=ONLINE)
```

## 接口参数

| 参数 | 取值 | 说明 |
| --- | --- | --- |
| `face_num` | `1` 或 `2`；默认 `2` | 当前工作区用户库允许录入的人脸数量上限；可传 `1` 调低上限，只查询内置库时不生效。 |
| `accuracy` | 整数 `0..100`；示例传 `80` | 人脸匹配阈值。提高阈值会收紧匹配条件。 |
| `workspace` | `ONLINE=2` 或 `OFFLINE=1` | 选择用户录入数据区。自由创作和数据检测共用 `ONLINE`；离线作品使用独立的 `OFFLINE`。 |
| `face_source` | `FACE_DATA_USER=0` 或 `FACE_DATA_BUILTIN=1` | 可选参数。省略时默认 `FACE_DATA_USER`；指定 `FACE_DATA_BUILTIN` 时只查询唯一内置库。 |
| `REGISTER_FACES` | `True` / `False` | 示例开关。`True` 开始重新录入并覆盖所选工作区的人脸数据。 |

`face_num`、`accuracy`、`workspace` 和 `face_source` 由 `face_recognize_init(...)` 接收；调用 `fcr.add_face()` 开始录入，`fcr.recognize()` 更新识别结果。`add_face()` 只写当前工作区的用户库；`face_source=FACE_DATA_BUILTIN` 时禁止录入。

配套摄像头只有一个，驱动内部使用默认摄像头参数；示例不需要传 `choice`。

## 返回值

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `status` | `int` 或 `None` | `0` 表示未识别到人脸，`1` 表示检测到未标注人脸，`2` 表示识别到已标注人脸；`None` 表示尚无结果或结果超时。 |
| `id` | `int` 或 `None` | 已标注人脸编号；仅 `status == 2` 时有效，其他状态为 `None`。 |
| `max_score` | `float`、`int` 或 `None` | 人脸匹配相似度，范围 `0..1`；有人脸时为浮点数，无人脸回包或初始状态为 `None`，结果超时清除后为整数 `0`。应先判断 `status` 是否有效。 |
| `source` | `int` 或 `None` | 仅 `status == 2` 时有效；`0` 表示用户库，`1` 表示内置库。未命中或未检测到人脸时为 `None`。 |

`camera.fcr.recognize()` 的返回值类型为 `None`；识别结果通过上述属性读取。

人脸状态和已标注 ID 需连续 3 帧一致才回传。变化期间暂时没有新结果，主控可能短暂保留旧结果，之后会按结果超时清空。该连续帧数仍需设备现场评估。

完整调用流程见 [face_recognition.py](face_recognition.py)。识别请求发送后，结果属性由后台异步更新；刚发送请求时可能尚未收到新结果，或暂时保留上一帧。

人脸特征保存在 K210 摄像头中：在线自由创作与数据检测共用用户库，离线作品使用自己的用户库；唯一的内置人脸库只读，并由两种工作区共享。退出识别会释放运行资源，保留录入数据。

## 内置人脸数据库

内置人脸数据库只有一份，路径为 `/flash/xcard_face_builtin.txt`，由 K210 只读加载，供自由创作、数据检测和离线作品共享。它是人脸特征数据，也不会被录入或清空操作修改。在线用户库和离线作品用户库分别保存。

初始化参数 `face_source` 选择比对范围：

| 预留值 | 含义 | 录入行为 |
| --- | --- | --- |
| `FACE_DATA_USER` | 只查询当前工作区的用户录入库 | `fcr.add_face()` 写入当前工作区 |
| `FACE_DATA_BUILTIN` | 只查询唯一的内置人脸库 | 不允许录入或清空内置库 |
识别到已标注人脸时，`camera.fcr.source` 标明命中的库：`FACE_DATA_BUILTIN` 或 `FACE_DATA_USER`；`id` 是所选数据库内的编号，`max_score` 表示匹配概率。未标注或未检测到人脸时，来源和 ID 均为空。

最新默认 XCard 文件系统已包含两条内置人脸特征记录。使用 `FACE_DATA_BUILTIN` 需要支持人脸数据来源协议并已烧录对应文件系统的 K210 固件。文件缺失时按空库处理；旧固件不支持该协议时，主控会在初始化时报错。
