
import torch
from torch import nn

from interfaces.base_network import BaseNetwork

from core.language.config import LanguageConfig
from core.language.embeddings import LanguageEmbeddings
from core.language.transformer import TransformerBlock


class ODAILanguageModel(BaseNetwork):

    def __init__(self, config: LanguageConfig):

        super().__init__(
            name="0DAI-Language",
            version="0.1.0"
        )

        self.config = config

        self.embeddings = LanguageEmbeddings(config)

        self.blocks = nn.ModuleList([
            TransformerBlock(config)
            for _ in range(config.n_layers)
        ])

        self.norm = nn.LayerNorm(config.d_model)

        self.lm_head = nn.Linear(
            config.d_model,
            config.vocab_size,
            bias=False
        )

        self.apply(self._init_weights)

        self.lm_head.weight = (
            self.embeddings.token_embedding.weight
        )

    def _init_weights(self, module):

        if isinstance(module, nn.Linear):

            nn.init.normal_(
                module.weight,
                mean=0.0,
                std=0.02
            )

            if module.bias is not None:
                nn.init.zeros_(module.bias)

        elif isinstance(module, nn.Embedding):

            nn.init.normal_(
                module.weight,
                mean=0.0,
                std=0.02
            )

    def forward_features(self, token_ids: torch.Tensor) -> torch.Tensor:
        """Devuelve los vectores contextuales [lote, secuencia, d_model]."""

        x = self.embeddings(token_ids)

        for block in self.blocks:

            x = block(x)

        return self.norm(x)

    def forward(self, token_ids: torch.Tensor):

        x = self.forward_features(token_ids)

        logits = self.lm_head(x)

        return logits

    @torch.no_grad()
    def generate(
        self,
        token_ids: torch.Tensor,
        max_new_tokens: int = 50,
        temperature: float = 1.0,
        top_k: int | None = 40,
        eos_id: int | None = None
    ):

        if temperature <= 0:
            raise ValueError(
                "temperature debe ser positiva"
            )

        if top_k is not None and top_k < 1:
            raise ValueError(
                "top_k debe ser positivo"
            )

        if token_ids.ndim != 2 or token_ids.size(1) == 0:
            raise ValueError(
                "Se requiere una secuencia no vacía"
            )

        was_training = self.training

        self.eval()

        try:

            finished = torch.zeros(
                token_ids.size(0),
                dtype=torch.bool,
                device=token_ids.device
            )

            for _ in range(max_new_tokens):

                context = token_ids[
                    :, -self.config.context_length:
                ]

                logits = self(context)

                logits = logits[:, -1, :]

                logits = logits / temperature

                if top_k is not None:

                    k = min(
                        top_k,
                        logits.size(-1)
                    )

                    values, _ = torch.topk(
                        logits, k
                    )

                    logits = logits.masked_fill(
                        logits < values[:, -1:],
                        float("-inf")
                    )

                probabilities = torch.softmax(
                    logits,
                    dim=-1
                )

                next_token = torch.multinomial(
                    probabilities,
                    num_samples=1
                )

                if eos_id is not None:

                    next_token = next_token.masked_fill(
                        finished.unsqueeze(1),
                        eos_id
                    )

                    finished = finished | (
                        next_token.squeeze(1) == eos_id
                    )

                token_ids = torch.cat(
                    [token_ids, next_token],
                    dim=1
                )

                if eos_id is not None and finished.all():
                    break

            return token_ids

        finally:

            self.train(was_training)
