"""Acceso por partición al corpus de documentos verificados."""
import hashlib
import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

from engine.data.split import split_for_hash


class Corpus:

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.database = self.path / "corpus.db"
        manifest = self.path / "manifest.jsonl"
        if self.path.is_symlink() or manifest.is_symlink() or self.database.is_symlink():
            raise ValueError("El corpus no admite enlaces simbólicos")

        data = manifest.read_bytes()
        self.manifest_sha256 = hashlib.sha256(data).hexdigest()
        self.rows = [json.loads(line) for line in data.decode("utf-8").splitlines()]
        hashes = set()
        for row in self.rows:
            digest = row["content_hash"]
            if digest in hashes or row["split"] != split_for_hash(digest):
                raise ValueError("Contenido repetido o partición incorrecta en el manifiesto")
            hashes.add(digest)
        if not hashes:
            raise ValueError("Manifiesto vacío")

    @staticmethod
    def documents_hash(hashes) -> str:
        return hashlib.sha256("".join(sorted(hashes)).encode("ascii")).hexdigest()

    def metadata(self, row: dict, documents_sha256: str) -> dict:
        return {
            "manifest_sha256": self.manifest_sha256,
            "documents_sha256": documents_sha256,
            "revision": row["revision"],
            "relative_path": row["relative_path"],
            "duplicate_paths": row["duplicate_paths"],
            "split": row["split"]
        }

    def iter_texts(self, split: str) -> Iterator[str]:
        """Lee únicamente los textos solicitados de una base ya importada."""
        if split not in ("train", "validation", "test"):
            raise ValueError(f"Partición desconocida: {split}")

        # El iterador de BPE puede pedir lotes desde distintos hilos. Cada
        # generador conserva su propia conexión de solo lectura a la base cerrada.
        uri = self.database.resolve().as_uri() + "?mode=ro&immutable=1"
        with closing(sqlite3.connect(uri, uri=True, check_same_thread=False)) as connection:
            hashes = {item[0] for item in connection.execute("SELECT content_hash FROM documents")}
            if not hashes or not hashes.issubset(row["content_hash"] for row in self.rows):
                raise ValueError("La base no corresponde al manifiesto")
            documents_sha256 = self.documents_hash(hashes)
            stored = connection.execute("SELECT metadata FROM documents LIMIT 1").fetchone()
            header = json.loads(stored[0])
            if (header["documents_sha256"] != documents_sha256
                    or header["manifest_sha256"] != self.manifest_sha256):
                raise ValueError("El conjunto de documentos o el manifiesto ha cambiado")

            for row in self.rows:
                digest = row["content_hash"]
                if row["split"] != split or digest not in hashes:
                    continue
                text, metadata, source, category, license, language = connection.execute(
                    "SELECT text, metadata, source, category, license, language "
                    "FROM documents WHERE content_hash = ?",
                    (digest,)
                ).fetchone()
                origin = (row["source"], row["category"], row["license"], row["language"])
                if ((source, category, license, language) != origin
                        or json.loads(metadata) != self.metadata(row, documents_sha256)):
                    raise ValueError(f"Metadatos incompatibles: {row['relative_path']}")
                if hashlib.sha256(text.encode("utf-8")).hexdigest() != digest:
                    raise ValueError(f"Contenido alterado: {row['relative_path']}")
                yield text
