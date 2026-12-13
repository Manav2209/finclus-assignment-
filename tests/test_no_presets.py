import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
DECISION_DIRS = ("core", "agents", "swarm", "synthetic")
FORBIDDEN = ("happy", "refuse", "preset", "band_d", "timeout_case")


class NoPresetsInDecisionCode(unittest.TestCase):
    def test_preset_names_never_appear_in_decision_code(self):
        hits = []
        for d in DECISION_DIRS:
            for path in (ROOT / d).rglob("*.py"):
                text = path.read_text(encoding="utf-8").lower()
                for word in FORBIDDEN:
                    if word in text:
                        hits.append(f"{path.relative_to(ROOT)}: {word}")
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
