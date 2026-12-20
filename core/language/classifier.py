import torch
from torch import nn

from core.language.model import ODAILanguageModel
from interfaces.base_network import BaseNetwork


class ContextualClassifier(BaseNetwork):

    def __init__(
        self,
        language_model: ODAILanguageModel,
        num_classes: int,
        pad_id: int = 0
    ):
        super().__init__(name="ContextualClassifier")

        if num_classes < 1:
            raise ValueError("Se requiere al menos una clase")
        if not 0 <= pad_id < language_model.config.vocab_size:
            raise ValueError("El ID de relleno debe pertenecer al vocabulario")

        self.language_model = language_model
        self.pad_id = pad_id
        self.head = nn.Linear(
            language_model.config.d_model, num_classes
        ).to(language_model.lm_head.weight)

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        """Devuelve logits por frase para un lote con relleno a la derecha."""
        if token_ids.ndim != 2 or token_ids.numel() == 0:
            raise ValueError("Se requiere un lote de secuencias no vacías")

        valid = token_ids != self.pad_id
        lengths = valid.sum(dim=1)
        if (lengths == 0).any():
            raise ValueError("Cada frase debe contener algún token válido")
        if (~valid[:, :-1] & valid[:, 1:]).any():
            raise ValueError("El relleno solo se admite a la derecha")

        features = self.language_model.forward_features(token_ids)
        # La atención causal permite al último token válido ver toda la frase.
        rows = torch.arange(token_ids.size(0), device=token_ids.device)
        return self.head(features[rows, lengths - 1])
