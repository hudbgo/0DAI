from abc import ABC, abstractmethod
from collections.abc import Iterator

from engine.data.document import Document


class BaseSource(ABC):

    @abstractmethod
    def collect(self) -> Iterator[Document]:
        """Entrega los documentos de la fuente uno a uno."""
