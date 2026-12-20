import unittest

import torch
from torch import nn

from core.language.classifier import ContextualClassifier
from core.language.config import LanguageConfig
from core.language.model import ODAILanguageModel


class ContextualClassifierTest(unittest.TestCase):

    def setUp(self):
        torch.manual_seed(42)
        self.language_model = ODAILanguageModel(LanguageConfig(vocab_size=32))
        self.model = ContextualClassifier(self.language_model, num_classes=3)
        self.model.eval()

    def test_reuses_language_model(self):
        self.assertIs(self.model.language_model, self.language_model)
        added = self.model.count_parameters() - self.language_model.count_parameters()
        self.assertEqual(added, 128 * 3 + 3)

    @torch.no_grad()
    def test_last_valid_token_per_sequence(self):
        x = torch.tensor([[1, 2, 0, 0], [3, 4, 5, 6]])
        features = self.language_model.forward_features(x)
        expected = self.model.head(torch.stack([features[0, 1], features[1, 3]]))
        logits = self.model(x)
        self.assertEqual(logits.shape, (2, 3))
        torch.testing.assert_close(logits, expected)

    @torch.no_grad()
    def test_right_padding_is_ignored(self):
        model = ContextualClassifier(self.language_model, 3, pad_id=31)
        model.eval()
        short = torch.tensor([[1, 0, 2]])
        padded = torch.tensor([[1, 0, 2, 31, 31]])
        torch.testing.assert_close(model(short), model(padded))

    def test_rejects_empty_or_incorrectly_padded_sequences(self):
        for tokens in [[], [0, 0], [0, 1], [1, 0, 2]]:
            with self.subTest(tokens=tokens), self.assertRaises(ValueError):
                self.model(torch.tensor([tokens], dtype=torch.long))

    @torch.no_grad()
    def test_order_matters_with_same_last_token(self):
        logits = self.model(torch.tensor([[1, 2, 3], [2, 1, 3]]))
        self.assertFalse(torch.allclose(logits[0], logits[1]))

    def test_gradients_reach_head_and_transformer(self):
        self.model.train()
        logits = self.model(torch.tensor([[1, 2, 0], [3, 4, 5]]))
        loss = nn.functional.cross_entropy(logits, torch.tensor([0, 2]))
        loss.backward()

        for name, parameter in self.model.named_parameters():
            with self.subTest(parameter=name):
                self.assertIsNotNone(parameter.grad)
                self.assertTrue(torch.isfinite(parameter.grad).all())

        self.assertGreater(self.model.head.weight.grad.norm().item(), 0)
        self.assertGreater(self.language_model.embeddings.token_embedding.weight.grad.norm().item(), 0)


if __name__ == "__main__":
    unittest.main()
