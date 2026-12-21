"""0DAI · Comprobación local de la referencia P15."""
import argparse
import hashlib
import re
from pathlib import Path


def verify_p15(root: Path) -> int:
    """Comprueba el inventario antes de cargar cualquier modelo."""
    inventory = root / "docs" / "0DAI-BASELINE-P15.md"
    text = inventory.read_text(encoding="utf-8")
    entries = re.findall(
        r"^([0-9a-f]{64})  (models/language/cpython-v1/"
        r"(?:evaluation\.json|(?:base|large)/(?:best\.pt|last\.pt|metrics\.jsonl))"
        r"|datasets/cpython-3\.13-split-v1/"
        r"(?:corpus\.db|manifest\.jsonl|tokenizer\.json|tokenizer_meta\.json))$",
        text, re.MULTILINE
    )
    if len(entries) != 11 or len({name for _, name in entries}) != 11:
        raise ValueError("Inventario P15 incompleto o repetido")
    for expected, name in entries:
        path = root / name
        if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
            raise ValueError(f"Ruta de P15 no válida: {name}")
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != expected:
            raise ValueError(f"SHA-256 incorrecto: {name}")
    return len(entries)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     epilog="Para la terminal usa python -m experiments.complete --help")
    parser.add_argument("--verify-p15", action="store_true",
                        help="Contrastar los 11 archivos con el inventario SHA-256")
    args = parser.parse_args()
    if not args.verify_p15:
        parser.print_help()
        return
    try:
        count = verify_p15(Path(__file__).resolve().parent)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(f"P15 · {count}/11 huellas SHA-256 verificadas")


if __name__ == "__main__":
    main()
