
import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from core.language.tokenizer import ODAITokenizer
from engine.data.corpus import Corpus
from engine.safe_save import check_destination


ROOT = Path(__file__).resolve().parents[1]

CORPUS = ROOT / "data/tokenizer"
OUTPUT = ROOT / "models/tokenizer/tokenizer.json"
_PENDING = ".tokenizer.pending.json"


def special_ids(tokenizer):
    vocab = tokenizer.get_vocab()
    ids = {token: vocab[token] for token in tokenizer.SPECIAL_TOKENS}
    if list(ids.values()) != list(range(len(ids))):
        raise ValueError("Los IDs de los tokens especiales no coinciden")
    return ids


def load_corpus_tokenizer(corpus: Corpus):
    path = corpus.path / "tokenizer.json"
    meta = corpus.path / "tokenizer_meta.json"
    pending = corpus.path / _PENDING
    if any(item.is_symlink() for item in (path, meta, pending)):
        raise ValueError("El tokenizador no admite enlaces simbólicos")
    if pending.exists():
        raise FileNotFoundError("Publicación pendiente. Repite el guardado del tokenizador")
    if not path.is_file() or not meta.is_file():
        raise FileNotFoundError("Falta el tokenizador o sus metadatos")
    metadata = json.loads(meta.read_text(encoding="utf-8"))
    return _verified_tokenizer(corpus, path, metadata), metadata


def _verified_tokenizer(corpus, path, metadata):
    if not isinstance(metadata, dict) or metadata.get("manifest_sha256") != corpus.manifest_sha256:
        raise ValueError("El tokenizador pertenece a otro manifiesto")
    if hashlib.sha256(path.read_bytes()).hexdigest() != metadata.get("tokenizer_sha256"):
        raise ValueError("SHA-256 del tokenizador incorrecto")

    tokenizer = ODAITokenizer()
    tokenizer.load(path)
    if (tokenizer.get_vocab_size() != metadata.get("vocab_size")
            or special_ids(tokenizer) != metadata.get("special_ids")):
        raise ValueError("Vocabulario incompatible con los metadatos")
    return tokenizer


def _metadata_bytes(metadata):
    return (json.dumps(metadata, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _journal_bytes(model, metadata):
    # La huella de los metadatos cubre también tokenizer_sha256.
    record = {
        "format": "0DAI-tokenizer-v1",
        "tokenizer": model.decode("utf-8"),
        "metadata": metadata,
        "metadata_sha256": hashlib.sha256(_metadata_bytes(metadata)).hexdigest()
    }
    return json.dumps(record, sort_keys=True, ensure_ascii=False).encode("utf-8")


def _recover(corpus, staged, journal):
    record = json.loads(journal)
    if (not isinstance(record, dict) or not isinstance(record.get("tokenizer"), str)
            or not isinstance(record.get("metadata"), dict)):
        raise ValueError("Registro pendiente del tokenizador inválido")
    model = record["tokenizer"].encode("utf-8")
    metadata = record["metadata"]
    if journal != _journal_bytes(model, metadata):
        raise ValueError("Formato o integridad del registro pendiente incorrectos")
    staged.write_bytes(model)
    _verified_tokenizer(corpus, staged, metadata)
    return model, metadata


def _existing_file(path):
    try:
        check_destination(path)
    except FileExistsError:
        if not path.is_file():
            raise ValueError(f"Se esperaba un archivo ordinario: {path}")
        return True
    return False


def _publish(files, pending, identity, journal):
    # Comprobar ambos destinos antes de completar cualquiera de los dos.
    missing = []
    for staged, target, expected in files:
        if not _existing_file(target):
            missing.append((staged, target))
        elif target.read_bytes() != expected:
            raise FileExistsError(f"El archivo no coincide con el registro pendiente: {target}")
    for staged, target in missing:
        os.link(staged, target)

    for _, target, expected in files:
        if not _existing_file(target) or target.read_bytes() != expected:
            raise FileExistsError(f"El archivo ha cambiado: {target}")
    if not os.path.samestat(identity, pending.lstat()) or pending.read_bytes() != journal:
        raise FileExistsError(f"El registro pendiente ha cambiado: {pending}")
    pending.unlink()


def train_corpus_tokenizer(path: Path) -> dict:
    """Publica el par verificado o completa un guardado pendiente sin reentrenar."""
    corpus = Corpus(path)
    output = path / "tokenizer.json"
    meta = path / "tokenizer_meta.json"
    pending = path / _PENDING
    recovering = _existing_file(pending)
    if not recovering:
        for target in (output, meta):
            check_destination(target)

    with TemporaryDirectory(dir=path) as folder:
        staged = Path(folder) / output.name
        staged_meta = Path(folder) / meta.name
        if recovering:
            identity = pending.lstat()
            journal = pending.read_bytes()
            model, metadata = _recover(corpus, staged, journal)
        else:
            model, metadata = _train_and_verify(corpus, staged)
            journal = _journal_bytes(model, metadata)
            staged_pending = Path(folder) / pending.name
            staged_pending.write_bytes(journal)
            identity = staged_pending.stat()
            for target in (output, meta, pending):
                check_destination(target)
            os.link(staged_pending, pending)

        meta_bytes = _metadata_bytes(metadata)
        staged_meta.write_bytes(meta_bytes)
        files = [(staged, output, model), (staged_meta, meta, meta_bytes)]
        _publish(files, pending, identity, journal)
    return metadata


def _train_and_verify(corpus, staged):
    tokenizer = ODAITokenizer(vocab_size=8192)
    tokenizer.train_from_iterator(corpus.iter_texts("train"))
    tokenizer.save(staged)
    restored = ODAITokenizer()
    restored.load(staged)
    if restored.get_vocab() != tokenizer.get_vocab():
        raise ValueError("El vocabulario cambió al recuperar el tokenizador")

    documents = 0
    tokens = 0
    for text in corpus.iter_texts("train"):
        ids = restored.encode(text)
        if restored.decode(ids) != text or ids != tokenizer.encode(text):
            raise ValueError(f"Codificación no reversible en el documento {documents + 1}")
        documents += 1
        tokens += len(ids)
    if not documents:
        raise ValueError("Partición de entrenamiento vacía")

    model = staged.read_bytes()
    metadata = {
        "manifest_sha256": corpus.manifest_sha256,
        "tokenizer_sha256": hashlib.sha256(model).hexdigest(),
        "vocab_size": restored.get_vocab_size(),
        "special_ids": special_ids(restored),
        "train_documents": documents,
        "train_tokens": tokens
    }
    return model, metadata


def run():

    check_destination(OUTPUT)
    files = sorted(
        str(path)
        for path in CORPUS.rglob("*.txt")
    )

    if not files:
        raise RuntimeError("No hay archivos de entrenamiento")

    tokenizer = ODAITokenizer(vocab_size=8192)

    print("Entrenando tokenizador...")
    print(f"Archivos: {len(files)}")

    tokenizer.train(files)
    tokenizer.save(OUTPUT)

    print(f"Vocabulario: {tokenizer.get_vocab_size()}")
    print(f"Modelo guardado en: {OUTPUT}")

    restored = ODAITokenizer()
    restored.load(OUTPUT)

    samples = [
        "Linux kernel memory management",
        "La red neuronal aprende",
        "def forward(self, x):",
        "192.168.1.100",
        "Texto desconocido: ñ, €, 日本語",
    ]

    for text in samples:

        ids = restored.encode(text)
        tokens = restored.tokenize(text)
        decoded = restored.decode(ids)

        print(f"\nTexto: {text}")
        print(f"Tokens: {tokens}")
        print(f"IDs: {ids}")
        print(f"Decodificado: {decoded}")

        assert decoded == text
        assert ids == tokenizer.encode(text)

    print("\nTodas las pruebas superadas")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path)
    args = parser.parse_args()
    if args.corpus is None:
        run()
    else:
        print(json.dumps(train_corpus_tokenizer(args.corpus), indent=2))
