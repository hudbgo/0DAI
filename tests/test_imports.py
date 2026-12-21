import importlib
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import torch


class ImportTest(unittest.TestCase):
    def test_examples_are_inert_on_import(self):
        state = torch.get_rng_state()
        for name in ("test_gpu", "test_network", "test_xor"):
            with self.subTest(name=name), redirect_stdout(StringIO()) as output, \
                    patch("torch.manual_seed", side_effect=AssertionError), \
                    patch("torch.save", side_effect=AssertionError), \
                    patch("torch.nn.Linear", side_effect=AssertionError):
                importlib.reload(importlib.import_module("tests." + name))
                self.assertEqual(output.getvalue(), "")
                self.assertTrue(torch.equal(state, torch.get_rng_state()))
