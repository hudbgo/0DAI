"""Verifica la documentación de CPython y genera un manifiesto por contenido."""
import argparse
import hashlib
import json
import re
from pathlib import Path

from engine.data.sources.local import LocalSource
from engine.data.split import split_for_hash
from engine.safe_save import safe_save


def read_file(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Se requiere un archivo regular: {path}")
    return path.read_bytes()


def read_checksums(source: Path) -> dict[str, str]:
    checksums = {}
    lines = read_file(source / "SHA256SUMS").decode("utf-8").splitlines()
    for number, line in enumerate(lines, 1):
        digest, _, name = line.partition("  ")
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or not name or name in checksums:
            raise ValueError(f"Entrada inválida o repetida en SHA256SUMS, línea {number}")
        checksums[name] = digest
    return checksums


def build_manifest(source: Path) -> list[dict]:
    if source.is_symlink() or not source.is_dir():
        raise ValueError(f"Directorio de origen inválido: {source}")

    # Las rutas se obtienen del directorio local, nunca de SHA256SUMS.
    pending = read_checksums(source)

    def verify(name, digest):
        if pending.pop(name, None) != digest:
            raise ValueError(f"Archivo sin registrar o SHA-256 incorrecto: {name}")

    info = read_file(source / "SOURCE.txt")
    verify("SOURCE.txt", hashlib.sha256(info).hexdigest())
    verify("LICENSE", hashlib.sha256(read_file(source / "LICENSE")).hexdigest())
    fields = {}
    for line in info.decode("utf-8").splitlines():
        key, separator, value = line.partition(" = ")
        if separator and key in ("Repositorio", "Revisión", "Documentación"):
            if key in fields or not value.strip():
                raise ValueError(f"Campo repetido o vacío en SOURCE.txt: {key}")
            fields[key] = value.strip()
    if len(fields) != 3 or not re.fullmatch(r"[0-9a-f]{40}", fields["Revisión"]):
        raise ValueError("Procedencia incompleta o revisión inválida en SOURCE.txt")

    documents = LocalSource(
        source / "Doc",
        source=fields["Repositorio"],
        category="documentación",
        license=fields["Documentación"],
        language="en",
        revision=fields["Revisión"]
    )
    rows = {}
    for doc in documents.collect():
        name = "Doc/" + doc.metadata["relative_path"]
        digest = doc.content_hash
        verify(name, digest)
        if digest in rows:
            rows[digest]["duplicate_paths"].append(name)
            continue

        rows[digest] = {
            "source": doc.source,
            "revision": doc.metadata["revision"],
            "license": doc.license,
            "category": doc.category,
            "language": doc.language,
            "relative_path": name,
            "duplicate_paths": [],
            "content_hash": digest,
            "size_bytes": len(doc.text.encode("utf-8")),
            "split": split_for_hash(digest)
        }

    if pending:
        raise ValueError(f"Faltan archivos registrados, por ejemplo: {min(pending)}")
    if not rows:
        raise ValueError("No hay documentos .rst")
    return [rows[key] for key in sorted(rows)]


def prepare(source: Path, output: Path) -> list[dict]:
    rows = build_manifest(source)
    with safe_save(output) as staged, staged.open("x", encoding="utf-8", newline="\n") as manifest:
        for row in rows:
            manifest.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    rows = prepare(args.source, args.output)
    duplicates = sum(len(row["duplicate_paths"]) for row in rows)
    total = sum(row["size_bytes"] for row in rows)
    print(f"Archivos .rst: {len(rows) + duplicates} | Duplicados exactos: {duplicates}")
    print(f"Documentos únicos: {len(rows)} | Bytes únicos: {total}")
    for split in ("train", "validation", "test"):
        group = [row for row in rows if row["split"] == split]
        size = sum(row["size_bytes"] for row in group)
        print(f"{split}: {len(group)} documentos ({len(group) / len(rows):.2%}), {size} bytes")
    print(f"Manifiesto: {args.output}")


if __name__ == "__main__":
    main()
