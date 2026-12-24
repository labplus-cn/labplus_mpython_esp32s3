"""乐动掌控 2.0 与 XCard 版 K210 摄像头的测试接口。

依赖同一固件中的 smartcamera_new 和 lib/k210_ai。仅适用于支持作品
类型和人脸三态协议的 XCard 版摄像头固件。
"""
import smartcamera_new as _base

OFFLINE = 1
CREATIVE = 2
ONLINE = CREATIVE
DATA_DETECTION = ONLINE
FACE_NO_FACE = 0
FACE_UNREGISTERED = 1
FACE_REGISTERED = 2
FACE_DATA_USER = 0
FACE_DATA_BUILTIN = 1
_WORKSPACE_MARKER = 0xC7


def _check_workspace(workspace):
    if type(workspace) is not int or workspace not in (OFFLINE, CREATIVE):
        raise ValueError('workspace must be OFFLINE or CREATIVE')
    return workspace


def _check_face_source(face_source):
    if type(face_source) is not int or face_source not in (
            FACE_DATA_USER, FACE_DATA_BUILTIN):
        raise ValueError('face_source must be FACE_DATA_USER or FACE_DATA_BUILTIN')
    return face_source


class _WorkspaceUART:
    """Add workspace and optional face source to an initialization frame."""
    def __init__(self, uart, mode, workspace, face_source=None):
        self._uart = uart
        self._mode = mode
        self._workspace = _check_workspace(workspace)
        self._face_source = (None if face_source is None
                             else _check_face_source(face_source))

    def write(self, data):
        if (len(data) == 14 and data[0] == 0xAA and data[1] == 0xBB
                and data[2] == 1 and data[3] == self._mode and data[4] == 1):
            packet = bytearray(data)
            packet[10] = _WORKSPACE_MARKER
            packet[11] = self._workspace
            if self._mode == 5 and self._face_source is not None:
                packet[12] = self._face_source
            packet[13] = sum(packet[:13]) & 0xff
            data = bytes(packet)
        return self._uart.write(data)


class _WorkspaceClassifier(_base.Self_learning_classfier):
    def __init__(self, uart, class_num, sample_num, choice, threshold):
        self.saved = None
        super().__init__(uart, class_num=class_num, sample_num=sample_num,
                         choice=choice, threshold=threshold)

    def add_class_img(self):
        self.saved = None
        return super().add_class_img()


class _WorkspaceColor(_base.Color_recognization):
    def add_color(self, num=3):
        if type(num) is not int or not 1 <= num <= 3:
            raise ValueError('num must be between 1 and 3')
        return super().add_color(num)


class _WorkspaceFaceRecognition:
    def __init__(self, uart, face_num, accuracy, choice, face_source):
        object.__setattr__(self, 'face_source', _check_face_source(face_source))
        object.__setattr__(self, 'status', None)
        object.__setattr__(self, 'source', None)
        object.__setattr__(self, '_model', _base.Face_recogization(
            uart, face_num=face_num, accuracy=accuracy, choice=choice))

    def __getattr__(self, name):
        return getattr(self._model, name)

    def __setattr__(self, name, value):
        if name in ('face_source', 'status', 'source', '_model'):
            object.__setattr__(self, name, value)
        else:
            setattr(self._model, name, value)

    def add_face(self):
        if self.face_source == FACE_DATA_BUILTIN:
            raise RuntimeError('built-in face database is read-only')
        return self._model.add_face()


class XCardCamera(_base.SmartCamera):
    """复用串口和模式管理，增加作品数据区及人脸数据来源选择。"""

    def __init__(self, rx=_base.Pin.P15, tx=_base.Pin.P16):
        self.xcard_protocol_supported = False
        self.face_source_supported = False
        super().__init__(rx=rx, tx=tx)

    def _wait_for_ai_init_locked(self):
        # Reconnection may reach a different camera: discard the old capability.
        self.xcard_protocol_supported = False
        self.face_source_supported = False
        return super()._wait_for_ai_init_locked()

    def wait_for_ai_init(self):
        connected = super().wait_for_ai_init()
        if connected:
            self.xcard_protocol_supported = self._probe_xcard_protocol()
        return connected

    def _probe_xcard_protocol(self):
        if not self._control_guard.acquire(False):
            raise RuntimeError('camera control is busy')
        if self.lock:
            self._control_guard.release()
            raise RuntimeError('camera control is busy')
        self.lock = True
        self.face_source_supported = False
        try:
            nonce = self._next_mode_nonce()
            for _ in range(3):
                _base.AI_Uart_CMD(self.uart, 1, 1, 0xF9, [2, nonce])
                for _ in range(20):
                    packet = self._read_uart_packet(control=True)
                    while packet is not None:
                        if (len(packet) >= 12 and packet[2] == 1 and packet[3] == 1
                                and packet[4] == 0xF9 and packet[5] == 2
                                and packet[7] == nonce):
                            self.face_source_supported = len(packet) > 8 and packet[8] == 1
                            return packet[6] == 1
                        packet = self._read_uart_packet(control=True)
                    _base.time.sleep_ms(50)
            return False
        finally:
            self.lock = False
            self._control_guard.release()

    def _require_xcard_protocol(self):
        if not getattr(self, 'xcard_protocol_supported', False):
            raise RuntimeError('camera workspace protocol not confirmed; update camera firmware')

    def factory_rgb(self, r=0, g=0, b=0):
        self._require_factory_mode()
        raise RuntimeError('RGB LED unavailable on XCard camera')

    def _workspace_uart(self, mode, workspace, face_source=None):
        return _WorkspaceUART(self._mode_uart(), mode, workspace, face_source)

    def _face_workspace_init(self, count, accuracy, choice, workspace, face_source):
        self._require_xcard_protocol()
        face_source = _check_face_source(face_source)
        if face_source != FACE_DATA_USER and not getattr(self, 'face_source_supported', False):
            raise RuntimeError('camera face data-source protocol not confirmed; update camera firmware')
        model = _WorkspaceFaceRecognition(
            self._workspace_uart(5, workspace, face_source),
            face_num=count, accuracy=accuracy, choice=choice, face_source=face_source)
        self._store_mode_object('fcr', model)
        self.mode = 5
        self._face_parameters = (count, accuracy, workspace, face_source)

    def face_recognize_init(self, face_num=2, accuracy=80, choice=1,
                            workspace=ONLINE, face_source=FACE_DATA_USER):
        _check_workspace(workspace)
        _check_face_source(face_source)
        self._require_xcard_protocol()
        if not isinstance(face_num, int) or not 1 <= face_num <= 2:
            raise ValueError('face_num must be 1 or 2')
        if not isinstance(accuracy, int) or not 0 <= accuracy <= 100:
            raise ValueError('accuracy must be between 0 and 100')
        if face_source != FACE_DATA_USER and not getattr(self, 'face_source_supported', False):
            raise RuntimeError('camera face data-source protocol not confirmed; update camera firmware')
        return self._switch_to_initializer(5, '_face_workspace_init',
                                           (face_num, accuracy, choice, workspace, face_source))

    def _prepare_mode_init(self, mode, choice):
        if mode == 7:
            workspace = getattr(self, '_color_workspace', None)
            if workspace is None:
                raise RuntimeError('call color_init before switching to color mode')
            if type(choice) is not int or not 0 <= choice <= 255:
                raise ValueError('camera choice must be a byte')
            self._require_xcard_protocol()
            _check_workspace(workspace)
            return '_color_workspace_init', (choice, workspace)
        if mode == 6:
            parameters = getattr(self, '_classifier_workspace_parameters', None)
            if parameters is None:
                raise RuntimeError('initialize classifier with an explicit workspace first')
            if type(choice) is not int or not 0 <= choice <= 255:
                raise ValueError('camera choice must be a byte')
            self._require_xcard_protocol()
            count, samples, threshold, workspace = parameters
            _check_workspace(workspace)
            return '_classifier_workspace_init', (count, samples, threshold, choice, workspace)
        if mode == 5:
            count, accuracy, workspace, face_source = getattr(
                self, '_face_parameters', (2, 80, ONLINE, FACE_DATA_USER))
            if type(count) is not int or not 1 <= count <= 2:
                raise ValueError('face_num must be 1 or 2')
            if type(accuracy) is not int or not 0 <= accuracy <= 100:
                raise ValueError('accuracy must be between 0 and 100')
            _check_workspace(workspace)
            _check_face_source(face_source)
            return '_face_workspace_init', (count, accuracy, choice, workspace, face_source)
        return super()._prepare_mode_init(mode, choice)

    def _color_workspace_init(self, choice, workspace):
        self._require_xcard_protocol()
        self._store_mode_object('color', _WorkspaceColor(
            self._workspace_uart(7, workspace), choice=choice))
        self.mode = 7

    def color_init(self, choice=1, workspace=ONLINE):
        _check_workspace(workspace)
        self._require_xcard_protocol()
        result = self._switch_to_initializer(7, '_color_workspace_init', (choice, workspace))
        self._color_workspace = workspace
        return result

    def qrcode_init(self, choice=1, workspace=ONLINE):
        raise RuntimeError('QR code mode is not supported by XCard camera firmware')

    def _classifier_workspace_init(self, count, samples, threshold, choice, workspace):
        self._require_xcard_protocol()
        model = _WorkspaceClassifier(self._workspace_uart(6, workspace),
                                     count, samples, choice, threshold)
        self._store_mode_object('slc', model)
        self.mode = 6
        self.slc_parameter = [count, samples, threshold, choice]

    def self_learning_classifier_init(self, class_num=2, sample_num=20,
                                      threshold=6, choice=1, workspace=ONLINE,
                                      total_photos=None, training_photos=None):
        _check_workspace(workspace)
        self._require_xcard_protocol()
        if type(class_num) is not int or not 2 <= class_num <= 255:
            raise ValueError('class_num must be an integer from 2 to 255')
        if total_photos is not None:
            if training_photos is not None and training_photos != total_photos:
                raise ValueError('training_photos and total_photos disagree')
            if training_photos is None:
                training_photos = total_photos
        if training_photos is not None:
            if type(training_photos) is not int or training_photos not in (20, 30, 40):
                raise ValueError('training_photos must be 20, 30 or 40')
            sample_num = training_photos
        if type(sample_num) is not int or sample_num not in (20, 30, 40):
            raise ValueError('sample_num must be 20, 30 or 40')
        self._validate_slc_threshold(threshold)
        result = self._switch_to_initializer(6, '_classifier_workspace_init',
                                             (class_num, sample_num, threshold, choice, workspace))
        self._classifier_workspace_parameters = (class_num, sample_num, threshold, workspace)
        return result

    def fruit_init(self, choice=1, width=192, height=192):
        if (type(width) is not int or type(height) is not int
                or width != 192 or height != 192):
            raise ValueError('current placeholder model requires a 192x192 input window')
        return self.kmodel_init(choice, '0xC50000', width, height)

    def _apply_uart_packet(self, packet):
        if (not self.lock and packet is not None and len(packet) >= 12
                and packet[2] == 1 and self.mode == 5
                and packet[3] == 5 and packet[4] == 3):
            status = packet[5]
            if status not in (FACE_NO_FACE, FACE_UNREGISTERED, FACE_REGISTERED):
                self._clear_result()
                return
            self.fcr.status = status
            self.fcr.id = packet[6] if status == FACE_REGISTERED else None
            self.fcr.max_score = (packet[7] / 100 if status == FACE_REGISTERED
                                  else packet[6] / 100 if status == FACE_UNREGISTERED else None)
            source = packet[8] if status == FACE_REGISTERED and len(packet) > 8 else FACE_DATA_USER
            if status == FACE_REGISTERED and source not in (FACE_DATA_USER, FACE_DATA_BUILTIN):
                self._clear_result()
                return
            self.fcr.source = source if status == FACE_REGISTERED else None
            return
        if (not self.lock and packet is not None and len(packet) >= 12
                and packet[2] == 1 and self.mode == 6
                and packet[3] == 6 and packet[4] == 4 and packet[5] == 1):
            self.slc.saved = True
            return
        return super()._apply_uart_packet(packet)

    def _clear_result(self):
        model = getattr(self, 'fcr', None) if self.mode == 5 else None
        super()._clear_result()
        if model is not None:
            model.status = None
            model.source = None

    def stop(self):
        """退出识别并释放摄像头运行资源，保留摄像头数据。"""
        if not self._control_guard.acquire(False):
            raise RuntimeError('camera control is busy')
        if self.lock:
            self._control_guard.release()
            raise RuntimeError('camera control is busy')
        self.lock = True
        try:
            if not self.connected:
                raise RuntimeError('camera connection needs recovery')
            old_mode = self.mode
            self._invalidate_mode_uart()
            self._request_mode_exit(old_mode)
            self._clear_result()
            self._invalidate_mode_objects()
            self.connected = True
            return True
        except Exception:
            self._invalidate_mode_objects()
            raise
        finally:
            self.lock = False
            self._control_guard.release()
