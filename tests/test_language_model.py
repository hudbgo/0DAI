
import unittest

import torch

from core.language.config import LanguageConfig
from core.language.model import ODAILanguageModel


class LanguageModelTest(unittest.TestCase):

    def setUp(self):

        torch.manual_seed(42)

        self.device = (
            "mps"
            if torch.backends.mps.is_available()
            else "cpu"
        )

        self.config = LanguageConfig(
            vocab_size=476
        )

        self.model = ODAILanguageModel(
            self.config
        ).to(self.device)

        self.model.eval()

    def test_output_shape(self):

        x = torch.randint(
            0, 476, (2, 16),
            device=self.device
        )

        y = self.model(x)

        self.assertEqual(
            y.shape,
            (2, 16, 476)
        )

    def test_forward_features(self):

        x = torch.randint(
            0, self.config.vocab_size, (2, 16),
            device=self.device
        )

        with torch.no_grad():

            # Recorrido original de forward antes de separar la proyección.
            expected = self.model.embeddings(x)
            for block in self.model.blocks:
                expected = block(expected)
            expected = self.model.norm(expected)
            expected_logits = self.model.lm_head(expected)

            features = self.model.forward_features(x)
            logits = self.model(x)

        self.assertEqual(features.shape, (2, 16, self.config.d_model))
        torch.testing.assert_close(features, expected, rtol=0, atol=0)
        torch.testing.assert_close(logits, expected_logits, rtol=0, atol=0)

    def test_causal_attention(self):

        a = torch.tensor(
            [[1, 2, 3, 4, 5]],
            device=self.device
        )

        b = torch.tensor(
            [[1, 2, 3, 8, 9]],
            device=self.device
        )

        with torch.no_grad():

            ya = self.model(a)
            yb = self.model(b)

        self.assertTrue(
            torch.allclose(
                ya[:, :3],
                yb[:, :3],
                atol=1e-5,
                rtol=1e-5
            )
        )

    def test_generation(self):

        x = torch.tensor(
            [[2, 10, 20]],
            device=self.device
        )

        result = self.model.generate(
            x,
            max_new_tokens=10
        )

        self.assertEqual(
            result.shape,
            (1, 13)
        )

        self.assertTrue(
            torch.equal(result[:, :3], x)
        )

    def test_backward(self):

        self.model.train()

        x = torch.randint(
            0, 476, (2, 16),
            device=self.device
        )

        logits = self.model(x[:, :-1])

        targets = x[:, 1:]

        loss = torch.nn.functional.cross_entropy(
            logits.reshape(-1, 476),
            targets.reshape(-1)
        )

        loss.backward()

        for parameter in self.model.parameters():

            self.assertIsNotNone(parameter.grad)

            self.assertTrue(
                torch.isfinite(parameter.grad).all()
            )

    def test_weight_tying(self):

        self.assertIs(
            self.model.lm_head.weight,
            self.model.embeddings.token_embedding.weight
        )


if __name__ == "__main__":
    unittest.main()
