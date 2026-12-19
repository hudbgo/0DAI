
import json
import sqlite3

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

        cursor = self.connection.execute("""
            INSERT OR IGNORE INTO documents
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            document.content_hash,
            document.text,
            document.source,
            document.category,
            document.license,
            document.language,
            json.dumps(
                document.metadata,
                ensure_ascii=False
            ),
            document.created_at
        ))

        self.connection.commit()

        return cursor.rowcount == 1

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
