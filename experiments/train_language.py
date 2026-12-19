
from pathlib import Path
from dataclasses import asdict
import hashlib

import torch
from torch import nn

from core.language.config import LanguageConfig
from core.language.tokenizer import ODAITokenizer
from core.language.model import ODAILanguageModel
from core.language.dataset import LanguageDataset


ROOT = Path(__file__).resolve().parents[1]

TOKENIZER_PATH = ROOT / "models/tokenizer/tokenizer.json"

DATA_PATH = ROOT / "data/pretraining"

CHECKPOINT = ROOT / "models/language/checkpoint.pt"

STEPS = 1000

BATCH_SIZE = 8

SEQUENCE_LENGTH = 64

LEARNING_RATE = 0.0003


def evaluate(model, dataset, device):

    was_training = model.training

    model.eval()

    losses = []

    with torch.no_grad():

        for _ in range(10):

            x, y = dataset.get_batch(
                BATCH_SIZE, device
            )

            logits = model(x)

            loss = nn.functional.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                y.reshape(-1)
            )

            losses.append(loss.item())

    model.train(was_training)

    return sum(losses) / len(losses)


def run():

    torch.manual_seed(42)

    device = (
        "mps"
        if torch.backends.mps.is_available()
        else "cpu"
    )

    print(f"Dispositivo: {device}")

    tokenizer = ODAITokenizer()

    tokenizer.load(TOKENIZER_PATH)

    config = LanguageConfig(
        vocab_size=tokenizer.get_vocab_size()
    )

    files = sorted(DATA_PATH.rglob("*.txt"))

    if not files:
        raise RuntimeError("No hay corpus")

    text = "\n\n".join(
        path.read_text(encoding="utf-8")
        for path in files
    )

    tokens = tokenizer.encode(text)

    split = int(len(tokens) * 0.85)

    train_data = LanguageDataset(
        tokens[:split],
        SEQUENCE_LENGTH
    )

    val_data = LanguageDataset(
        tokens[split:],
        SEQUENCE_LENGTH
    )

    model = ODAILanguageModel(config).to(device)

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=LEARNING_RATE,
        weight_decay=0.01
    )

    print(model.get_info())

    print(f"Tokens totales: {len(tokens)}")
    print(f"Tokens entrenamiento: {split}")
    print(f"Tokens validación: {len(tokens) - split}")

    model.train()

    for step in range(1, STEPS + 1):

        x, y = train_data.get_batch(
            BATCH_SIZE,
            device
        )

        optimizer.zero_grad(set_to_none=True)

        logits = model(x)

        loss = nn.functional.cross_entropy(
            logits.reshape(-1, config.vocab_size),
            y.reshape(-1)
        )

        loss.backward()

        torch.nn.utils.clip_grad_norm_(
            model.parameters(),
            max_norm=1.0
        )

        optimizer.step()

        if step == 1 or step % 100 == 0:

            val_loss = evaluate(
                model, val_data, device
            )

            print(
                f"Paso {step:4d}/{STEPS} | "
                f"Train: {loss.item():.4f} | "
                f"Val: {val_loss:.4f}",
                flush=True
            )

    CHECKPOINT.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    torch.save(
        {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "config": asdict(config),
            "step": STEPS,
            "tokenizer_sha256": hashlib.sha256(
                TOKENIZER_PATH.read_bytes()
            ).hexdigest()
        },
        CHECKPOINT
    )

    print(f"\nCheckpoint: {CHECKPOINT}")

    prompts = [
        "Linux",
        "The kernel",
        "def ",
        "La inteligencia artificial"
    ]

    for prompt in prompts:

        ids = torch.tensor(
            [tokenizer.encode(prompt)],
            dtype=torch.long,
            device=device
        )

        generated = model.generate(
            ids,
            max_new_tokens=60,
            temperature=0.8,
            top_k=20
        )

        result = tokenizer.decode(
            generated[0].tolist()
        )

        print(f"\nEntrada: {prompt}")
        print(f"Generación: {result}")


if __name__ == "__main__":
    run()
