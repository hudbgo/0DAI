"""C. Vector por palabra y promedio de las palabras conocidas de cada texto."""
import torch
from torch import nn

from interfaces.base_network import BaseNetwork


class TextEncoder(BaseNetwork):
    def __init__(self, vocab_size: int, dimensions: int = 12):
        super().__init__(name="TextEncoder")
        self.embedding = nn.Embedding(vocab_size, dimensions, padding_idx=0)

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        vectors = self.embedding(tokens)
        count = (tokens != 0).float().sum(dim=1, keepdim=True).clamp_min(1)
        return vectors.sum(dim=1) / count
