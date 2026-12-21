import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from engine.data.document import Document
from engine.data.sources.local import LocalSource
from engine.data.storage import DocumentStore
from experiments.ingest_documents import ingest


class IngestDocumentsTest(unittest.TestCase):

    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.root = self.folder / "Doc"
        self.root.mkdir()
        self.database = self.folder / "corpus.db"
        self.source = LocalSource(
            self.root,
            source="manual de prueba",
            category="documentación",
            license="licencia de prueba",
            language="es",
            revision="r1"
        )

    def test_repeated_import_preserves_documents(self):
        texts = {
            "index.rst": "Índice de ejemplo\r\n",
            "guia/intro.rst": "Introducción a la guía\n"
        }
        (self.root / "guia").mkdir()
        for name, text in texts.items():
            (self.root / name).write_bytes(text.encode("utf-8"))
        (self.root / "otro.txt").write_text("Otro texto", encoding="utf-8")

        with self.assertLogs("engine.data.sources.local", level="WARNING") as logs:
            self.assertEqual(ingest(self.source, self.database), (2, 0))
            self.assertEqual(ingest(self.source, self.database), (0, 2))
        self.assertIn("otro.txt", "\n".join(logs.output))

        with closing(DocumentStore(self.database)) as store:
            self.assertEqual(store.count(), 2)
            rows = list(store.iter_documents())

        self.assertEqual(
            {row["metadata"]["relative_path"]: row["text"] for row in rows},
            texts
        )
        for row in rows:
            self.assertEqual(row["source"], "manual de prueba")
            self.assertEqual(row["category"], "documentación")
            self.assertEqual(row["license"], "licencia de prueba")
            self.assertEqual(row["language"], "es")
            self.assertEqual(row["metadata"]["revision"], "r1")

    def test_skips_symbolic_links(self):
        outside = self.folder / "fuera"
        outside.mkdir()
        target = outside / "externo.rst"
        target.write_text("Texto externo", encoding="utf-8")
        try:
            (self.root / "enlace.rst").symlink_to(target)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                self.skipTest("Windows no concede el privilegio de crear enlaces simbólicos")
            raise
        (self.root / "carpeta").symlink_to(outside, target_is_directory=True)

        with self.assertLogs("engine.data.sources.local", level="WARNING") as logs:
            self.assertEqual(list(self.source.collect()), [])
        warnings = "\n".join(logs.output)
        self.assertIn("enlace.rst", warnings)
        self.assertIn("carpeta", warnings)

    def test_link_is_rejected_before_reading(self):
        (self.root / "enlace.rst").touch()
        with patch.object(Path, "is_symlink", return_value=True), \
                patch.object(Path, "read_text", side_effect=AssertionError), \
                self.assertLogs("engine.data.sources.local", level="WARNING"):
            self.assertEqual(list(self.source.collect()), [])

    def test_interrupted_import_is_atomic_and_retryable(self):
        source = Mock()
        a = Document("a", "origen", "doc", "L1")
        b = Document("b", "origen", "doc", "L1")

        def broken():
            yield a
            raise OSError("corte de lectura")

        source.collect.side_effect = broken
        with self.assertRaisesRegex(OSError, "corte de lectura"):
            ingest(source, self.database)
        with closing(DocumentStore(self.database)) as store:
            self.assertEqual(store.count(), 0)
        source.collect.side_effect = None
        source.collect.return_value = [a, b]
        self.assertEqual(ingest(source, self.database), (2, 0))
        self.assertEqual(ingest(source, self.database), (0, 2))

    def test_permissions_are_scoped_to_each_origin(self):
        source = Mock()
        first = Document("texto", "A", "doc", "L1", metadata={"allowed_uses": ["train"]})
        second = Document("texto", "B", "doc", "L2", metadata={"allowed_uses": ["read"]})
        source.collect.return_value = [first]
        self.assertEqual(ingest(source, self.database), (1, 0))
        source.collect.return_value = [second, first]
        for _ in range(2):
            self.assertEqual(ingest(source, self.database), (0, 2))
        with closing(DocumentStore(self.database)) as store:
            self.assertEqual(store.count(), 1)
            self.assertEqual([o["license"] for o in store.iter_origins(first.content_hash)],
                             ["L1", "L2"])
            for use, expected in (("train", ["A"]), ("read", ["B"]), ("publish", [])):
                self.assertEqual([o["source"] for o in store.iter_origins(first.content_hash,
                                                                          use=use)], expected)
            self.assertEqual(list(store.iter_documents())[0]["metadata"], first.metadata)

    def test_failed_duplicate_batch_preserves_original_only(self):
        first = Document("texto", "A", "doc", "L1")
        other = Document("texto", "B", "doc", "L2", metadata={"allowed_uses": ["train"]})

        def broken():
            yield other
            raise OSError("corte de lectura")

        with closing(DocumentStore(self.database)) as store:
            self.assertTrue(store.add(first))
            self.assertEqual(list(store.iter_origins(first.content_hash, use="train")), [])
            with self.assertRaisesRegex(OSError, "corte de lectura"):
                store.add_many(broken())
        with closing(DocumentStore(self.database)) as store:
            self.assertEqual([o["source"] for o in store.iter_origins(first.content_hash)], ["A"])
            self.assertEqual(list(store.iter_origins(first.content_hash, use="train")), [])
            self.assertFalse(store.add(other))
            self.assertEqual([o["source"] for o in store.iter_origins(first.content_hash,
                                                                      use="train")], ["B"])


if __name__ == "__main__":
    unittest.main()
