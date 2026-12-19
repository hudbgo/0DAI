
import torch


class LanguageDataset:

    def __init__(
        self,
        tokens: list[int],
        sequence_length: int = 64
    ):

        self.tokens = torch.tensor(
            tokens,
            dtype=torch.long
        )

        self.sequence_length = sequence_length

        if len(self.tokens) <= sequence_length:
            raise ValueError(
                "Corpus demasiado pequeño"
            )

    def get_batch(
        self,
        batch_size: int,
        device: str
    ):

        starts = torch.randint(
            0,
            len(self.tokens) - self.sequence_length,
            (batch_size,)
        )

        x = torch.stack([
            self.tokens[
                i:i + self.sequence_length
            ]
            for i in starts
        ])

        y = torch.stack([
            self.tokens[
                i + 1:i + self.sequence_length + 1
            ]
            for i in starts
        ])

        return x.to(device), y.to(device)
