import json
import time
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch

from core.language.config import LanguageConfig
from core.language.dataset import DocumentLanguageDataset
from engine.training.language import RunFiles, choose_device, load_checkpoint, train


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

    def test_resume_final_validation_without_training(self):
        folder = self.root / "pending"

        def finish(resume):
            return train(self.config, self.data, self.data, self.metadata, folder,
                         device="cpu", epochs=1, time_limit=60, batch_size=64,
                         learning_rate=0.0003, resume=resume, max_steps=1)

        with patch("engine.training.language.score", side_effect=TimeoutError):
            self.assertTrue(finish(False)["history"][-1]["validation_timeout"])
        before = load_checkpoint(folder / "last.pt", self.metadata, "last")
        with patch.object(self.data, "iter_train_batches", side_effect=AssertionError):
            resumed = finish(True)
            self.assertEqual(resumed["best_step"], 1)
            with patch("engine.training.language.score", side_effect=AssertionError):
                finish(True)
        after = load_checkpoint(folder / "last.pt", self.metadata, "last")
        for field in ("step", "epoch", "offset", "targets", "model", "optimizer", "cpu_rng"):
            torch.testing.assert_close(before[field], after[field], atol=0, rtol=0)
        best = load_checkpoint(folder / "best.pt", self.metadata, "best")
        self.assertEqual(best["step"], after["best_step"])
        rows = (folder / "metrics.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(rows), 1)
        self.assertEqual(json.loads(rows[0]), after["history"][0])
        self.assertNotIn("validation_timeout", after["history"][0])
        self.assertEqual(best["best_loss"], after["history"][0]["validation"]["loss"])

    def test_interruption_when_publishing_retried_validation(self):
        folder = self.root / "failed"
        with patch("engine.training.language.score", side_effect=TimeoutError):
            self.fit("failed", 1)
            self.fit("failed", 1, resume=True)
        write = RunFiles.write

        def interrupt(files, name, data):
            if name == "metrics.jsonl":
                raise OSError("corte de publicación")
            return write(files, name, data)

        with patch.object(RunFiles, "write", interrupt), self.assertRaisesRegex(OSError, "corte"):
            self.fit("failed", 1, resume=True)
        with patch("engine.training.language.score", side_effect=AssertionError):
            result = self.fit("failed", 1, resume=True)
        self.assertEqual(result["best_step"], 1)
        self.assertEqual(len(result["history"]), 1)
        log = (folder / "metrics.jsonl").read_text(encoding="utf-8")
        self.assertEqual(json.loads(log), result["history"][0])

    def test_validation_retry_replaces_an_earlier_best(self):
        with patch("engine.training.language.score",
                   side_effect=[{"loss": 3.0}, TimeoutError(), {"loss": 2.0}]):
            self.fit("retry", 1)
            pending = self.fit("retry", 2, resume=True)
            self.assertEqual(pending["best_step"], 1)
            result = self.fit("retry", 2, resume=True)
        self.assertEqual([row["step"] for row in result["history"]], [1, 2])
        best = load_checkpoint(self.root / "retry" / "best.pt", self.metadata, "best")
        self.assertEqual((best["step"], best["best_loss"]), (2, 2.0))

    def test_publication_time_is_charged_on_resume(self):
        write = RunFiles.write
        clock = time.monotonic
        delay = 0

        def delayed(files, name, data):
            nonlocal delay
            write(files, name, data)
            if name == "metrics.jsonl":
                delay += 20

        with patch.object(RunFiles, "write", delayed), \
                patch("time.monotonic", side_effect=lambda: clock() + delay):
            result = self.fit("slow", 1)
        self.assertGreaterEqual(result["elapsed_s"], 20)
        with self.assertRaises(TimeoutError):
            train(self.config, self.data, self.data, self.metadata, self.root / "slow",
                  device="cpu", epochs=10, time_limit=15, batch_size=3,
                  learning_rate=0.0003, resume=True, max_steps=2)

    def test_resume_exhausted_total_budget(self):
        first = self.fit("budget", 1)
        folder = self.root / "budget"
        before = {p.name: p.read_bytes() for p in folder.iterdir()}
        with self.assertRaises(TimeoutError):
            train(self.config, self.data, self.data, self.metadata, folder, device="cpu",
                  epochs=10, time_limit=first["elapsed_s"], batch_size=3,
                  learning_rate=0.0003, resume=True, max_steps=2)
        self.assertEqual(before, {p.name: p.read_bytes() for p in folder.iterdir()})

    def test_interrupted_attempt_consumes_budget(self):
        state = self.fit("cut", 1)
        path = self.root / "cut" / "budget.jsonl"
        row = dict(run_id=state["run_id"], elapsed_s=state["elapsed_s"],
                   started_at=time.time() - 61)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(row) + "\n")
        with self.assertRaises(TimeoutError):
            self.fit("cut", 2, resume=True)

    def test_legacy_checkpoint_keeps_previous_elapsed_time(self):
        state = self.fit("legacy", 1)
        (self.root / "legacy" / "budget.jsonl").unlink()
        resumed = self.fit("legacy", 2, resume=True)
        self.assertEqual(resumed["step"], 2)
        self.assertGreater(resumed["elapsed_s"], state["history"][-1]["elapsed_s"])

    def test_unavailable_mps_is_explicit(self):
        with patch("torch.backends.mps.is_available", return_value=False):
            self.assertEqual(choose_device("auto"), "cpu")
            with self.assertRaises(RuntimeError):
                choose_device("mps")

    def test_explicit_cuda_requires_device_and_memory(self):
        with patch("torch.cuda.is_available", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "CUDA"):
                choose_device("cuda")
        with patch("torch.cuda.is_available", return_value=True), \
                patch("torch.backends.mps.is_available", return_value=False), \
                patch("torch.cuda.mem_get_info", return_value=(0, 100)):
            self.assertEqual(choose_device("auto"), "cpu")
            self.assertEqual(choose_device("cuda"), "cuda")
            with self.assertRaises(MemoryError):
                self.cuda_fit("empty", 1)
            self.assertFalse((self.root / "empty").exists())

    def cuda_fit(self, name, steps, resume=False):
        return train(self.config, self.data, self.data, self.metadata, self.root / name,
                     device="cuda", epochs=1, time_limit=60, batch_size=3,
                     learning_rate=0.0003, resume=resume, max_steps=steps)

    @unittest.skipUnless(torch.cuda.is_available(), "CUDA no disponible")
    def test_cuda_resumes_same_training(self):
        self.cuda_fit("continuous", 4)
        self.cuda_fit("split", 2)
        self.cuda_fit("split", 4, resume=True)
        full, resumed = [load_checkpoint(self.root / name / "last.pt", self.metadata, "last")
                         for name in ("continuous", "split")]
        self.assertEqual(resumed["step"], 4)
        self.assertEqual(resumed["settings"]["device"], "cuda")
        self.assertGreater(resumed["history"][-1]["cuda_mib"], 0)
        for field in ("step", "epoch", "offset", "targets", "model", "optimizer",
                      "cpu_rng", "cuda_rng"):
            torch.testing.assert_close(full[field], resumed[field], atol=0, rtol=0)

    def test_memory_limit_preserves_progress(self):
        with patch("engine.training.language.peak_memory_mib", return_value=8200):
            state = self.fit("memory", 10)
        self.assertEqual(state["step"], 1)
        self.assertEqual(state["history"][-1]["stop_reason"], "memory")
        self.assertTrue((self.root / "memory" / "last.pt").is_file())
        self.assertFalse((self.root / "memory" / "best.pt").exists())
