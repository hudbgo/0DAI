import json
import math
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch
from torch import nn

from core.language.config import LanguageConfig
from core.language.dataset import DocumentLanguageDataset
from engine.data.corpus import Corpus
from engine.training.language import score, train
from experiments.build_corpus import build
from experiments.evaluate_language import evaluate_run, file_hash, scale_checks, target_counts, unigram
from experiments.train_language import training_data
from experiments.train_tokenizer import load_corpus_tokenizer, train_corpus_tokenizer
from tests.test_corpus import example_corpus


def small_run(root):
    source, path, _ = example_corpus(root)
    build(source, path)
    train_corpus_tokenizer(path)
    corpus = Corpus(path)
    tokenizer, metadata = load_corpus_tokenizer(corpus)
    data, validation = training_data(corpus, tokenizer, metadata, 16)
    run = Path(root) / "models"
    for name, width in (("base", 8), ("large", 12)):
        config = LanguageConfig(metadata["vocab_size"], context_length=16, d_model=width,
                                n_heads=2, n_layers=1, d_ff=2 * width)
        with redirect_stdout(StringIO()):
            train(config, data, validation, metadata, run / name, device="cpu",
                  epochs=1, time_limit=60, batch_size=4, learning_rate=0.0003)
    return path, run, metadata


class LanguageMetricsTest(unittest.TestCase):
    def test_padding_and_short_final_batch(self):
        data = DocumentLanguageDataset([[0, 0, 1], [1, 1]], pad_id=2, sequence_length=4)
        model = nn.Embedding(3, 2, dtype=torch.float64)
        with torch.no_grad():
            model.weight[:, 0].fill_(math.log(3))
            model.weight[:, 1].zero_()
        result = score(model, data.iter_eval_batches(1, "cpu"))
        expected = -(math.log(0.75) + 2 * math.log(0.25)) / 3
        self.assertAlmostEqual(result["loss"], expected, places=12)
        self.assertAlmostEqual(result["perplexity"], math.exp(expected), places=12)
        self.assertEqual((result["accuracy"], result["targets"]), (1 / 3, 3))
        self.assertTrue(model.training)

    def test_unigram_uses_only_training_targets(self):
        data = DocumentLanguageDataset([[0, 1, 1, 2], [0, 2]], pad_id=0, sequence_length=2)
        counts = target_counts(data, 3)
        self.assertEqual(counts.tolist(), [0, 2, 2])
        unseen = DocumentLanguageDataset([[1, 0]], pad_id=0)
        self.assertAlmostEqual(unigram(counts, unseen)["perplexity"], 7.0)

    def test_scale_requires_improvement_and_resources(self):
        rows = [dict(validation={"loss": loss}, epoch=i, offset=0, rss_mib=512, elapsed_s=600)
                for i, loss in enumerate((5, 4, 3), start=1)]
        def passes():
            return all(scale_checks(rows, {"loss": 3}, {"loss": 6}).values())

        self.assertTrue(passes())
        self.assertFalse(scale_checks(rows, {"loss": 3}, {"loss": 6},
                                      elapsed_s=1400)["time_budget"])
        for change in (dict(validation={"loss": 4.1}), dict(rss_mib=8300),
                       dict(elapsed_s=1600), dict(offset=1)):
            with patch.dict(rows[-1], change):
                self.assertFalse(passes())

    def test_selection_precedes_test_and_report_cannot_be_replaced(self):
        root = self.enterContext(TemporaryDirectory())
        path, run, _ = small_run(root)
        with patch.object(Corpus, "iter_texts", autospec=True, side_effect=Corpus.iter_texts) as read:
            preliminary = evaluate_run(path, run, final=False, device="cpu")
            self.assertNotIn("test", preliminary)
            self.assertEqual([call.args[1] for call in read.call_args_list], ["train", "validation"])
            self.assertFalse((run / "evaluation.json").exists())
            read.reset_mock()
            report = evaluate_run(path, run, final=True, device="cpu")
            self.assertEqual([call.args[1] for call in read.call_args_list],
                             ["train", "validation", "test"])
            scores = {key: value["validation"]["loss"] for key, value in report["candidates"].items()}
            self.assertEqual(set(scores), {"base", "large"})
            self.assertEqual(report["selected"], min(scores, key=scores.get))
            self.assertEqual(report["test_documents"], 1)
            with self.assertRaises(FileExistsError):
                evaluate_run(path, run, final=True, device="cpu")
            self.assertEqual(read.call_count, 3)

    def test_run_lock_survives_process_interruption_and_closes_training(self):
        root = self.enterContext(TemporaryDirectory())
        path, run, metadata = small_run(root)
        data = DocumentLanguageDataset([[1, 2]], pad_id=0, sequence_length=16)
        config = LanguageConfig(metadata["vocab_size"], context_length=16)
        code = (
            "import sys\n"
            "from engine.training.run_lock import run_lock\n"
            "with run_lock(sys.argv[1]):\n"
            "    print('locked', flush=True)\n"
            "    sys.stdin.readline()\n"
        )
        with subprocess.Popen([sys.executable, "-B", "-c", code, str(run)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
            try:
                self.assertEqual(child.stdout.readline().strip(), "locked")
                with self.assertRaises(BlockingIOError):
                    evaluate_run(path, run, final=True, device="cpu")
                with self.assertRaises(BlockingIOError):
                    train(config, data, data, metadata, run / "concurrent", device="cpu",
                          epochs=1, time_limit=60, batch_size=4, learning_rate=0.0003)
                self.assertFalse((run / "concurrent").exists())
                self.assertFalse((run / "evaluation.json").exists())
            finally:
                child.kill()
                child.wait(timeout=10)
        report = evaluate_run(path, run, final=True, device="cpu")
        for name, record in report["candidates"].items():
            for filename, digest in record["snapshot"].items():
                self.assertEqual(file_hash(run / name / filename), digest)
        config = LanguageConfig(**report["candidates"]["base"]["config"])
        with self.assertRaises(FileExistsError):
            train(config, data, data, metadata, run / "base", device="cpu",
                  epochs=1, time_limit=60, batch_size=4, learning_rate=0.0003, resume=True)

    def test_final_rejects_stale_metrics(self):
        root = self.enterContext(TemporaryDirectory())
        path, run, _ = small_run(root)
        log = run / "base" / "metrics.jsonl"
        rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        rows[-1]["targets"] += 1
        log.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Publicación incompleta"):
            evaluate_run(path, run, final=True, device="cpu")
        self.assertFalse((run / "evaluation.json").exists())
