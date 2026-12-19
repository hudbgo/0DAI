"""A. Inspección de una capa de salida lineal de un solo valor."""
from itertools import combinations

import torch
from torch import nn


def parameter_counts(model: nn.Module) -> dict[str, int]:
    return {name: p.numel() for name, p in model.named_parameters()}


@torch.no_grad()
def contributions(hidden: torch.Tensor, output: nn.Linear):
    """Cada columna contiene la aportación de una neurona al logit final."""
    if hidden.ndim != 2 or hidden.shape[1] != output.in_features or output.out_features != 1:
        raise ValueError("Se necesita una matriz [lote, neuronas] y una única salida")
    terms = hidden * output.weight[0]
    bias = output.bias[0] if output.bias is not None else hidden.new_zeros(())
    return terms, bias


@torch.no_grad()
def successful_subsets(terms, bias, labels):
    """Devuelve los subconjuntos que aciertan todos los ejemplos, con índices desde 1."""
    if terms.ndim != 2 or terms.shape[0] == 0 or labels.numel() != terms.shape[0]:
        raise ValueError("Proporciona una etiqueta por ejemplo")
    width = terms.shape[1]
    if width > 12:
        raise ValueError("Búsqueda exhaustiva limitada a 12 neuronas por su coste exponencial")
    terms = terms.cpu()
    bias = bias.cpu()
    labels = labels.reshape(-1).cpu()
    if not ((labels == 0) | (labels == 1)).all():
        raise ValueError("Se esperan etiquetas binarias")
    hits = []
    for size in range(width + 1):
        for indexes in combinations(range(width), size):
            # Con el subconjunto vacío solo queda el sesgo.
            logits = terms[:, list(indexes)].sum(dim=1) + bias
            if torch.equal(logits >= 0, labels.bool()):
                hits.append(tuple(i + 1 for i in indexes))
    return hits
