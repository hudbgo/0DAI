import math
import unittest
from contextlib import redirect_stdout
from io import StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

import torch
from torch import nn

from core.language.dataset import DocumentLanguageDataset
from engine.data.corpus import Corpus
from experiments.build_corpus import build
from experiments.train_language import check_corpus, evaluate
from experiments.train_tokenizer import train_corpus_tokenizer
from tests.test_corpus import example_corpus


class LanguageDataTest(unittest.TestCase):
    def test_windows_end_at_document_boundaries(self):
        data = DocumentLanguageDataset(
            [[1, 2, 3, 4, 5, 6], [7, 8], [9], [10, 11, 12, 13]],
            pad_id=0, sequence_length=3
        )
        self.assertEqual(data.document_count, 4)
        self.assertEqual(data.token_count, 13)
        self.assertEqual(data.target_count, 9)
        batches = list(data.iter_eval_batches(3, "cpu"))
        x = torch.cat([x for x, _ in batches])
        y = torch.cat([y for _, y in batches])
        self.assertEqual(x.tolist(), [[1, 2, 3], [4, 5, 0], [7, 0, 0], [10, 11, 12]])
        self.assertEqual(y.tolist(), [[2, 3, 4], [5, 6, -100], [8, -100, -100], [11, 12, 13]])

        train_x, train_y = data.get_batch(8, "cpu")
        allowed = list(zip(x.tolist(), y.tolist()))
        for pair in zip(train_x.tolist(), train_y.tolist()):
            self.assertIn(pair, allowed)

    def test_padding_does_not_contribute_to_loss(self):
        data = DocumentLanguageDataset([[0, 0, 1], [1, 1]], pad_id=2, sequence_length=4)
        model = nn.Embedding(3, 2, dtype=torch.float64)
        with torch.no_grad():
            model.weight[:, 0].fill_(math.log(3))
            model.weight[:, 1].zero_()
        expected = -(math.log(0.75) + 2 * math.log(0.25)) / 3
        self.assertAlmostEqual(evaluate(model, data, "cpu"), expected, places=12)

    def test_no_targets_rejected(self):
        with self.assertRaises(ValueError):
            DocumentLanguageDataset([[], [1], [2]], pad_id=0)

    def test_check_only_excludes_test_and_does_not_train(self):
        root = self.enterContext(TemporaryDirectory())
        source, path, _ = example_corpus(root)
        build(source, path)
        train_corpus_tokenizer(path)
        before = {p.name: p.read_bytes() for p in path.iterdir()}
        output = StringIO()
        with (
            patch.object(Corpus, "iter_texts", autospec=True, side_effect=Corpus.iter_texts) as read,
            patch("torch.optim.AdamW") as optimizer,
            patch("torch.save") as save,
            redirect_stdout(output)
        ):
            check_corpus(path)
        optimizer.assert_not_called()
        save.assert_not_called()
        self.assertEqual([call.args[1] for call in read.call_args_list], ["train", "validation"])
        self.assertEqual(output.getvalue().count("Pérdida:"), 2)
        self.assertEqual(before, {p.name: p.read_bytes() for p in path.iterdir()})
