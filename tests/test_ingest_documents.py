import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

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
        (self.root / "enlace.rst").symlink_to(target)
        (self.root / "carpeta").symlink_to(outside, target_is_directory=True)

        with self.assertLogs("engine.data.sources.local", level="WARNING") as logs:
            self.assertEqual(list(self.source.collect()), [])
        warnings = "\n".join(logs.output)
        self.assertIn("enlace.rst", warnings)
        self.assertIn("carpeta", warnings)


if __name__ == "__main__":
    unittest.main()
