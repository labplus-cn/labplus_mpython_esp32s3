"""Test the Ledong 2.0 adapter against the camera command implementation."""
import ast
import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

PORT = Path(__file__).resolve().parents[1]
K210_TESTS = PORT.parent.parent / 'k210-sipeed' / 'projects' / 'labplus' / 'tests'
sys.path.insert(0, str(K210_TESTS))
from test_mode_protocol_end_to_end import pair

MODULE = PORT / 'file_system' / 'labplus_Ledong_v2' / 'xcard_camera.py'
AI = PORT / 'file_system' / 'common' / 'lib' / 'k210_ai' / 'ai.py'


def setup_pair():
    host, camera, tx, rx, _ = pair('labplus_owl_xcard')
    host_env = host.__class__.uart_thread.__globals__
    ticks = iter(range(0, 1000000000, 50))
    host_env['time'].ticks_ms = lambda: next(ticks)
    camera_env = camera.__class__.uart_handle.__globals__
    camera_env['UNSUPPORTED_MODE_IDS'] = (2, 8, 10, 16, 20)
    camera_env['time'].ticks_ms = lambda: 0
    camera_env['time'].ticks_diff = lambda a, b: a - b
    classes = ('Face_recogization', 'Color_recognization',
               'Self_learning_classfier')
    tree = ast.parse(AI.read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name in classes:
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(AI), 'exec'), host_env)
    fake_base = types.ModuleType('smartcamera_new')
    fake_base.SmartCamera = host.__class__
    fake_base.Pin = host_env['Pin']
    fake_base.AI_Uart_CMD = host_env['AI_Uart_CMD']
    fake_base.time = host_env['time']
    for name in classes:
        setattr(fake_base, name, host_env[name])
    spec = importlib.util.spec_from_file_location('xcard_camera_test', MODULE)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {'smartcamera_new': fake_base}):
        spec.loader.exec_module(module)
    adapter = object.__new__(module.XCardCamera)
    adapter.__dict__.update(host.__dict__)
    adapter.xcard_protocol_supported = True
    return module, adapter, camera, camera_env, tx, rx


class AdapterTests(unittest.TestCase):
    def test_yolo_horse_label_matches_camera_class_order(self):
        host_tree = ast.parse(AI.read_text(encoding='utf-8'))
        labels = next(ast.literal_eval(node.value) for node in host_tree.body
                      if isinstance(node, ast.Assign) and any(
                          isinstance(target, ast.Name) and target.id == 'OBJ_TYPE'
                          for target in node.targets))
        camera_source = K210_TESTS.parent / 'builtin_py' / 'labplus_owl_xcard' / 'yolo_detect.py'
        camera_tree = ast.parse(camera_source.read_text(encoding='utf-8'))
        classes = next(ast.literal_eval(node.value) for node in ast.walk(camera_tree)
                       if isinstance(node, ast.Assign) and any(
                           isinstance(target, ast.Attribute) and target.attr == 'classes'
                           for target in node.targets))
        self.assertEqual(len(labels), len(classes))
        self.assertEqual(classes, labels)
        self.assertEqual(labels[12], '马')

    def test_capability_probe_and_unverified_camera_rejected(self):
        mod, host, camera, _, tx, _ = setup_pair()
        self.assertTrue(host._probe_xcard_protocol())
        self.assertEqual(tx.frames[-1][2:6], bytes((1, 1, 0xf9, 2)))
        host.xcard_protocol_supported = False
        previous = len(tx.frames)
        with self.assertRaisesRegex(RuntimeError, 'not confirmed'):
            host.color_init(workspace=mod.ONLINE)
        self.assertEqual(len(tx.frames), previous)

    def test_old_firmware_without_capability_is_not_treated_as_workspace_aware(self):
        mod, host, camera, _, tx, _ = setup_pair()
        original = camera._process_uart_frame
        def legacy_process(command):
            if command[3:6] == bytes((1, 0xf9, 2)):
                return
            return original(command)
        camera._process_uart_frame = legacy_process
        host.xcard_protocol_supported = host._probe_xcard_protocol()
        self.assertFalse(host.xcard_protocol_supported)
        previous = len(tx.frames)
        with self.assertRaisesRegex(RuntimeError, 'not confirmed'):
            host.face_recognize_init(workspace=mod.ONLINE)
        self.assertEqual(len(tx.frames), previous)

    def test_reconnect_invalidates_previous_capability_until_rechecked(self):
        mod, host, _, _, tx, _ = setup_pair()
        with patch.object(mod._base.SmartCamera, '_wait_for_ai_init_locked', return_value=True):
            self.assertTrue(host._wait_for_ai_init_locked())
        self.assertFalse(host.xcard_protocol_supported)
        before = len(tx.frames)
        with self.assertRaisesRegex(RuntimeError, 'not confirmed'):
            host._color_workspace_init(1, mod.ONLINE)
        self.assertEqual(len(tx.frames), before)

    def test_training_photo_choices_and_online_default(self):
        mod, host, _, env, _, _ = setup_pair()
        seen = []
        class Model:
            def __init__(self, **kw): seen.append(kw)
            def __del__(self): pass
        env['Self_learning_classifier'] = Model
        for count in (20, 30, 40):
            host.self_learning_classifier_init(training_photos=count)
            self.assertEqual(seen[-1]['sample_num'], count)
            self.assertEqual(seen[-1]['storage_path'], '/flash/xcard_slc_creative.classifier')
        with self.assertRaises(ValueError):
            host.self_learning_classifier_init(training_photos=25)
        with self.assertRaises(ValueError):
            host.self_learning_classifier_init(sample_num=19)
        host.self_learning_classifier_init(sample_num=20)
        self.assertEqual(seen[-1]['sample_num'], 20)
        host.self_learning_classifier_init(total_photos=30)
        self.assertEqual(seen[-1]['sample_num'], 30)

    def test_classifier_class_count_is_sent_for_both_workspaces(self):
        mod, host, _, env, tx, _ = setup_pair()
        seen = []
        class Model:
            def __init__(self, **kw): seen.append(kw)
            def __del__(self): pass
        env['Self_learning_classifier'] = Model
        for workspace in (mod.ONLINE, mod.OFFLINE):
            for count in (2, 3, 255):
                host.self_learning_classifier_init(class_num=count, workspace=workspace)
                frame = next(f for f in reversed(tx.frames) if f[2:5] == b'\x01\x06\x01')
                self.assertEqual(frame[5], count)
                self.assertEqual(frame[11], workspace)
                self.assertEqual(seen[-1]['class_num'], count)
                self.assertEqual(frame[-1], sum(frame[:-1]) & 255)
        for bad in (1, 0, 256, -1, True, 2.0, '2'):
            before = len(tx.frames)
            with self.assertRaises(ValueError):
                host.self_learning_classifier_init(class_num=bad)
            self.assertEqual(len(tx.frames), before)

    def test_generic_classifier_switch_preserves_last_workspace_and_count(self):
        mod, host, _, env, tx, _ = setup_pair()
        seen = []
        class Model:
            def __init__(self, **kw): seen.append(kw)
            def __del__(self): pass
        env['Self_learning_classifier'] = Model
        before = len(tx.frames)
        with self.assertRaisesRegex(RuntimeError, 'explicit workspace'):
            host.switcher_mode(6)
        self.assertEqual(len(tx.frames), before)

        for workspace, count, expected in (
                (mod.OFFLINE, 3, '/flash/xcard_slc_offline.classifier'),
                (mod.ONLINE, 4, '/flash/xcard_slc_creative.classifier')):
            host.self_learning_classifier_init(class_num=count, workspace=workspace)
            host.switcher_mode(6)
            frame = next(f for f in reversed(tx.frames) if f[2:5] == b'\x01\x06\x01')
            self.assertEqual((frame[5], frame[10], frame[11]), (count, 0xc7, workspace))
            self.assertEqual(seen[-1]['storage_path'], expected)

        host.xcard_protocol_supported = False
        before = len(tx.frames)
        with self.assertRaisesRegex(RuntimeError, 'not confirmed'):
            host.switcher_mode(6)
        self.assertEqual(len(tx.frames), before)

    def test_generic_color_switch_preserves_selected_workspace(self):
        mod, host, _, env, tx, _ = setup_pair()
        seen = []
        class Model:
            def __init__(self, **kwargs): seen.append(kwargs)
            def __del__(self): pass
        env['Color'] = Model
        before = len(tx.frames)
        with self.assertRaisesRegex(RuntimeError, 'call color_init'):
            host.switcher_mode(7)
        self.assertEqual(len(tx.frames), before)

        for workspace, expected, read_only in (
                (mod.OFFLINE, '/flash/xcard_color_offline.txt', True),
                (mod.ONLINE, '/flash/xcard_color_creative.txt', False)):
            host.color_init(workspace=workspace)
            host.switcher_mode(7)
            frame = next(f for f in reversed(tx.frames) if f[2:5] == b'\x01\x07\x01')
            self.assertEqual((frame[10], frame[11]), (0xc7, workspace))
            self.assertEqual(frame[-1], sum(frame[:-1]) & 255)
            self.assertEqual((seen[-1]['record_path'], seen[-1]['read_only']),
                             (expected, read_only))

        host.xcard_protocol_supported = False
        before = len(tx.frames)
        with self.assertRaisesRegex(RuntimeError, 'not confirmed'):
            host.switcher_mode(7)
        self.assertEqual(len(tx.frames), before)

    def test_failed_color_initialization_does_not_replace_workspace(self):
        mod, host, _, env, tx, _ = setup_pair()
        class Model:
            def __init__(self, **kwargs): pass
            def __del__(self): pass
        env['Color'] = Model
        host.color_init(workspace=mod.OFFLINE)
        def fail(**kwargs):
            raise RuntimeError('failed to load color')
        env['Color'] = fail
        with self.assertRaises(RuntimeError):
            host.color_init(workspace=mod.ONLINE)
        self.assertEqual(host._color_workspace, mod.OFFLINE)

    def test_real_initializers_send_workspace_to_camera(self):
        mod, host, camera, env, tx, _ = setup_pair()
        seen = []
        class Model:
            def __init__(self, **kw): seen.append(kw)
            def __del__(self): pass
        for name in ('Face_recognization', 'Color', 'Self_learning_classifier'):
            env[name] = Model
        host.face_recognize_init(workspace=mod.ONLINE)
        self.assertEqual(seen[-1]['record_path'], '/flash/xcard_face_creative.txt')
        host.color_init(workspace=mod.OFFLINE)
        self.assertEqual(seen[-1]['record_path'], '/flash/xcard_color_offline.txt')
        with self.assertRaisesRegex(RuntimeError, 'not supported'):
            host.qrcode_init(workspace=mod.ONLINE)
        host.self_learning_classifier_init(workspace=mod.OFFLINE)
        self.assertEqual(seen[-1]['storage_path'], '/flash/xcard_slc_offline.classifier')
        frames = [frame for frame in tx.frames if frame[2:5] in
                  (b'\x01\x05\x01', b'\x01\x07\x01', b'\x01\x06\x01')]
        self.assertEqual([(f[10], f[11]) for f in frames], [(0xc7, 2), (0xc7, 1), (0xc7, 1)])
        self.assertTrue(all(sum(f[:-1]) & 255 == f[-1] for f in frames))

    def test_face_states_and_stale_result(self):
        mod, host, _, _, _, _ = setup_pair()
        host.mode = 5
        host.fcr = types.SimpleNamespace(status=None, id=None, max_score=None)
        for data, expected in (([0, 0, 0], (0, None, None)),
                               ([1, 71, 0], (1, None, .71)),
                               ([2, 0, 93], (2, 0, .93))):
            frame = bytearray([0xbb, 0xaa, 1, 5, 3] + data + [0, 0, 0, 0])
            host._dispatch_uart_packet(frame)
            self.assertEqual((host.fcr.status, host.fcr.id, host.fcr.max_score), expected)
        host._clear_result()
        self.assertIsNone(host.fcr.status)
        self.assertIsNone(host.fcr.id)

    def test_face_database_selection_is_sent_to_camera(self):
        mod, host, _, env, tx, _ = setup_pair()
        seen = []
        class Model:
            def __init__(self, **kwargs): seen.append(kwargs)
            def __del__(self): pass
        env['Face_recognization'] = Model
        host.face_source_supported = True
        for source in (mod.FACE_DATA_USER, mod.FACE_DATA_BUILTIN):
            host.face_recognize_init(workspace=mod.OFFLINE, face_source=source)
            self.assertEqual(seen[-1]['face_source'], source)
            frame = next(f for f in reversed(tx.frames) if f[2:5] == b'\x01\x05\x01')
            self.assertEqual((frame[11], frame[12]), (mod.OFFLINE, source))
            self.assertEqual(sum(frame[:-1]) & 255, frame[-1])

    def test_face_sources_match_k210_workspace_and_response(self):
        for workspace_name in ('OFFLINE', 'ONLINE'):
            for source_name in ('FACE_DATA_USER', 'FACE_DATA_BUILTIN'):
                with self.subTest(workspace=workspace_name, source=source_name):
                    mod, host, camera, env, tx, _ = setup_pair()
                    selected = []
                    class Model:
                        def __init__(self, **kwargs): selected.append(kwargs)
                        def __del__(self): pass
                    env['Face_recognization'] = Model
                    host.xcard_protocol_supported = host._probe_xcard_protocol()
                    workspace, source = getattr(mod, workspace_name), getattr(mod, source_name)
                    host.face_recognize_init(workspace=workspace, face_source=source)
                    self.assertEqual(selected[-1]['face_source'], source)
                    suffix = 'offline' if workspace == mod.OFFLINE else 'creative'
                    self.assertEqual(selected[-1]['record_path'], '/flash/xcard_face_' + suffix + '.txt')
                    frame = next(f for f in reversed(tx.frames) if f[2:5] == b'\x01\x05\x01')
                    self.assertEqual(frame[10:13], bytes((0xc7, workspace, source)))
                    camera.AI_Uart_CMD(1, 5, 3, [2, 1, 88, source])
                    packet = host._read_uart_packet(control=True)
                    host._apply_uart_packet(packet)
                    self.assertEqual((host.fcr.status, host.fcr.id, host.fcr.max_score, host.fcr.source),
                                     (mod.FACE_REGISTERED, 1, .88, source))

    def test_classifier_save_event_and_bad_workspace(self):
        mod, host, _, _, _, _ = setup_pair()
        host.mode = 6
        host.slc = types.SimpleNamespace(saved=None)
        host._dispatch_uart_packet(bytearray([0xbb, 0xaa, 1, 6, 4, 1, 0, 0, 0, 0, 0, 0]))
        self.assertTrue(host.slc.saved)
        with self.assertRaises(ValueError):
            host.color_init(workspace=0)

    def test_color_limit_is_checked_before_sending_record_command(self):
        mod, host, _, env, tx, _ = setup_pair()
        class Model:
            def __init__(self, **kw): pass
            def __del__(self): pass
        env['Color'] = Model
        host.color_init(workspace=mod.ONLINE)
        before = len(tx.frames)
        for count in (0, 4, True):
            with self.assertRaises(ValueError):
                host.color.add_color(count)
        self.assertEqual(len(tx.frames), before)

    def test_stop_releases_camera_mode_and_allows_reinitialization(self):
        mod, host, camera, env, _, _ = setup_pair()
        class Model:
            def __init__(self, **kw): pass
            def __del__(self): pass
        env['Color'] = Model
        host.color_init(workspace=mod.ONLINE)
        self.assertTrue(host.stop())
        self.assertEqual((host.mode, camera.k210.mode), (1, 1))
        self.assertTrue(host.connected)
        host.color_init(workspace=mod.OFFLINE)
        self.assertEqual(camera.k210.mode, 7)

    def test_factory_status_and_sn_read_require_fresh_string_reply(self):
        _, host, camera, _, _, _ = setup_pair()
        host.mode = 99
        host.connected = True
        camera.AI_Uart_CMD_String(99, 1, [1, 0, 1], str_buf="['SN-42']")
        self.assertEqual(host.sn_read(), 'SN-42')

        camera.AI_Uart_CMD_String(99, 1, [0, 1, 1], str_buf="['SN-43']")
        self.assertEqual(host.factory_status(), {
            'button_a': 0, 'button_b': 1, 'sd': 1, 'sn': 'SN-43'})

    def test_factory_sn_write_waits_for_camera_confirmation(self):
        _, host, camera, _, tx, _ = setup_pair()
        host.mode = 99
        host.connected = True
        camera.k210.mode = 99
        camera.sn_write = lambda sn: str(sn)

        def exchange():
            frame = tx.frames[-1]
            if frame[2] == 0x02:
                camera.uart_handle()
                camera.AI_Uart_CMD_String(
                    99, 1, [1, 0, 1], str_buf=str([camera.tf_sn]))

        tx.on_write = exchange
        self.assertEqual(host.factory_write_sn('SN-100'), 'SN-100')
        self.assertEqual(camera.tf_sn, 'SN-100')
        self.assertEqual(tx.frames[-1][3:5], bytes((99, 1)))

    def test_factory_mode_commands_match_xcard_capabilities(self):
        _, host, _, _, tx, _ = setup_pair()
        tx.on_write = None
        host.mode = 99
        host.connected = True
        with self.assertRaisesRegex(RuntimeError, 'RGB LED unavailable'):
            host.factory_rgb(10, 20, 30)
        self.assertEqual(tx.frames, [])

        host.factory_light(0)
        self.assertEqual(tx.frames[-1][3:7], bytes((1, 0xFA, 4, 0)))
        with self.assertRaises(ValueError):
            host.factory_light(2)
        host.mode = 1
        host.connected = False
        with self.assertRaisesRegex(RuntimeError, 'not connected'):
            host.sn_read()

    def test_fruit_builtin_uses_fixed_model_address(self):
        _, host, camera, env, _, _ = setup_pair()
        addresses = []
        env['BUILTIN_TARGET_MODEL_ADDR'] = 0xC50000
        class Model:
            def __init__(self, **kw): addresses.append((kw['width'], kw['height']))
            def __del__(self): pass
        env['KPU_KMODEL'] = Model
        host.fruit_init()
        self.assertEqual(camera.k210.mode, 11)
        self.assertEqual(addresses, [(192, 192)])


if __name__ == '__main__':
    unittest.main()
