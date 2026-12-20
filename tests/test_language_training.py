import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch

from core.language.config import LanguageConfig
from core.language.dataset import DocumentLanguageDataset
from engine.training.language import choose_device, load_checkpoint, train


class LanguageTrainingTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.enterContext(redirect_stdout(StringIO()))
        self.config = LanguageConfig(24, context_length=4, d_model=8, n_heads=2,
                                     n_layers=1, d_ff=16, dropout=0.2)
        self.data = DocumentLanguageDataset(
            [[i, i + 1, i + 2, i + 3, i + 4, i + 5] for i in range(1, 18)],
            pad_id=0, sequence_length=4
        )
        self.metadata = dict(vocab_size=24, tokenizer_sha256="bpe", manifest_sha256="docs")

    def fit(self, name, steps, resume=False, batch_size=3):
        return train(self.config, self.data, self.data, self.metadata, self.root / name,
                     device="cpu", epochs=10, time_limit=60, batch_size=batch_size,
                     learning_rate=0.0003, resume=resume, max_steps=steps)

    def test_epoch_replays_same_suffix_without_repeating_windows(self):
        def windows(offset):
            return [row.tolist() for x, _ in self.data.iter_train_batches(
                3, "cpu", seed=42, offset=offset) for row in x]

        before = torch.get_rng_state()
        rows = windows(0)
        self.assertCountEqual(rows, [x[0].tolist()
                                     for x, _ in self.data.iter_eval_batches(1, "cpu")])
        self.assertEqual(rows[15:], windows(15))
        self.assertTrue(torch.equal(before, torch.get_rng_state()))

    def test_100_steps_match_50_plus_50_exactly(self):
        self.fit("continuous", 100)
        first = self.fit("split", 50)
        self.assertEqual((first["step"], first["epoch"], first["offset"]), (50, 4, 6))
        torch.rand(27)
        self.fit("split", 100, resume=True)
        full, resumed = [load_checkpoint(self.root / name / "last.pt", self.metadata, "last")
                         for name in ("continuous", "split")]
        self.assertEqual(resumed["step"], 100)
        for field in ("step", "epoch", "offset", "targets", "model", "optimizer", "cpu_rng"):
            torch.testing.assert_close(full[field], resumed[field], atol=0, rtol=0)
        best = load_checkpoint(self.root / "split" / "best.pt", self.metadata, "best")
        self.assertEqual(best["best_loss"], min(row["validation"]["loss"]
                         for row in resumed["history"] if "validation" in row))
        self.assertEqual(best["step"], resumed["best_step"])

    def test_refuses_foreign_inputs_and_accidental_restart(self):
        self.fit("run", 2)
        folder = self.root / "run"
        before = {path.name: path.read_bytes() for path in folder.iterdir()}
        with self.assertRaises(FileExistsError):
            self.fit("run", 3)
        for key in ("tokenizer_sha256", "manifest_sha256"):
            with patch.dict(self.metadata, {key: "changed"}), self.assertRaises(ValueError):
                self.fit("run", 3, resume=True)
        with self.assertRaises(ValueError):
            self.fit("run", 3, resume=True, batch_size=2)
        self.assertEqual(before, {path.name: path.read_bytes() for path in folder.iterdir()})

    def test_recovers_interrupted_best_publication(self):
        self.fit("run", 2)
        folder = self.root / "run"
        (folder / "best.pt").unlink()
        (folder / "metrics.jsonl").unlink()
        self.fit("run", 2, resume=True)
        state = load_checkpoint(folder / "best.pt", self.metadata, "best")
        self.assertEqual(state["step"], 2)
        self.assertTrue((folder / "metrics.jsonl").is_file())

    def test_unavailable_mps_is_explicit(self):
        with patch("torch.backends.mps.is_available", return_value=False):
            self.assertEqual(choose_device("auto"), "cpu")
            with self.assertRaises(RuntimeError):
                choose_device("mps")

    def test_memory_limit_preserves_progress(self):
        with patch("engine.training.language.peak_memory_mib", return_value=8200):
            state = self.fit("memory", 10)
        self.assertEqual(state["step"], 1)
        self.assertEqual(state["history"][-1]["stop_reason"], "memory")
        self.assertTrue((self.root / "memory" / "last.pt").is_file())
        self.assertFalse((self.root / "memory" / "best.pt").exists())
