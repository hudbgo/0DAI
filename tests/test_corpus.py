import hashlib
import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from engine.data.corpus import Corpus
from engine.data.split import split_for_hash
from experiments.build_corpus import build
from experiments.prepare_corpus import prepare


def example_corpus(root):
    """Prepara una fuente sintética con un texto útil por partición."""
    source = Path(root) / "source"
    corpus = Path(root) / "corpus"
    docs = source / "Doc"
    docs.mkdir(parents=True)
    (source / "SOURCE.txt").write_text(
        "Repositorio = ejemplo\n"
        f"Revisión = {'a' * 40}\n"
        "Documentación = licencia de prueba\n",
        encoding="utf-8"
    )
    (source / "LICENSE").write_bytes(b"licencia de prueba")
    texts = {}
    for i in range(1000):
        text = f"Guía número {i}\r\n" + f"Ejemplo {i} de documentación.\n" * 40
        split = split_for_hash(hashlib.sha256(text.encode()).hexdigest())
        texts[split] = text
        if len(texts) == 3:
            break
    for split, text in texts.items():
        (docs / f"{split}.rst").write_bytes(text.encode())
    (docs / "empty.rst").write_bytes(b" \n\t")
    (docs / "zero.rst").write_bytes(b"")

    files = [source / "LICENSE", source / "SOURCE.txt", *docs.glob("*.rst")]
    with (source / "SHA256SUMS").open("w", encoding="utf-8") as sums:
        for path in files:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            sums.write(f"{digest}  {path.relative_to(source).as_posix()}\n")
    prepare(source, corpus / "manifest.jsonl")
    return source, corpus, texts


class CorpusTest(unittest.TestCase):
    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        self.source, self.path, self.texts = example_corpus(root)

    def test_import_twice_preserves_splits_and_provenance(self):
        result = build(self.source, self.path)
        self.assertEqual(result["added"], 3)
        self.assertEqual(result["empty"], 2)
        self.assertEqual(result["counts"], {"train": 1, "validation": 1, "test": 1})
        corpus = Corpus(self.path)
        before = corpus.database.read_bytes()
        repeated = build(self.source, self.path)
        self.assertEqual(repeated["added"], 0)
        self.assertEqual(repeated["duplicates"], 3)
        self.assertEqual(before, corpus.database.read_bytes())
        for split, text in self.texts.items():
            self.assertEqual(list(corpus.iter_texts(split)), [text])
        with closing(sqlite3.connect(corpus.database)) as con:
            for source, license, metadata in con.execute(
                "SELECT source, license, metadata FROM documents"
            ):
                self.assertEqual(source, "ejemplo")
                self.assertEqual(license, "licencia de prueba")
                self.assertEqual(json.loads(metadata)["revision"], "a" * 40)

    def test_changed_source_rejected_before_publication(self):
        (self.source / "Doc/train.rst").write_bytes(b"cambio")
        with self.assertRaises(ValueError):
            build(self.source, self.path)
        self.assertFalse((self.path / "corpus.db").exists())

    def test_modified_manifest_rejected(self):
        path = self.path / "manifest.jsonl"
        path.write_text(path.read_text().replace("Doc/train.rst", "../otro.rst"))
        with self.assertRaises(ValueError):
            build(self.source, self.path)
        self.assertFalse((self.path / "corpus.db").exists())

    def test_detects_altered_and_deleted_rows(self):
        build(self.source, self.path)
        corpus = Corpus(self.path)
        with closing(sqlite3.connect(corpus.database)) as con:
            con.execute("UPDATE documents SET text = 'otro'")
            con.commit()
        with self.assertRaisesRegex(ValueError, "Contenido alterado"):
            list(corpus.iter_texts("train"))
        with closing(sqlite3.connect(corpus.database)) as con:
            con.execute("DELETE FROM documents WHERE rowid = 1")
            con.commit()
        with self.assertRaisesRegex(ValueError, "conjunto de documentos"):
            list(corpus.iter_texts("train"))
