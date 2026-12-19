"""B. Ejecutar desde la raíz con python -m experiments.train_xor."""
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from torch import nn

from engine.training.trainer import Trainer
from experiments.xor_network import XORNetwork


def data(device):
    x = torch.tensor([[0., 0.], [0., 1.], [1., 0.], [1., 1.]], device=device)
    y = torch.tensor([[0.], [1.], [1.], [0.]], device=device)
    return x, y


def make_trainer(device):
    model = XORNetwork().to(device)
    return Trainer(model, nn.BCEWithLogitsLoss(),
                   torch.optim.Adam(model.parameters(), lr=0.01))


def train_xor(device, log_every=0):
    torch.manual_seed(42)
    x, y = data(device)
    first = make_trainer(device)
    first.fit(x, y, epochs=500, log_every=log_every)
    # El segundo modelo empieza con pesos nuevos y recupera el estado del primero.
    with TemporaryDirectory() as folder:
        path = Path(folder) / "epoch500.pt"
        first.save(path)
        resumed = make_trainer(device)
        resumed.load(path)
        torch.testing.assert_close(first.predict(x), resumed.predict(x))
    if log_every:
        print(f"Estado recuperado en la época {resumed.epoch}")
    resumed.fit(x, y, epochs=500, log_every=log_every)
    return resumed, x, y


def main():
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    print("Dispositivo", device)
    trainer, x, y = train_xor(device, log_every=100)
    prob = trainer.predict(x).sigmoid()
    print(trainer.model.get_info())
    for inputs, p in zip(x.tolist(), prob.flatten().tolist()):
        print(f"{inputs} -> {int(p >= 0.5)} | P(1) = {p:.6f}")
    correct = ((prob >= 0.5) == y.bool()).sum().item()
    print(f"XOR: {correct}/4")
    if correct != 4:
        raise RuntimeError("Revisa la inicialización, los datos y el optimizador.")


if __name__ == "__main__":
    main()
