import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch

from core.language.tokenizer import ODAITokenizer
from engine.safe_save import safe_save
from experiments import train_language, train_tokenizer
from experiments.train_xor import make_trainer


class SafeSaveTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()

    def test_existing_files_are_never_truncated(self):
        trainer = make_trainer("cpu")
        for save in (trainer.model.save_weights, trainer.save, ODAITokenizer().save):
            with self.subTest(save=save):
                path = self.root / "existing.pt"
                path.write_bytes(b"original")
                with self.assertRaises(FileExistsError):
                    save(path)
                self.assertEqual(path.read_bytes(), b"original")

    def test_legacy_runs_check_before_training(self):
        path = self.root / "existing.pt"
        path.write_bytes(b"original")
        for module, name in ((train_language, "CHECKPOINT"), (train_tokenizer, "OUTPUT")):
            with patch.object(module, name, path), self.assertRaises(FileExistsError):
                module.run()
        self.assertEqual(path.read_bytes(), b"original")

    def test_weights_round_trip(self):
        model = make_trainer("cpu").model
        path = self.root / "nested" / "weights.pt"
        model.save_weights(path)
        restored = make_trainer("cpu").model
        restored.load_weights(path)
        torch.testing.assert_close(model.state_dict(), restored.state_dict(), atol=0, rtol=0)

    def test_rejects_source(self):
        with self.assertRaises(ValueError):
            with safe_save(self.root / "model.PY"):
                self.fail("Se abrió un destino protegido")

    def test_rejects_source_and_links_including_parents(self):
        link = self.root / "link"
        try:
            link.symlink_to(self.root, target_is_directory=True)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                self.skipTest("Windows no concede el privilegio de crear enlaces simbólicos")
            raise
        broken = self.root / "broken.pt"
        broken.symlink_to(self.root / "missing")
        for path in (self.root / "model.PY", link / "file.pt", broken):
            with self.subTest(path=path), self.assertRaises(ValueError):
                with safe_save(path):
                    self.fail("Se abrió un destino protegido")

    def test_write_failure_leaves_previous_checkpoint_and_no_debris(self):
        path = self.root / "last.pt"
        path.write_bytes(b"original")
        with self.assertRaisesRegex(OSError, "interrumpida"):
            with safe_save(path, previous=path.stat()) as staged:
                staged.write_bytes(b"partial")
                raise OSError("escritura interrumpida")
        self.assertEqual(path.read_bytes(), b"original")
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_concurrent_file_creation_and_modification(self):
        path = self.root / "last.pt"
        for previous in (None, "existing"):
            with self.assertRaises(FileExistsError):
                with safe_save(path, previous=path.stat() if previous else None) as staged:
                    staged.write_bytes(b"checkpoint")
                    path.write_bytes(b"other" if not previous else b"another writer")
            self.assertEqual(path.read_bytes(), b"other" if not previous else b"another writer")
