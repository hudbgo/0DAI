import torch
import torch.nn as nn

# Dispositivo de procesamiento
device = torch.device("mps")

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