import importlib.util
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("priority_save_validate", HERE / "validate.py")
if _SPEC is None or _SPEC.loader is None:
    raise RuntimeError("could not load local validator")
validate = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(validate)


class PrioritySaveCaseViewsTest(unittest.TestCase):
    def test_full_case_scope_and_evidence_validation(self):
        result = validate.validate()
        self.assertEqual(result["case_count"], 14)
        self.assertEqual(result["savevar_count"], 11)
        self.assertEqual(result["corrupt_save_count"], 3)
        self.assertEqual(result["private_path_scan"], "passed")


if __name__ == "__main__":
    unittest.main()
