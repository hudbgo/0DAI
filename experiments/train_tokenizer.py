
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


def special_ids(tokenizer):
    vocab = tokenizer.get_vocab()
    ids = {token: vocab[token] for token in tokenizer.SPECIAL_TOKENS}
    if list(ids.values()) != list(range(len(ids))):
        raise ValueError("Los IDs de los tokens especiales no coinciden")
    return ids


def load_corpus_tokenizer(corpus: Corpus):
    path = corpus.path / "tokenizer.json"
    meta = corpus.path / "tokenizer_meta.json"
    if path.is_symlink() or meta.is_symlink():
        raise ValueError("El tokenizador no admite enlaces simbólicos")
    metadata = json.loads(meta.read_text(encoding="utf-8"))
    if metadata["manifest_sha256"] != corpus.manifest_sha256:
        raise ValueError("El tokenizador pertenece a otro manifiesto")
    if hashlib.sha256(path.read_bytes()).hexdigest() != metadata["tokenizer_sha256"]:
        raise ValueError("SHA-256 del tokenizador incorrecto")

    tokenizer = ODAITokenizer()
    tokenizer.load(path)
    if (tokenizer.get_vocab_size() != metadata["vocab_size"]
            or special_ids(tokenizer) != metadata["special_ids"]):
        raise ValueError("Vocabulario incompatible con los metadatos")
    return tokenizer, metadata


def train_corpus_tokenizer(path: Path) -> dict:
    corpus = Corpus(path)
    output = path / "tokenizer.json"
    meta = path / "tokenizer_meta.json"
    for target in (output, meta):
        check_destination(target)

    tokenizer = ODAITokenizer(vocab_size=8192)
    tokenizer.train_from_iterator(corpus.iter_texts("train"))

    with TemporaryDirectory(dir=path) as folder:
        staged = Path(folder) / output.name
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

        metadata = {
            "manifest_sha256": corpus.manifest_sha256,
            "tokenizer_sha256": hashlib.sha256(staged.read_bytes()).hexdigest(),
            "vocab_size": restored.get_vocab_size(),
            "special_ids": special_ids(restored),
            "train_documents": documents,
            "train_tokens": tokens
        }
        staged_meta = Path(folder) / meta.name
        staged_meta.write_text(
            json.dumps(metadata, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        os.link(staged, output)
        os.link(staged_meta, meta)
    return metadata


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
