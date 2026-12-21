
import argparse
from pathlib import Path
from dataclasses import asdict
import hashlib

import torch
from torch import nn

from core.language.config import LanguageConfig
from core.language.tokenizer import ODAITokenizer
from core.language.model import ODAILanguageModel
from core.language.dataset import DocumentLanguageDataset, LanguageDataset
from engine.data.corpus import Corpus
from engine.safe_save import check_destination, safe_save
from engine.training.language import choose_device, train
from experiments.train_tokenizer import load_corpus_tokenizer


ROOT = Path(__file__).resolve().parents[1]

TOKENIZER_PATH = ROOT / "models/tokenizer/tokenizer.json"

DATA_PATH = ROOT / "data/pretraining"

CHECKPOINT = ROOT / "models/language/checkpoint.pt"

STEPS = 1000

BATCH_SIZE = 8

SEQUENCE_LENGTH = 64

LEARNING_RATE = 0.0003


@torch.no_grad()
def evaluate(model, dataset, device):
    """Calcula la entropía cruzada media por token de validación."""

    was_training = model.training
    total_loss = 0.0
    total_tokens = 0

    model.eval()

    try:
        for x, y in dataset.iter_eval_batches(BATCH_SIZE, device):

            logits = model(x)

            loss = nn.functional.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                y.reshape(-1),
                reduction="sum"
            )

            total_loss += loss.item()
            total_tokens += (y != -100).sum().item()

        return total_loss / total_tokens

    finally:
        model.train(was_training)


def document_data(corpus, tokenizer, metadata, split, sequence_length):
    return DocumentLanguageDataset(
        (tokenizer.encode(text) for text in corpus.iter_texts(split)),
        pad_id=metadata["special_ids"]["<pad>"],
        sequence_length=sequence_length
    )


def training_data(corpus, tokenizer, metadata, sequence_length):
    training = document_data(corpus, tokenizer, metadata, "train", sequence_length)
    if (training.document_count != metadata["train_documents"]
            or training.token_count != metadata["train_tokens"]):
        raise ValueError("El corpus de entrenamiento no coincide con el tokenizador")
    validation = document_data(corpus, tokenizer, metadata, "validation", sequence_length)
    return training, validation


def load_corpus_data(path: Path):
    corpus = Corpus(path)
    tokenizer, metadata = load_corpus_tokenizer(corpus)
    return tokenizer, *training_data(corpus, tokenizer, metadata, SEQUENCE_LENGTH)


def run_corpus(args):
    device = choose_device(args.device)
    if not args.resume:
        check_destination(args.out)
    corpus = Corpus(args.corpus)
    tokenizer, metadata = load_corpus_tokenizer(corpus)
    config = LanguageConfig(vocab_size=metadata["vocab_size"], context_length=args.sequence_length,
                            d_model=args.d_model, n_heads=args.heads, d_ff=args.d_ff)
    training, validation = training_data(corpus, tokenizer, metadata, args.sequence_length)
    state = train(config, training, validation, metadata, args.out, device=device,
                  epochs=args.epochs, time_limit=args.time_limit, batch_size=args.batch_size,
                  learning_rate=LEARNING_RATE, resume=args.resume, stop_on_regression=True)
    print(f"Pasos {state['step']} | Mejor paso {state['best_step']} | "
          f"Pérdida de validación {state['best_loss']}")


@torch.no_grad()
def check_corpus(path: Path):
    """Comprueba un lote por partición sin optimizador ni escritura de pesos."""
    torch.manual_seed(42)
    device = "cpu"
    tokenizer, train, validation = load_corpus_data(path)
    config = LanguageConfig(vocab_size=tokenizer.get_vocab_size())
    model = ODAILanguageModel(config).to(device)
    model.eval()
    print(f"Dispositivo: {device} | Vocabulario: {config.vocab_size}")
    print(model.get_info())

    for split, dataset in (("train", train), ("validation", validation)):
        if split == "train":
            x, y = dataset.get_batch(BATCH_SIZE, device)
        else:
            x, y = next(dataset.iter_eval_batches(BATCH_SIZE, device))
        logits = model(x)
        if logits.shape != (*y.shape, config.vocab_size):
            raise ValueError(f"Dimensiones de salida incorrectas en {split}")
        loss = nn.functional.cross_entropy(
            logits.reshape(-1, config.vocab_size), y.reshape(-1)
        )
        if not torch.isfinite(loss):
            raise FloatingPointError(f"Pérdida no finita en {split}")
        print(f"{split}: {dataset.document_count} documentos, {dataset.token_count} tokens, "
              f"{dataset.target_count} objetivos")
        print(f"Lote: {tuple(x.shape)} -> {tuple(logits.shape)} | Pérdida: {loss.item():.4f}")


def run():

    check_destination(CHECKPOINT)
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

    with safe_save(CHECKPOINT) as staged:
        torch.save({
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "config": asdict(config),
            "step": STEPS,
            "tokenizer_sha256": hashlib.sha256(
                TOKENIZER_PATH.read_bytes()
            ).hexdigest()
        }, staged)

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
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--device", choices=("auto", "mps", "cpu", "cuda"), default="auto")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--time-limit", type=int, default=2700,
                        help="Segundos totales, incluidos los intentos anteriores")
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--sequence-length", type=int, default=256)
    parser.add_argument("--d-model", type=int, default=128)
    parser.add_argument("--heads", type=int, default=4)
    parser.add_argument("--d-ff", type=int, default=512)
    args = parser.parse_args()
    if args.device == "cuda" and args.out is None:
        parser.error("CUDA requiere entrenamiento documental con --corpus y --out")
    if args.out is not None:
        if args.corpus is None or args.check_only:
            parser.error("Para entrenar usa --corpus y --out sin --check-only")
        run_corpus(args)
    elif args.resume or args.check_only != (args.corpus is not None):
        parser.error("Usa --corpus con --check-only o con --out para entrenar y reanudar")
    elif args.check_only:
        check_corpus(args.corpus)
    else:
        run()
