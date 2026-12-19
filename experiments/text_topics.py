"""C. python -m experiments.text_topics"""
import re

import torch
from torch import nn

from core.text.encoder import TextEncoder
from engine.training.trainer import Trainer

TOPICS = ["almacenamiento", "conectividad", "memoria"]
TRAIN = [
    ("disco casi lleno", 0), ("espacio en disco", 0), ("volumen sin espacio", 0),
    ("volumen lleno", 0), ("disco con poco espacio", 0),
    ("fallo de conexión", 1), ("red sin conexión", 1), ("enlace de red", 1),
    ("enlace caído", 1), ("conexión de red lenta", 1),
    ("ram agotada", 2), ("memoria insuficiente", 2), ("uso de ram", 2),
    ("memoria casi agotada", 2), ("uso de memoria elevado", 2),
]
TEST = [("disco sin espacio", 0), ("volumen casi lleno", 0),
        ("fallo de red", 1), ("enlace sin conexión", 1),
        ("ram insuficiente", 2), ("memoria agotada", 2)]


def words(text):
    return re.findall(r"\w+", text.casefold())


def batch(rows, vocab, device):
    sequences = []
    for text, _ in rows:
        ids = [vocab[w] for w in words(text) if w in vocab]
        if not ids:
            raise ValueError(f"No se reconoce ninguna palabra de {text!r}")
        sequences.append(torch.tensor(ids, dtype=torch.long))
    x = nn.utils.rnn.pad_sequence(sequences, batch_first=True, padding_value=0)
    y = torch.tensor([label for _, label in rows], dtype=torch.long)
    return x.to(device), y.to(device)


def run(device):
    torch.manual_seed(42)
    vocab = {w: i for i, w in enumerate(sorted({w for s, _ in TRAIN for w in words(s)}), 1)}
    x, y = batch(TRAIN, vocab, device)
    test_x, test_y = batch(TEST, vocab, device)
    encoder = TextEncoder(len(vocab) + 1, dimensions=12)
    model = nn.Sequential(encoder, nn.Linear(12, len(TOPICS))).to(device)
    trainer = Trainer(model, nn.CrossEntropyLoss(), torch.optim.Adam(model.parameters(), lr=0.03))
    trainer.fit(x, y, epochs=100)
    predictions = trainer.predict(test_x).argmax(dim=1)
    for (text, label), pred in zip(TEST, predictions.tolist()):
        print(f"{text:25s} -> {TOPICS[pred]} (esperado: {TOPICS[label]})")
    print(f"Aciertos en frases reservadas: {(predictions == test_y).sum().item()}/{len(TEST)}")


    with torch.no_grad():

        E = encoder.embedding.weight

        print("\nEmbedding de disco:")
        print(E[vocab["disco"]].tolist())

        print("\nSimilitud coseno:")

        for a, b in [
            ("disco", "espacio"),
            ("red", "conexión"),
            ("ram", "memoria"),
            ("disco", "red")
        ]:
            sim = nn.functional.cosine_similarity(
                E[vocab[a]],
                E[vocab[b]],
                dim=0
            )

            print(f"{a} / {b}: {sim.item():.4f}")

        frases = [
            ("fallo de disco sin fallo de red", 0),
            ("fallo de red sin fallo de disco", 1),
        ]

        ids, _ = batch(frases, vocab, device)

        vectores = encoder(ids)

        probs = trainer.predict(ids).softmax(dim=1)

        for (texto, _), p in zip(frases, probs):
            print(
                texto,
                "->",
                TOPICS[p.argmax().item()],
                p.tolist()
            )

        print(
            "Vectores equivalentes:",
            torch.allclose(
                vectores[0],
                vectores[1],
                atol=1e-6
            )
        )


if __name__ == "__main__":
    run("mps" if torch.backends.mps.is_available() else "cpu")

