
from dataclasses import dataclass


@dataclass
class LanguageConfig:

    vocab_size: int

    context_length: int = 256

    d_model: int = 128

    n_heads: int = 4

    n_layers: int = 4

    d_ff: int = 512

    dropout: float = 0.1

    def __post_init__(self):

        if self.d_model % self.n_heads != 0:
            raise ValueError(
                "d_model debe ser divisible entre n_heads"
            )

    @property
    def head_dim(self) -> int:

        return self.d_model // self.n_heads
