import unittest
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import torch

from engine.data.corpus import Corpus
from experiments.complete import complete, display, run, search, selected_model
from experiments.evaluate_language import evaluate_run
from tests.test_language_metrics import small_run


class ContextTest(unittest.TestCase):
    def test_exact_limit_and_truncated_prefix(self):
        model = Mock()
        model.config.context_length = 4
        model.generate.return_value = torch.tensor([[2, 3, 4, 5, 6]])
        tokenizer = Mock()
        tokenizer.decode.return_value = "continuación"
        for ids in ([2, 3, 4, 5], [1, 2, 3, 4, 5]):
            tokenizer.encode.return_value = ids
            with self.subTest(ids=ids), redirect_stderr(StringIO()) as errors:
                result = complete(model, tokenizer, "privado", device="cpu",
                                  temperature=0.8, top_k=5, max_tokens=1)
                self.assertEqual(result, "continuación")
                self.assertEqual(model.generate.call_args.args[0].tolist(), [[2, 3, 4, 5]])
                tokenizer.decode.assert_called_with([6])
                if len(ids) == 4:
                    self.assertEqual(errors.getvalue(), "")
                else:
                    self.assertIn("4 de 5 tokens", errors.getvalue())
                    self.assertNotIn("privado", errors.getvalue())


class CompleteTest(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        self.path, self.folder, self.metadata = small_run(root)
        self.report = evaluate_run(self.path, self.folder, final=True, device="cpu")
        self.args = Namespace(corpus=self.path, run=self.folder, device="cpu", seed=101,
                              max_tokens=4, top_k=5, temperature=0.8, info=False,
                              search=None, prompt=None)

    def test_search_is_grounded_in_train(self):
        with patch.object(Corpus, "iter_texts", autospec=True, side_effect=Corpus.iter_texts) as read:
            results = search(Corpus(self.path), "ejemplo")
        self.assertEqual([call.args[1] for call in read.call_args_list], ["train"])
        self.assertEqual(len(results), 1)
        row, line, excerpt = results[0]
        self.assertEqual((row["relative_path"], line), ("Doc/train.rst", 2))
        self.assertIn("Ejemplo", excerpt)
        self.assertEqual(search(Corpus(self.path), "inexistente"), [])
        self.assertNotIn("\x1b", display("texto\x1b[2J"))

    def test_interactive_labels_and_model_info(self):
        output = StringIO()
        with patch("builtins.input", side_effect=["Guía", "/buscar ejemplo", "/info", "/salir"]), \
                redirect_stdout(output):
            run(self.args)
        text = output.getvalue()
        self.assertIn("[Continuación generada por 0DAI", text)
        self.assertIn("[Documentación local", text)
        self.assertIn("Doc/train.rst", text)
        self.assertIn(self.report["selected"], text)

    def test_rejects_modified_artifact_before_loading(self):
        path = self.folder / self.report["selected"] / "best.pt"
        path.write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "ha cambiado"):
            selected_model(self.folder, self.metadata, "cpu")
