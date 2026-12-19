
import torch
from torch import nn

from core.language.config import LanguageConfig
from core.language.attention import CausalSelfAttention


class FeedForward(nn.Module):

    def __init__(self, config: LanguageConfig):

        super().__init__()

        self.network = nn.Sequential(
            nn.Linear(config.d_model, config.d_ff),
            nn.GELU(),
            nn.Linear(config.d_ff, config.d_model),
            nn.Dropout(config.dropout)
        )

    def forward(self, x: torch.Tensor):

        return self.network(x)


class TransformerBlock(nn.Module):

    def __init__(self, config: LanguageConfig):

        super().__init__()

        self.norm1 = nn.LayerNorm(config.d_model)

        self.attention = CausalSelfAttention(config)

        self.norm2 = nn.LayerNorm(config.d_model)

        self.feed_forward = FeedForward(config)

        self.dropout = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor):

        x = x + self.dropout(
            self.attention(self.norm1(x))
        )

        x = x + self.feed_forward(
            self.norm2(x)
        )

        return x
