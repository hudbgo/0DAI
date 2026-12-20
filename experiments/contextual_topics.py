"""Clasificación contextual en CPU. python -m experiments.contextual_topics"""
import torch
from torch import nn

from core.language.classifier import ContextualClassifier
from core.language.config import LanguageConfig
from core.language.model import ODAILanguageModel
from engine.training.trainer import Trainer
from experiments.text_topics import TEST, TOPICS, TRAIN, batch, words


ORDER_PAIRS = [
    ("fallo de disco sin fallo de red", 0),
    ("fallo de red sin fallo de disco", 1),
]


def evaluate(trainer, rows, vocab, device):
    x, y = batch(rows, vocab, device)
    logits = trainer.predict(x)
    predictions = logits.argmax(dim=1)

    for (text, label), pred in zip(rows, predictions.tolist()):
        print(f"{text} -> {TOPICS[pred]} (esperado: {TOPICS[label]})")

    hits = (predictions == y).sum().item()
    print(f"Aciertos: {hits}/{len(rows)}")
    return logits


def run():
    torch.manual_seed(42)
    device = "cpu"
    print(f"Dispositivo: {device}")

    # Mismo vocabulario de entrenamiento que text_topics. El 0 es el relleno.
    vocabulary = sorted({word for text, _ in TRAIN for word in words(text)})
    vocab = {word: i for i, word in enumerate(vocabulary, 1)}
    x, y = batch(TRAIN, vocab, device)

    config = LanguageConfig(vocab_size=len(vocab) + 1)
    language_model = ODAILanguageModel(config)
    model = ContextualClassifier(language_model, len(TOPICS)).to(device)
    trainer = Trainer(
        model,
        nn.CrossEntropyLoss(),
        torch.optim.AdamW(model.parameters(), lr=0.0003)
    )
    losses = trainer.fit(x, y, epochs=100)
    print(f"Actualizaciones: {trainer.epoch} | Pérdida: {losses[0]:.4f} -> {losses[-1]:.4f}")

    print("\nFrases reservadas")
    evaluate(trainer, TEST, vocab, device)

    print("\nMismas palabras en distinto orden")
    logits = evaluate(trainer, ORDER_PAIRS, vocab, device)
    print("Logits equivalentes:", torch.allclose(logits[0], logits[1]))


if __name__ == "__main__":
    run()
