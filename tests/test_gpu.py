import unittest
import torch
import torch.nn as nn


def run(device):
    # Una neurona con una entrada y una salida
    model = nn.Linear(1, 1, bias=False).to(device)

    # Inicializamos el peso a cero
    nn.init.zeros_(model.weight)

    # Datos de entrenamiento
    x = torch.tensor([[2.0]], device=device)
    y = torch.tensor([[6.0]], device=device)

    # Optimizador y función de pérdida
    optimizer = torch.optim.SGD(model.parameters(), lr=0.1)
    criterion = nn.MSELoss()

    # Entrenamiento
    for epoch in range(10):
        optimizer.zero_grad()

        prediction = model(x)
        loss = criterion(prediction, y)

        loss.backward()
        optimizer.step()

        print(f"Epoch {epoch + 1} | Error: {loss.item():.8f}")

    print("Peso aprendido:", model.weight.item())
    print("Dispositivo:", model.weight.device)
    torch.testing.assert_close(model.weight, torch.full_like(model.weight, 3.0))


class LinearDeviceTest(unittest.TestCase):
    def test_cpu(self):
        run(torch.device("cpu"))

    @unittest.skipUnless(torch.backends.mps.is_available(), "MPS no disponible")
    def test_mps(self):
        run(torch.device("mps"))


if __name__ == "__main__":
    unittest.main()
