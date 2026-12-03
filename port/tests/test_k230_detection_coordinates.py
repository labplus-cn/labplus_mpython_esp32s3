"""K230 detection payload coordinate-key compatibility tests."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest


DRIVER = Path(__file__).parents[1] / "file_system/common/smartcamera_k230.py"
AI_DRIVER = Path(__file__).parents[1] / "file_system/common/lib/k230_ai/ai.py"


def load_normalizer():
    tree = ast.parse(DRIVER.read_text(encoding="utf-8"))
    normalizer = next((node for node in tree.body
                       if isinstance(node, ast.FunctionDef)
                       and node.name == "_normalize_detect_kmodel_result"), None)
    if normalizer is None:
        raise AssertionError("K230 driver must normalize detection coordinates to lowercase")
    namespace = {}
    exec(compile(ast.Module(body=[normalizer], type_ignores=[]), str(DRIVER), "exec"), namespace)
    return namespace[normalizer.name]


def load_detect_model():
    tree = ast.parse(AI_DRIVER.read_text(encoding="utf-8"))
    model = next(node for node in tree.body
                 if isinstance(node, ast.ClassDef) and node.name == "DetectMODEL")
    namespace = {
        "AI": {"DETECT_MODEL_MODE": (1, 2)},
        "AI_Uart_CMD_String": lambda **kwargs: None,
        "time": SimpleNamespace(sleep=lambda _: None),
    }
    exec(compile(ast.Module(body=[model], type_ignores=[]), str(AI_DRIVER), "exec"), namespace)
    return namespace["DetectMODEL"]


class DetectionCoordinatesTests(unittest.TestCase):
    def setUp(self):
        self.normalize = load_normalizer()

    def test_legacy_uppercase_keys_are_normalized_recursively(self):
        data = {
            "Coordinates": [1, 2, 30, 40],
            "results": [
                {"id": 2, "Coordinates": [3, 4, 20, 25]},
                {"id": 3},
            ],
        }

        result = self.normalize(data)

        self.assertEqual(result["coordinates"], [1, 2, 30, 40])
        self.assertNotIn("Coordinates", result)
        self.assertEqual(result["results"][0]["coordinates"], [3, 4, 20, 25])
        self.assertEqual(result["results"][1]["coordinates"], [1, 2, 30, 40])
        self.assertTrue(all("Coordinates" not in item for item in result["results"]))

    def test_lowercase_payload_is_preserved(self):
        data = {"coordinates": [5, 6, 70, 80], "results": [{"coordinates": [5, 6, 70, 80]}]}

        result = self.normalize(data)

        self.assertEqual(result["coordinates"], [5, 6, 70, 80])
        self.assertEqual(result["results"][0]["coordinates"], [5, 6, 70, 80])
        self.assertNotIn("Coordinates", result)
        self.assertNotIn("Coordinates", result["results"][0])

    def test_model_starts_with_lowercase_coordinates_key(self):
        model = load_detect_model()(uart=object(), param={})

        self.assertEqual(model.coordinates, [])
        self.assertEqual(model.result["coordinates"], [])
        self.assertNotIn("Coordinates", model.result)


if __name__ == "__main__":
    unittest.main()
