import torch
from torch import nn

from interfaces.base_network import BaseNetwork


class SingleNeuron(BaseNetwork):

    def __init__(self):
        super().__init__(name="SingleNeuron")

        self.linear = nn.Linear(1, 1, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.linear(x)