
from collections.abc import Iterable
from pathlib import Path

from tokenizers import Tokenizer
from tokenizers.models import BPE
from tokenizers.trainers import BpeTrainer
from tokenizers.pre_tokenizers import ByteLevel
from tokenizers.decoders import ByteLevel as ByteLevelDecoder


class ODAITokenizer:

    SPECIAL_TOKENS = [
        "<pad>",
        "<unk>",
        "<bos>",
        "<eos>",
    ]

    def __init__(self, vocab_size: int = 8192):

        self.vocab_size = vocab_size

        self.tokenizer = Tokenizer(
            BPE(unk_token="<unk>")
        )

        self.tokenizer.pre_tokenizer = ByteLevel(
            add_prefix_space=False
        )

        self.tokenizer.decoder = ByteLevelDecoder()

    def _trainer(self) -> BpeTrainer:

        return BpeTrainer(
            vocab_size=self.vocab_size,
            min_frequency=2,
            special_tokens=self.SPECIAL_TOKENS,
            initial_alphabet=ByteLevel.alphabet()
        )

    def train(self, files: list[str]) -> None:

        self.tokenizer.train(files, self._trainer())

    def train_from_iterator(self, texts: Iterable[str]) -> None:

        self.tokenizer.train_from_iterator(texts, trainer=self._trainer())

    def encode(self, text: str) -> list[int]:

        return self.tokenizer.encode(text).ids

    def decode(self, ids: list[int]) -> str:

        return self.tokenizer.decode(ids)

    def tokenize(self, text: str) -> list[str]:

        return self.tokenizer.encode(text).tokens

    def save(self, path: str | Path) -> None:

        path = Path(path)

        path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.tokenizer.save(str(path))

    def load(self, path: str | Path) -> None:

        self.tokenizer = Tokenizer.from_file(str(path))

    def get_vocab_size(self) -> int:

        return self.tokenizer.get_vocab_size()

    def get_vocab(self) -> dict:

        return self.tokenizer.get_vocab()
