
import torch
from torch import nn

from core.language.config import LanguageConfig


class LanguageEmbeddings(nn.Module):

    def __init__(self, config: LanguageConfig):

        super().__init__()

        self.context_length = config.context_length

        self.token_embedding = nn.Embedding(
            config.vocab_size,
            config.d_model
        )

        self.position_embedding = nn.Embedding(
            config.context_length,
            config.d_model
        )

        self.dropout = nn.Dropout(
            config.dropout
        )

    def forward(self, token_ids: torch.Tensor):

        batch_size, seq_length = token_ids.shape

        if seq_length > self.context_length:
            raise ValueError(
                "Secuencia superior al contexto máximo"
            )

        positions = torch.arange(
            seq_length,
            device=token_ids.device
        )

        tokens = self.token_embedding(token_ids)

        position_vectors = self.position_embedding(
            positions
        )

        x = tokens + position_vectors

        return self.dropout(x)
