
import json
import sqlite3
from collections.abc import Iterable

from pathlib import Path

from engine.data.document import Document


class DocumentStore:

    def __init__(self, path: str | Path):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.connection = sqlite3.connect(
            self.path
        )

        self.connection.execute(
            "PRAGMA journal_mode=WAL"
        )

        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                content_hash TEXT PRIMARY KEY,
                text TEXT NOT NULL,
                source TEXT NOT NULL,
                category TEXT NOT NULL,
                license TEXT NOT NULL,
                language TEXT NOT NULL,
                metadata TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        self.connection.commit()

    def add(self, document: Document) -> bool:
        with self.connection:
            return self._insert(document)

    def add_many(self, documents: Iterable[Document]) -> tuple[int, int]:
        """Confirma el lote completo o revierte también sus procedencias."""
        added = duplicates = 0
        with self.connection:
            for document in documents:
                if self._insert(document):
                    added += 1
                else:
                    duplicates += 1
        return added, duplicates

    def _insert(self, document: Document) -> bool:
        digest = document.content_hash
        metadata = json.dumps(document.metadata, ensure_ascii=False, sort_keys=True)
        origin = (document.source, document.category, document.license, document.language)

        cursor = self.connection.execute("""
            INSERT INTO documents
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(content_hash) DO NOTHING
        """, (digest, document.text, *origin, metadata, document.created_at))
        if cursor.rowcount == 1:
            return True

        # La primera procedencia permanece en documents, incluso en bases antiguas.
        first = self.connection.execute("""
            SELECT source, category, license, language, metadata FROM documents
            WHERE content_hash = ?
        """, (digest,)).fetchone()
        if first[:4] == origin and json.loads(first[4]) == json.loads(metadata):
            return False
        self.connection.execute("""
            CREATE TABLE IF NOT EXISTS document_origins (
                content_hash TEXT NOT NULL REFERENCES documents(content_hash),
                source TEXT NOT NULL, category TEXT NOT NULL, license TEXT NOT NULL,
                language TEXT NOT NULL, metadata TEXT NOT NULL, created_at TEXT NOT NULL,
                UNIQUE(content_hash, source, category, license, language, metadata)
            )
        """)
        self.connection.execute("""
            INSERT INTO document_origins VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(content_hash, source, category, license, language, metadata) DO NOTHING
        """, (digest, *origin, metadata, document.created_at))
        return False

    def iter_origins(self, content_hash: str, *, use: str | None = None):
        """Filtra por el uso declarado en cada origen sin combinar permisos."""
        query = """
            SELECT source, category, license, language, metadata, created_at
            FROM documents WHERE content_hash = ?
        """
        params = [content_hash]
        if self.connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='document_origins'"
        ).fetchone():
            query += """
                UNION ALL SELECT source, category, license, language, metadata, created_at
                FROM document_origins WHERE content_hash = ?
            """
            params.append(content_hash)
        cursor = self.connection.execute(query, params)
        columns = [field[0] for field in cursor.description]
        for row in cursor:
            origin = dict(zip(columns, row))
            origin["metadata"] = json.loads(origin["metadata"])
            allowed = origin["metadata"].get("allowed_uses")
            if use is None or (isinstance(allowed, list) and use in allowed):
                yield origin

    def count(self) -> int:

        result = self.connection.execute(
            "SELECT COUNT(*) FROM documents"
        ).fetchone()

        return result[0]

    def statistics(self) -> dict:

        rows = self.connection.execute("""
            SELECT category, COUNT(*)
            FROM documents
            GROUP BY category
        """).fetchall()

        return dict(rows)

    def iter_documents(self):

        cursor = self.connection.execute(
            "SELECT * FROM documents"
        )

        columns = [
            column[0]
            for column in cursor.description
        ]

        for row in cursor:

            document = dict(zip(columns, row))

            document["metadata"] = json.loads(
                document["metadata"]
            )

            yield document

    def close(self):

        self.connection.close()
