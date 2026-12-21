import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from engine.data.split import split_for_hash
from experiments.prepare_corpus import prepare


class PrepareCorpusTest(unittest.TestCase):

    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.source = root / "source"
        self.output = root / "split" / "manifest.jsonl"
        self.docs = self.source / "Doc"
        self.docs.mkdir(parents=True)
        (self.source / "SOURCE.txt").write_text(
            "Repositorio = ejemplo\n"
            f"Revisión = {'a' * 40}\n"
            "Documentación = licencia de prueba\n",
            encoding="utf-8"
        )
        (self.source / "LICENSE").write_bytes(b"licencia de prueba")
        (self.docs / "a.rst").write_bytes("Índice\r\n".encode("utf-8"))
        self.write_checksums()

    def write_checksums(self, reverse=False):
        paths = [self.source / "LICENSE", self.source / "SOURCE.txt"]
        paths.extend(self.docs.rglob("*.rst"))
        lines = []
        for path in sorted(paths, reverse=reverse):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            lines.append(f"{digest}  {path.relative_to(self.source).as_posix()}\n")
        (self.source / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")

    def test_split_boundaries(self):
        for bucket, name in [(0, "train"), (84, "train"), (85, "validation"),
                             (94, "validation"), (95, "test"), (99, "test")]:
            with self.subTest(bucket=bucket):
                self.assertEqual(split_for_hash(f"{bucket:064x}"), name)
        with self.assertRaises(ValueError):
            split_for_hash("1234")

    def test_unique_content_and_provenance(self):
        data = (self.docs / "a.rst").read_bytes()
        (self.docs / "guia").mkdir()
        (self.docs / "guia" / "copia.rst").write_bytes(data)
        self.write_checksums()

        prepare(self.source, self.output)
        row = json.loads(self.output.read_text(encoding="utf-8"))
        self.assertEqual(row["content_hash"], hashlib.sha256(data).hexdigest())
        self.assertEqual(row["relative_path"], "Doc/a.rst")
        self.assertEqual(row["duplicate_paths"], ["Doc/guia/copia.rst"])
        self.assertEqual(row["size_bytes"], len(data))
        self.assertEqual(row["source"], "ejemplo")
        self.assertEqual(row["revision"], "a" * 40)
        self.assertEqual(row["license"], "licencia de prueba")

    def test_reproducible_disjoint_and_stable_when_adding_files(self):
        for i in range(100):
            (self.docs / f"{i}.rst").write_bytes(f"Documento {i}".encode())
        self.write_checksums()
        rows = prepare(self.source, self.output)
        original = {row["content_hash"]: row["split"] for row in rows}
        self.assertEqual(len(rows), 101)
        self.assertEqual(len(original), len(rows))
        self.assertEqual(set(original.values()), {"train", "validation", "test"})

        self.write_checksums(reverse=True)
        other = self.output.with_name("second.jsonl")
        prepare(self.source, other)
        self.assertEqual(self.output.read_bytes(), other.read_bytes())

        (self.docs / "nuevo.rst").write_bytes(b"Nuevo")
        self.write_checksums()
        more = prepare(self.source, self.output.with_name("third.jsonl"))
        updated = {row["content_hash"]: row["split"] for row in more}
        self.assertEqual(len(updated), 102)
        self.assertTrue(original.items() <= updated.items())

    def test_integrity_errors_do_not_publish_manifest(self):
        for name in ("Doc/a.rst", "LICENSE", "SOURCE.txt", "Doc/extra.rst"):
            with self.subTest(name=name):
                path = self.source / name
                original = path.read_bytes() if path.exists() else None
                path.write_bytes(b"Alterado")
                with self.assertRaises(ValueError):
                    prepare(self.source, self.output)
                self.assertFalse(self.output.exists())
                if original is None:
                    path.unlink()
                else:
                    path.write_bytes(original)

        (self.docs / "a.rst").unlink()
        with self.assertRaises(ValueError):
            prepare(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_repeated_checksum_entry(self):
        checksums = self.source / "SHA256SUMS"
        checksums.write_bytes(checksums.read_bytes() * 2)
        with self.assertRaises(ValueError):
            prepare(self.source, self.output)
        self.assertFalse(self.output.exists())

    def test_does_not_overwrite_existing_output(self):
        self.output.parent.mkdir()
        self.output.write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            prepare(self.source, self.output)
        self.assertEqual(self.output.read_bytes(), b"original")

    def test_interrupted_write_can_be_retried(self):
        (self.docs / "b.rst").write_bytes(b"segundo")
        self.write_checksums()
        with patch("experiments.prepare_corpus.json.dumps",
                   side_effect=["{}", OSError("corte de escritura")]):
            with self.assertRaisesRegex(OSError, "corte de escritura"):
                prepare(self.source, self.output)
        self.assertFalse(self.output.exists())
        rows = prepare(self.source, self.output)
        self.assertEqual(len(rows), 2)
        self.assertEqual([json.loads(line) for line in
                          self.output.read_text(encoding="utf-8").splitlines()], rows)
        with self.assertRaises(FileExistsError):
            prepare(self.source, self.output)


if __name__ == "__main__":
    unittest.main()
