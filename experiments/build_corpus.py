"""Importa la partición de CPython verificada en una base SQLite independiente."""
import argparse
import os
from collections import Counter
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from engine.data.corpus import Corpus
from engine.data.document import Document
from engine.data.storage import DocumentStore
from experiments.prepare_corpus import build_manifest, read_file


def build(source: Path, corpus: Path) -> dict:
    index = Corpus(corpus)
    if build_manifest(source) != index.rows:
        raise ValueError("El manifiesto no coincide con los documentos verificados")

    rows = [
        row for row in index.rows
        if read_file(source / row["relative_path"]).decode("utf-8").strip()
    ]
    documents_sha256 = index.documents_hash(row["content_hash"] for row in rows)
    counts = Counter(row["split"] for row in rows)
    empty = len(index.rows) - len(rows)

    if index.database.exists():
        for split in ("train", "validation", "test"):
            if sum(1 for _ in index.iter_texts(split)) != counts[split]:
                raise ValueError("La base existente no coincide con el corpus")
        return {"added": 0, "duplicates": len(rows), "empty": empty, "counts": dict(counts)}

    with TemporaryDirectory(dir=index.path) as folder:
        # DocumentStore confirma cada alta. Solo publicamos la base una vez completa.
        staged = Path(folder) / "corpus.db"
        with closing(DocumentStore(staged)) as store:
            for row in rows:
                text = read_file(source / row["relative_path"]).decode("utf-8")
                document = Document(
                    text=text,
                    source=row["source"],
                    category=row["category"],
                    license=row["license"],
                    language=row["language"],
                    metadata=index.metadata(row, documents_sha256)
                )
                if document.content_hash != row["content_hash"]:
                    raise ValueError(f"El documento ha cambiado: {row['relative_path']}")
                if not store.add(document):
                    raise ValueError(f"Alta rechazada: {row['relative_path']}")

            if not counts or store.count() != counts.total():
                raise ValueError("Número de documentos importados incorrecto")
            if store.connection.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Falló la comprobación de integridad de SQLite")

        os.link(staged, index.database)

    return {"added": len(rows), "duplicates": 0, "empty": empty, "counts": dict(counts)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.source, args.corpus)
    print(f"Altas: {result['added']} | Duplicados: {result['duplicates']} | "
          f"Vacíos descartados: {result['empty']}")
    print(f"Documentos por partición: {result['counts']}")
    print(f"Base verificada: {args.corpus / 'corpus.db'}")


if __name__ == "__main__":
    main()
