import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from main import verify_p15


class RecoveryTest(unittest.TestCase):
    def test_inventory_in_a_separate_directory(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        inventory = root / "docs" / "0DAI-BASELINE-P15.md"
        inventory.parent.mkdir()
        model = Path("models/language/cpython-v1")
        corpus = Path("datasets/cpython-3.13-split-v1")
        files = [model / "evaluation.json"]
        files.extend(model / variant / name for variant in ("base", "large")
                     for name in ("best.pt", "last.pt", "metrics.jsonl"))
        files.extend(corpus / name for name in
                     ("corpus.db", "manifest.jsonl", "tokenizer.json", "tokenizer_meta.json"))
        rows = []
        for path in files:
            data = path.as_posix().encode("utf-8")
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(data)
            rows.append(f"{hashlib.sha256(data).hexdigest()}  {path.as_posix()}")
        inventory.write_text("\n".join(rows), encoding="utf-8")
        self.assertEqual(verify_p15(root), 11)
        (root / files[0]).write_bytes(b"cambio")
        with self.assertRaisesRegex(ValueError, "evaluation.json"):
            verify_p15(root)
        inventory.write_text("\n".join(rows[:-1] + rows[:1]), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "repetido"):
            verify_p15(root)
