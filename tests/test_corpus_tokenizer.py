import json
import os
import unittest
from pathlib import Path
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
        self.output = self.path / "tokenizer.json"
        self.meta = self.path / "tokenizer_meta.json"
        self.pending = self.path / ".tokenizer.pending.json"

    def interrupt_before(self, target):
        link = os.link

        def interrupt(source, destination):
            if Path(destination) == target:
                raise OSError("Interrupción simulada")
            return link(source, destination)

        with patch("experiments.train_tokenizer.os.link", side_effect=interrupt):
            with self.assertRaisesRegex(OSError, "Interrupción simulada"):
                train_corpus_tokenizer(self.path)

    def test_recovers_interrupted_publication(self):
        self.interrupt_before(self.meta)
        original = self.output.read_bytes()
        identity = self.output.stat()
        self.assertFalse(self.meta.exists())
        with self.assertRaises(FileNotFoundError):
            load_corpus_tokenizer(Corpus(self.path))
        with patch("experiments.train_tokenizer.ODAITokenizer.train_from_iterator") as train:
            metadata = train_corpus_tokenizer(self.path)
        train.assert_not_called()
        self.assertEqual(self.output.read_bytes(), original)
        self.assertTrue(os.path.samestat(identity, self.output.stat()))
        self.assertEqual(load_corpus_tokenizer(Corpus(self.path))[1], metadata)
        self.assertFalse(self.pending.exists())

    def test_interruption_before_journal_publishes_nothing(self):
        before = set(self.path.iterdir())
        self.interrupt_before(self.pending)
        self.assertEqual(set(self.path.iterdir()), before)
        metadata = train_corpus_tokenizer(self.path)
        self.assertEqual(load_corpus_tokenizer(Corpus(self.path))[1], metadata)

    def test_recovers_before_first_file_even_after_another_interruption(self):
        self.interrupt_before(self.output)
        self.assertFalse(self.output.exists())
        self.assertFalse(self.meta.exists())
        journal = self.pending.read_bytes()
        with patch("experiments.train_tokenizer.ODAITokenizer.train_from_iterator") as train:
            self.interrupt_before(self.meta)
            self.assertEqual(self.pending.read_bytes(), journal)
            metadata = train_corpus_tokenizer(self.path)
        train.assert_not_called()
        self.assertEqual(self.output.read_text(encoding="utf-8"), json.loads(journal)["tokenizer"])
        self.assertEqual(load_corpus_tokenizer(Corpus(self.path))[1], metadata)
        self.assertFalse(self.pending.exists())

    def test_recovers_after_both_links_without_replacing_either_file(self):
        with patch.object(Path, "unlink", side_effect=OSError("Limpieza interrumpida")):
            with self.assertRaisesRegex(OSError, "Limpieza interrumpida"):
                train_corpus_tokenizer(self.path)
        before = {p: p.stat() for p in (self.output, self.meta)}
        with self.assertRaisesRegex(FileNotFoundError, "pendiente"):
            load_corpus_tokenizer(Corpus(self.path))
        self.assertTrue(self.pending.exists())
        with patch("experiments.train_tokenizer.os.link") as link:
            metadata = train_corpus_tokenizer(self.path)
        link.assert_not_called()
        for path, identity in before.items():
            self.assertTrue(os.path.samestat(identity, path.stat()))
        self.assertFalse(self.pending.exists())
        self.assertEqual(load_corpus_tokenizer(Corpus(self.path))[1], metadata)

    def test_checks_both_destinations_before_recovery(self):
        self.interrupt_before(self.output)
        journal = self.pending.read_bytes()
        self.meta.write_bytes(b"otro archivo")
        with self.assertRaises(FileExistsError):
            train_corpus_tokenizer(self.path)
        self.assertEqual(self.meta.read_bytes(), b"otro archivo")
        self.assertFalse(self.output.exists())
        self.assertEqual(self.pending.read_bytes(), journal)

    def test_changed_tokenizer_blocks_metadata_publication(self):
        self.interrupt_before(self.meta)
        journal = self.pending.read_bytes()
        self.output.write_bytes(b"otro tokenizador")
        with self.assertRaises(FileExistsError):
            train_corpus_tokenizer(self.path)
        self.assertEqual(self.output.read_bytes(), b"otro tokenizador")
        self.assertFalse(self.meta.exists())
        self.assertEqual(self.pending.read_bytes(), journal)

    def test_concurrent_destination_is_not_overwritten(self):
        link = os.link

        def create_before_link(source, destination):
            if Path(destination) == self.meta:
                self.meta.write_bytes(b"otro proceso")
            return link(source, destination)

        with patch("experiments.train_tokenizer.os.link", side_effect=create_before_link):
            with self.assertRaises(FileExistsError):
                train_corpus_tokenizer(self.path)
        self.assertEqual(self.meta.read_bytes(), b"otro proceso")
        self.assertTrue(self.pending.exists())
        with self.assertRaises(FileNotFoundError):
            load_corpus_tokenizer(Corpus(self.path))

    def test_replaced_journal_is_not_unlinked_even_with_identical_bytes(self):
        link = os.link

        def replace_after_link(source, destination):
            link(source, destination)
            if Path(destination) == self.meta:
                journal = self.pending.read_bytes()
                self.pending.unlink()
                self.pending.write_bytes(journal)

        with patch("experiments.train_tokenizer.os.link", side_effect=replace_after_link):
            with self.assertRaisesRegex(FileExistsError, "registro pendiente ha cambiado"):
                train_corpus_tokenizer(self.path)
        self.assertTrue(self.pending.is_file())
        self.assertEqual(json.loads(self.pending.read_bytes())["metadata"],
                         json.loads(self.meta.read_bytes()))

    def test_rejects_damaged_journal_and_preserves_it(self):
        self.interrupt_before(self.output)
        record = json.loads(self.pending.read_bytes())
        bad_meta = {**record["metadata"], "train_tokens": 0}
        cases = {
            "nulo": None,
            "vacío": {},
            "metadatos": {**record, "metadata": bad_meta},
            "tokenizador": {**record, "tokenizer": record["tokenizer"] + " "}
        }
        for case, damaged in cases.items():
            with self.subTest(case=case):
                data = json.dumps(damaged, sort_keys=True, ensure_ascii=False).encode("utf-8")
                self.pending.write_bytes(data)
                with self.assertRaises(ValueError):
                    train_corpus_tokenizer(self.path)
                self.assertEqual(self.pending.read_bytes(), data)
                self.assertFalse(self.output.exists())
                self.assertFalse(self.meta.exists())

    def test_rejects_recovery_on_a_different_manifest(self):
        self.interrupt_before(self.output)
        journal = self.pending.read_bytes()
        manifest = self.path / "manifest.jsonl"
        manifest.write_bytes(b" " + manifest.read_bytes())
        with self.assertRaisesRegex(ValueError, "manifiesto"):
            train_corpus_tokenizer(self.path)
        self.assertEqual(self.pending.read_bytes(), journal)
        self.assertFalse(self.output.exists())
        self.assertFalse(self.meta.exists())

    def test_rejects_symlink_during_recovery_and_loading(self):
        self.interrupt_before(self.meta)
        original = self.output.read_bytes()
        try:
            self.meta.symlink_to(self.output)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                self.skipTest("Windows no concede el privilegio de crear enlaces simbólicos")
            raise
        with self.assertRaisesRegex(ValueError, "simbólico"):
            train_corpus_tokenizer(self.path)
        with self.assertRaisesRegex(ValueError, "simbólico"):
            load_corpus_tokenizer(Corpus(self.path))
        self.assertTrue(self.meta.is_symlink())
        self.assertEqual(self.output.read_bytes(), original)
        self.assertTrue(self.pending.exists())

    def test_orphan_without_journal_is_never_adopted(self):
        self.output.write_bytes(b"preexistente")
        with self.assertRaises(FileExistsError):
            train_corpus_tokenizer(self.path)
        self.assertEqual(self.output.read_bytes(), b"preexistente")
        self.assertFalse(self.meta.exists())
        self.assertFalse(self.pending.exists())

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
