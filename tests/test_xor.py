import torch
from torch import nn

from experiments.xor_network import XORNetwork


def run():
    torch.manual_seed(42)

    device = torch.device(
        "mps" if torch.backends.mps.is_available() else "cpu"
    )

    # Crear modelo
    model = XORNetwork().to(device)

    print(model.get_info())
    print("Dispositivo:", device)


    # Datos de entrada
    x = torch.tensor([
        [0, 0],
        [0, 1],
        [1, 0],
        [1, 1]
    ], dtype=torch.float32, device=device)


    # Resultados esperados
    y = torch.tensor([
        [0],
        [1],
        [1],
        [0]
    ], dtype=torch.float32, device=device)


    # Configuración del entrenamiento
    criterion = nn.BCEWithLogitsLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=0.01
    )


    # Entrenamiento
    model.train()

    for epoch in range(1000):

        optimizer.zero_grad()

        prediction = model(x)

        loss = criterion(prediction, y)

        loss.backward()

        optimizer.step()

        if (epoch + 1) % 100 == 0:
            print(
                f"Epoch {epoch + 1} | "
                f"Loss: {loss.item():.8f}"
            )


    # Evaluación
    model.eval()

    with torch.no_grad():

        probabilities = torch.sigmoid(model(x))

        predictions = (probabilities >= 0.5).float()

        accuracy = (predictions == y).float().mean()

        print("\nResultados:")

        for i in range(len(x)):
            print(
                f"{x[i].tolist()} -> "
                f"{int(predictions[i].item())} | "
                f"P(1): {probabilities[i].item():.6f}"
            )

        print(f"\nPrecisión: {accuracy.item() * 100:.2f}%")

        assert torch.equal(predictions, y)

        # Inspección de parámetros aprendidos

    print("\n========== PARÁMETROS ==========\n")

    for name, parameter in model.named_parameters():

        print(f"Nombre: {name}")
        print(f"Dimensiones: {parameter.shape}")
        print(f"Cantidad: {parameter.numel()}")
        print(parameter.detach().cpu())
        print()

        # Inspección de activaciones internas

    print("\n========== ACTIVACIONES ==========\n")

    with torch.no_grad():

        hidden_values = model.hidden(x)

        activations = model.activation(hidden_values)

        for i in range(len(x)):

            print(f"\nEntrada: {x[i].tolist()}")

            for j in range(8):

                print(
                    f"Neurona {j + 1}: "
                    f"{activations[i][j].item():.6f}"
                )

    # Contribución individual de cada neurona

    print("\n========== CONTRIBUCIONES ==========\n")

    with torch.no_grad():

        contributions = activations * model.output.weight

        for i in range(len(x)):

            print(f"\nEntrada: {x[i].tolist()}")

            for j in range(8):

                print(
                    f"Neurona {j + 1}: "
                    f"{contributions[i][j].item():.6f}"
                )

            print(f"Bias final: {model.output.bias.item():.6f}")

    # Experimento de ablación neuronal

    print("\n========== ABLACIÓN ==========\n")

    with torch.no_grad():

        hidden = model.activation(model.hidden(x))

        mask = torch.tensor(
            [0, 0, 0, 1, 0, 0, 0, 1],
            dtype=torch.float32,
            device=device
        )

        modified_hidden = hidden * mask

        logits = model.output(modified_hidden)

        probabilities = torch.sigmoid(logits)

        predictions = (probabilities >= 0.5).float()

        accuracy = (predictions == y).float().mean()

        for i in range(len(x)):

            print(
                f"{x[i].tolist()} -> "
                f"{int(predictions[i].item())} | "
                f"P(1): {probabilities[i].item():.6f}"
            )

        print(f"\nPrecisión: {accuracy.item() * 100:.2f}%")

if __name__ == "__main__":
    run()
