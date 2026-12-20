"""Importa documentos locales con python -m experiments.ingest_documents."""
import argparse
from contextlib import closing
from pathlib import Path

from engine.data.sources.base import BaseSource
from engine.data.sources.local import LocalSource
from engine.data.storage import DocumentStore


def ingest(source: BaseSource, database: str | Path) -> tuple[int, int]:
    """Devuelve el número de altas y de duplicados, en ese orden."""
    added = 0
    duplicates = 0

    with closing(DocumentStore(database)) as store:
        for document in source.collect():
            if store.add(document):
                added += 1
            else:
                duplicates += 1

    return added, duplicates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Directorio de entrada")
    parser.add_argument("--database", required=True, type=Path, help="Destino SQLite")
    parser.add_argument("--source", required=True, help="Procedencia de los textos")
    parser.add_argument("--category", required=True)
    parser.add_argument("--license", required=True)
    parser.add_argument("--language", default="unknown")
    parser.add_argument("--extension", default=".rst", help="Extensión con punto")
    parser.add_argument("--revision", help="Revisión de la fuente, si se conoce")
    args = parser.parse_args()

    source = LocalSource(
        args.root,
        source=args.source,
        category=args.category,
        license=args.license,
        language=args.language,
        extension=args.extension,
        revision=args.revision
    )
    added, duplicates = ingest(source, args.database)
    print(f"Altas: {added} | Duplicados: {duplicates}")


if __name__ == "__main__":
    main()
