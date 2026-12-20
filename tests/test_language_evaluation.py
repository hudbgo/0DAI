import math
import unittest

import torch
from torch import nn

from core.language.config import LanguageConfig
from core.language.dataset import LanguageDataset
from core.language.model import ODAILanguageModel
from experiments.train_language import evaluate


class LanguageEvaluationTest(unittest.TestCase):

    def test_each_next_token_is_scored_once(self):
        cases = [
            (119, 64, 8, [(1, 64), (1, 54)]),
            (17, 4, 2, [(2, 4), (2, 4)]),
            (14, 4, 2, [(2, 4), (1, 4), (1, 1)]),
            (5, 4, 8, [(1, 4)])
        ]
        for size, length, batch_size, shapes in cases:
            with self.subTest(size=size):
                dataset = LanguageDataset(list(range(size)), length)
                batches = list(dataset.iter_eval_batches(batch_size, "cpu"))
                self.assertEqual([x.shape for x, _ in batches], shapes)
                for x, y in batches:
                    self.assertEqual(x.shape, y.shape)
                    self.assertTrue(torch.equal(y, x + 1))

                targets = torch.cat([y.flatten() for _, y in batches])
                self.assertTrue(torch.equal(targets, torch.arange(1, size)))

    def test_invalid_batch_size(self):
        dataset = LanguageDataset([0, 1, 2], sequence_length=2)
        for batch_size in (0, -1):
            with self.subTest(batch_size=batch_size), self.assertRaises(ValueError):
                next(dataset.iter_eval_batches(batch_size, "cpu"))

    def test_loss_is_weighted_by_token_count(self):
        # Para cualquier entrada, P(0) = 3/4 y P(1) = 1/4.
        model = nn.Embedding(2, 2, dtype=torch.float64)
        with torch.no_grad():
            model.weight[:, 0].fill_(math.log(3))
            model.weight[:, 1].zero_()

        dataset = LanguageDataset([0] * 33 + [1] * 5, sequence_length=4)
        expected = -(32 * math.log(0.75) + 5 * math.log(0.25)) / 37
        self.assertAlmostEqual(evaluate(model, dataset, "cpu"), expected, places=12)

    def test_repeatable_without_advancing_training_rng(self):
        torch.manual_seed(42)
        model = ODAILanguageModel(LanguageConfig(vocab_size=16))
        dataset = LanguageDataset(list(range(16)), sequence_length=4)
        before = torch.get_rng_state()

        model.train()
        first = evaluate(model, dataset, "cpu")
        self.assertTrue(model.training)
        self.assertTrue(torch.equal(before, torch.get_rng_state()))

        model.eval()
        second = evaluate(model, dataset, "cpu")
        self.assertFalse(model.training)
        self.assertEqual(first, second)
        self.assertTrue(torch.equal(before, torch.get_rng_state()))

    def test_restores_mode_and_propagates_errors(self):
        class FailingModel(nn.Module):
            def forward(self, x):
                raise RuntimeError("Fallo simulado")

        model = FailingModel()
        dataset = LanguageDataset([0, 1, 2], sequence_length=2)
        with self.assertRaisesRegex(RuntimeError, "Fallo simulado"):
            evaluate(model, dataset, "cpu")
        self.assertTrue(model.training)


if __name__ == "__main__":
    unittest.main()
