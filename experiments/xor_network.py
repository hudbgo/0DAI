import torch
from torch import nn

from interfaces.base_network import BaseNetwork


class XORNetwork(BaseNetwork):

    def __init__(self):
        super().__init__(name="XORNetwork")

        self.hidden = nn.Linear(2, 8)
        self.activation = nn.Tanh()
        self.output = nn.Linear(8, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:

        x = self.hidden(x)
        x = self.activation(x)
        x = self.output(x)

        return x