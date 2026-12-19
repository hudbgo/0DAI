
from pathlib import Path

from core.language.tokenizer import ODAITokenizer


ROOT = Path(__file__).resolve().parents[1]

CORPUS = ROOT / "data/tokenizer"
OUTPUT = ROOT / "models/tokenizer/tokenizer.json"


def run():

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
    run()
