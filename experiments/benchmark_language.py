
import time
import gc

import torch
from torch import nn

from core.language.config import LanguageConfig
from core.language.model import ODAILanguageModel


DEVICE = (
    "mps"
    if torch.backends.mps.is_available()
    else "cpu"
)


def synchronize():

    if DEVICE == "mps":
        torch.mps.synchronize()


def benchmark(name, config, batch_size, seq_length):

    print(f"\n--- {name} ---")

    model = ODAILanguageModel(config).to(DEVICE)

    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=0.0003
    )

    x = torch.randint(
        0,
        config.vocab_size,
        (batch_size, seq_length),
        device=DEVICE
    )

    y = torch.randint(
        0,
        config.vocab_size,
        (batch_size, seq_length),
        device=DEVICE
    )

    model.train()

    def step():

        optimizer.zero_grad(set_to_none=True)

        logits = model(x)

        loss = nn.functional.cross_entropy(
            logits.reshape(-1, config.vocab_size),
            y.reshape(-1)
        )

        loss.backward()

        optimizer.step()

    for _ in range(5):
        step()

    synchronize()

    steps = 20

    start = time.perf_counter()

    for _ in range(steps):
        step()

    synchronize()

    elapsed = time.perf_counter() - start

    tokens = steps * batch_size * seq_length

    speed = tokens / elapsed

    print(f"Parametros: {model.count_parameters():,}")
    print(f"Batch size: {batch_size}")
    print(f"Secuencia: {seq_length}")
    print(f"Tiempo: {elapsed:.2f} s")
    print(f"Tokens/s: {speed:.2f}")
    print(f"Segundos/paso: {elapsed / steps:.4f}")

    print(
        f"Horas por 10M tokens: "
        f"{10_000_000 / speed / 3600:.2f}"
    )

    if DEVICE == "mps":

        memory = (
            torch.mps.current_allocated_memory()
            / 1024**2
        )

        print(f"Memoria MPS actual: {memory:.2f} MiB")


def run():

    print(f"Dispositivo: {DEVICE}")

    configs = [

        (
            "0DAI v0.1",
            LanguageConfig(
                vocab_size=476
            )
        ),

        (
            "0DAI v0.2",
            LanguageConfig(
                vocab_size=8192,
                context_length=512,
                d_model=256,
                n_heads=8,
                n_layers=8,
                d_ff=1024
            )
        ),

        (
            "0DAI 50M",
            LanguageConfig(
                vocab_size=8192,
                context_length=512,
                d_model=512,
                n_heads=8,
                n_layers=14,
                d_ff=2048
            )
        )
    ]

    for name, config in configs:

        try:

            benchmark(
                name,
                config,
                batch_size=4,
                seq_length=128
            )

        except RuntimeError as error:

            print(f"Error: {error}")

        finally:

            gc.collect()

            if DEVICE == "mps":
                torch.mps.empty_cache()


if __name__ == "__main__":
    run()
