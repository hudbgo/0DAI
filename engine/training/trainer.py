"""Entrenamiento supervisado de un lote completo por época."""
import math
from pathlib import Path

import torch
from torch import nn

from engine.safe_save import safe_save


class Trainer:
    def __init__(self, model: nn.Module, criterion: nn.Module,
                 optimizer: torch.optim.Optimizer):
        self.model = model
        self.criterion = criterion
        self.optimizer = optimizer
        self.epoch = 0

    def step(self, x: torch.Tensor, y: torch.Tensor) -> float:
        """Hace una actualización y devuelve la pérdida anterior al cambio."""
        self.model.train()
        self.optimizer.zero_grad(set_to_none=True)
        predictions = self.model(x)
        loss = self.criterion(predictions, y)
        value = loss.item()
        if not math.isfinite(value):
            raise FloatingPointError(f"Pérdida no finita en época {self.epoch + 1}")
        loss.backward()
        self.optimizer.step()
        self.epoch += 1
        return value

    def fit(self, x: torch.Tensor, y: torch.Tensor, *, epochs: int,
            log_every: int = 0) -> list[float]:
        """Entrena durante 'epochs' épocas adicionales. Cero desactiva el registro."""
        if epochs < 1 or log_every < 0:
            raise ValueError("Se requiere epochs >= 1 y log_every >= 0")
        losses = []
        for _ in range(epochs):
            value = self.step(x, y)
            losses.append(value)
            if log_every and self.epoch % log_every == 0:
                print(f"Época {self.epoch:4d} | pérdida {value:.8f}")
        return losses

    @torch.no_grad()
    def predict(self, x: torch.Tensor) -> torch.Tensor:
        """Devuelve la salida directa. Cada tarea decide cómo interpretarla."""
        previous = self.model.training
        try:
            self.model.eval()
            return self.model(x)
        finally:
            self.model.train(previous)

    def save(self, path: str | Path) -> None:
        """Punto de reanudación para la misma arquitectura y optimizador."""
        with safe_save(path) as staged:
            torch.save({
                "model": self.model.state_dict(),
                "optimizer": self.optimizer.state_dict(),
                "epoch": self.epoch,
            }, staged)

    def load(self, path: str | Path) -> None:
        state = torch.load(path, map_location="cpu", weights_only=True)
        self.model.load_state_dict(state["model"])
        self.optimizer.load_state_dict(state["optimizer"])
        self.epoch = state["epoch"]
