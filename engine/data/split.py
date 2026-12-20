"""Partición estable de documentos por el SHA-256 de su contenido."""
import re


def split_for_hash(content_hash: str) -> str:
    """Asigna aproximadamente un 85/10/5 sin depender del resto del corpus."""
    if not re.fullmatch(r"[0-9a-f]{64}", content_hash):
        raise ValueError("Se requiere un SHA-256 hexadecimal en minúsculas")

    bucket = int(content_hash, 16) % 100
    if bucket < 85:
        return "train"
    if bucket < 95:
        return "validation"
    return "test"
