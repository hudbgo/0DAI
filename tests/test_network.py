import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from torch import nn

from experiments.single_neuron import SingleNeuron


def run(device):
    model = SingleNeuron().to(device)

    nn.init.zeros_(model.linear.weight)

    print(model.get_info())

    x = torch.tensor([[2.0]], device=device)
    y = torch.tensor([[6.0]], device=device)

    optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
    criterion = nn.MSELoss()

    for epoch in range(10):

        optimizer.zero_grad()

        prediction = model(x)
        loss = criterion(prediction, y)

        loss.backward()
        optimizer.step()

        print(f"Epoch {epoch + 1} | Error: {loss.item():.8f}")

    print("Peso aprendido:", model.linear.weight.item())
    print("Dispositivo:", model.linear.weight.device)

    # Guardar y recuperar el conocimiento aprendido
    with TemporaryDirectory() as folder:

        path = Path(folder) / "neuron.pt"

        model.save_weights(path)

        restored = SingleNeuron().to(device)
        restored.load_weights(path)
        restored.eval()

        with torch.no_grad():
            result = restored(
                torch.tensor([[5.0]], device=device)
            )

        torch.testing.assert_close(
            result,
            torch.full_like(result, 15.0)
        )

        print("Predicción tras cargar:", result.item())


class NetworkDeviceTest(unittest.TestCase):
    def test_cpu(self):
        run(torch.device("cpu"))

    @unittest.skipUnless(torch.backends.mps.is_available(), "MPS no disponible")
    def test_mps(self):
        run(torch.device("mps"))


if __name__ == "__main__":
    unittest.main()
