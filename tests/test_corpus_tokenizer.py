import json
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch

from engine.data.corpus import Corpus
from experiments.build_corpus import build
from experiments.train_tokenizer import load_corpus_tokenizer, train_corpus_tokenizer
from tests.test_corpus import example_corpus


class CorpusTokenizerTest(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        source, self.path, self.texts = example_corpus(root)
        build(source, self.path)

    def test_only_train_is_read_and_round_trip_is_exact(self):
        with patch.object(Corpus, "iter_texts", autospec=True, side_effect=Corpus.iter_texts) as read:
            metadata = train_corpus_tokenizer(self.path)
        self.assertEqual({call.args[1] for call in read.call_args_list}, {"train"})
        tokenizer, saved = load_corpus_tokenizer(Corpus(self.path))
        self.assertEqual(saved, metadata)
        self.assertEqual(saved["train_documents"], 1)
        self.assertEqual(saved["train_tokens"], len(tokenizer.encode(self.texts["train"])))
        self.assertEqual(saved["special_ids"], {"<pad>": 0, "<unk>": 1, "<bos>": 2, "<eos>": 3})
        for text in [self.texts["train"], "áé€ 日本語\n", "def f(x): return x + 1"]:
            self.assertEqual(tokenizer.decode(tokenizer.encode(text)), text)
        with self.assertRaises(FileExistsError):
            train_corpus_tokenizer(self.path)

    def test_rejects_mismatched_metadata_and_tokenizer(self):
        metadata = train_corpus_tokenizer(self.path)
        path = self.path / "tokenizer_meta.json"
        path.write_text(json.dumps({**metadata, "manifest_sha256": "0" * 64}))
        with self.assertRaisesRegex(ValueError, "manifiesto"):
            load_corpus_tokenizer(Corpus(self.path))
        path.write_text(json.dumps(metadata))
        (self.path / "tokenizer.json").write_bytes(b"otro")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            load_corpus_tokenizer(Corpus(self.path))
