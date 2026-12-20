import logging
from collections.abc import Iterator
from pathlib import Path

from engine.data.document import Document
from engine.data.sources.base import BaseSource


logger = logging.getLogger(__name__)


class LocalSource(BaseSource):

    def __init__(
        self,
        root: str | Path,
        *,
        source: str,
        category: str,
        license: str,
        language: str = "unknown",
        extension: str = ".rst",
        revision: str | None = None
    ):
        self.root = Path(root)
        if self.root.is_symlink() or not self.root.is_dir():
            raise ValueError(f"Se requiere un directorio sin enlace simbólico: {root}")

        self.source = source
        self.category = category
        self.license = license
        self.language = language
        self.extension = extension.casefold()
        self.revision = revision

    def _files(self, directory: Path) -> Iterator[Path]:
        for path in sorted(directory.iterdir()):
            if path.is_symlink():
                logger.warning("Enlace simbólico omitido: %s", path)
            elif path.is_dir():
                yield from self._files(path)
            elif not path.is_file() or path.suffix.casefold() != self.extension:
                logger.warning("Archivo no admitido: %s", path)
            else:
                yield path

    def collect(self) -> Iterator[Document]:
        for path in self._files(self.root):
            try:
                text = path.read_text(encoding="utf-8", newline="")
            except UnicodeDecodeError as error:
                error.add_note(f"Error al leer {path} como UTF-8")
                raise

            metadata = {"relative_path": path.relative_to(self.root).as_posix()}
            if self.revision is not None:
                metadata["revision"] = self.revision

            yield Document(
                text=text,
                source=self.source,
                category=self.category,
                license=self.license,
                language=self.language,
                metadata=metadata
            )
