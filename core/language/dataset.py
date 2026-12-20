
from collections.abc import Iterable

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

    def iter_eval_batches(self, batch_size: int, device: str):
        """Recorre cada objetivo una vez, en orden y sin relleno."""
        if batch_size < 1 or self.sequence_length < 1:
            raise ValueError("El lote y la secuencia deben tener longitud positiva")

        length = self.sequence_length
        targets = len(self.tokens) - 1
        full_end = targets - targets % length
        stride = batch_size * length

        for start in range(0, full_end, stride):
            end = min(start + stride, full_end)
            x = self.tokens[start:end].view(-1, length)
            y = self.tokens[start + 1:end + 1].view(-1, length)
            yield x.to(device), y.to(device)

        # La secuencia corta necesita su propio lote.
        if full_end < targets:
            x = self.tokens[full_end:-1].unsqueeze(0)
            y = self.tokens[full_end + 1:].unsqueeze(0)
            yield x.to(device), y.to(device)


class DocumentLanguageDataset:
    """Ventanas por documento. El relleno a la derecha no aporta objetivos."""

    def __init__(
        self,
        documents: Iterable[list[int]],
        pad_id: int,
        sequence_length: int = 64
    ):
        if sequence_length < 1:
            raise ValueError("La longitud de secuencia debe ser positiva")

        self.sequence_length = sequence_length
        self.pad_id = pad_id
        self.document_count = 0
        self.token_count = 0
        self.target_count = 0
        self.windows = []

        for ids in documents:
            tokens = torch.tensor(ids, dtype=torch.long)
            self.document_count += 1
            self.token_count += len(ids)
            self.target_count += max(0, len(ids) - 1)
            # Un token de contexto se comparte solo entre ventanas del mismo texto.
            for start in range(0, len(ids) - 1, sequence_length):
                self.windows.append(tokens[start:start + sequence_length + 1])

        if not self.windows:
            raise ValueError("La partición no contiene pares de tokens consecutivos")

    def _batch(self, windows, device):
        x = torch.full((len(windows), self.sequence_length), self.pad_id, dtype=torch.long)
        # -100 es el índice que ignora cross_entropy por defecto.
        y = torch.full_like(x, -100)
        for row, window in enumerate(windows):
            size = len(window) - 1
            x[row, :size] = window[:-1]
            y[row, :size] = window[1:]
        return x.to(device), y.to(device)

    def get_batch(self, batch_size: int, device: str):
        if batch_size < 1:
            raise ValueError("El tamaño del lote debe ser positivo")
        indices = torch.randint(len(self.windows), (batch_size,))
        return self._batch([self.windows[i] for i in indices.tolist()], device)

    def iter_train_batches(self, batch_size: int, device: str, *, seed: int, offset: int = 0):
        """Permuta las ventanas sin reemplazo ni consumo del RNG de dropout."""
        if batch_size < 1 or not 0 <= offset <= len(self.windows):
            raise ValueError("Tamaño de lote o desplazamiento inválido")
        generator = torch.Generator().manual_seed(seed)
        order = torch.randperm(len(self.windows), generator=generator).tolist()
        for start in range(offset, len(order), batch_size):
            indices = order[start:start + batch_size]
            yield self._batch([self.windows[i] for i in indices], device)

    def iter_eval_batches(self, batch_size: int, device: str):
        if batch_size < 1:
            raise ValueError("El tamaño del lote debe ser positivo")
        for start in range(0, len(self.windows), batch_size):
            yield self._batch(self.windows[start:start + batch_size], device)
