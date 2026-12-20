from abc import ABC, abstractmethod
from pathlib import Path

import torch
from torch import nn

from engine.safe_save import safe_save


class BaseNetwork(nn.Module, ABC):

    def __init__(self, name: str, version: str = "0.1.0"):
        super().__init__()

        self.name = name
        self.version = version

    @abstractmethod
    def forward(self, *args, **kwargs):
        pass

    def count_parameters(self) -> int:
        return sum(
            p.numel()
            for p in self.parameters()
        )

    def save_weights(self, path: str | Path) -> None:
        with safe_save(path) as staged:
            torch.save(self.state_dict(), staged)

    def load_weights(self, path: str | Path) -> None:
        weights = torch.load(
            path,
            map_location="cpu",
            weights_only=True
        )

        self.load_state_dict(weights)

    def get_info(self) -> dict:
        return {
            "name": self.name,
            "version": self.version,
            "parameters": self.count_parameters()
        }
