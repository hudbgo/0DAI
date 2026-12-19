"""Pruebas reproducibles en CPU. Ejecutar python -m unittest tests.test_engine_0dai -v"""
import unittest
import torch

from core.text.encoder import TextEncoder
from engine.inspection.linear import contributions, successful_subsets
from experiments.train_xor import make_trainer, train_xor
from experiments.text_topics import TRAIN, TEST


class EngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trainer, cls.x, cls.y = train_xor("cpu")

    def test_checkpoint_matches_continuous_training(self):
        torch.manual_seed(42)
        reference = make_trainer("cpu")
        reference.fit(self.x, self.y, epochs=1000)
        self.assertEqual(self.trainer.epoch, 1000)
        torch.testing.assert_close(self.trainer.predict(self.x), reference.predict(self.x),
                                   rtol=0, atol=0)

    def test_xor(self):
        self.assertTrue(torch.equal(self.trainer.predict(self.x) >= 0, self.y.bool()))

    def test_prediction_restores_training_mode(self):
        self.trainer.model.train()
        self.assertFalse(self.trainer.predict(self.x).requires_grad)
        self.assertTrue(self.trainer.model.training)

    def test_inspection(self):
        model = self.trainer.model
        terms, bias = contributions(model.activation(model.hidden(self.x)), model.output)
        torch.testing.assert_close(terms.sum(1) + bias, self.trainer.predict(self.x).flatten())
        hits = successful_subsets(terms, bias, self.y)
        self.assertIn(tuple(range(1, 9)), hits)
        self.assertFalse(any(len(hit) < 2 for hit in hits))

    def test_padding_is_ignored(self):
        encoder = TextEncoder(4)
        torch.testing.assert_close(encoder(torch.tensor([[1, 2]])),
                                   encoder(torch.tensor([[1, 2, 0, 0]])))

    def test_phrases_are_disjoint(self):
        self.assertFalse({x for x, _ in TRAIN} & {x for x, _ in TEST})


if __name__ == "__main__":
    unittest.main()
