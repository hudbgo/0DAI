"""A. python -m experiments.inspect_xor"""
import torch

from engine.inspection.linear import contributions, parameter_counts, successful_subsets
from experiments.train_xor import train_xor


@torch.no_grad()
def inspect(model, x, y):
    model.eval()
    hidden = model.activation(model.hidden(x))
    terms, bias = contributions(hidden, model.output)
    torch.testing.assert_close(terms.sum(dim=1) + bias, model(x).flatten(),
                               atol=1e-5, rtol=1e-5)
    print("Parámetros", parameter_counts(model))
    for label, matrix in [("Activaciones", hidden), ("Contribuciones", terms)]:
        print(label, "| columnas N1 a N8")
        for inputs, row in zip(x.tolist(), matrix.tolist()):
            print(inputs, " ".join(f"{n:+.3f}" for n in row))
    hits = successful_subsets(terms, bias, y)
    print(f"Subconjuntos con 4 aciertos: {len(hits)}/{2 ** hidden.shape[1]}")
    print("Parejas que conservan XOR", [pair for pair in hits if len(pair) == 2])
    # N4 y N8 se corresponden con las columnas 3 y 7 de Python.
    ablated = (terms[:, [3, 7]].sum(dim=1) + bias).sigmoid()
    print("P(1) con N4 y N8", [round(p, 6) for p in ablated.tolist()])


if __name__ == "__main__":
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    trainer, x, y = train_xor(device)
    inspect(trainer.model, x, y)
