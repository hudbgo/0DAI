
import torch
from torch import nn

from core.language.config import LanguageConfig


class CausalSelfAttention(nn.Module):

    def __init__(self, config: LanguageConfig):

        super().__init__()

        self.n_heads = config.n_heads

        self.head_dim = config.head_dim

        self.scale = self.head_dim ** -0.5

        self.query = nn.Linear(
            config.d_model,
            config.d_model
        )

        self.key = nn.Linear(
            config.d_model,
            config.d_model
        )

        self.value = nn.Linear(
            config.d_model,
            config.d_model
        )

        self.output = nn.Linear(
            config.d_model,
            config.d_model
        )

        self.dropout = nn.Dropout(config.dropout)

        mask = torch.tril(
            torch.ones(
                config.context_length,
                config.context_length,
                dtype=torch.bool
            )
        )

        self.register_buffer(
            "causal_mask",
            mask,
            persistent=False
        )

    def forward(self, x: torch.Tensor):

        B, T, C = x.shape

        q = self.query(x)
        k = self.key(x)
        v = self.value(x)

        q = q.reshape(
            B, T, self.n_heads, self.head_dim
        ).transpose(1, 2)

        k = k.reshape(
            B, T, self.n_heads, self.head_dim
        ).transpose(1, 2)

        v = v.reshape(
            B, T, self.n_heads, self.head_dim
        ).transpose(1, 2)

        scores = (
            q @ k.transpose(-2, -1)
        ) * self.scale

        scores = scores.masked_fill(
            ~self.causal_mask[:T, :T],
            float("-inf")
        )

        attention = torch.softmax(
            scores,
            dim=-1
        )

        attention = self.dropout(attention)

        result = attention @ v

        result = result.transpose(
            1, 2
        ).contiguous().reshape(B, T, C)

        return self.output(result)
