"""Publica archivos completos sin truncar el destino durante la escritura."""
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


SOURCE_SUFFIXES = {
    ".py", ".pyw", ".pyi", ".ipynb", ".sh", ".zsh", ".bash", ".ps1",
    ".c", ".h", ".cc", ".cpp", ".hpp", ".go", ".rs", ".swift", ".java",
    ".js", ".jsx", ".ts", ".tsx", ".rb", ".php", ".sql", ".md", ".rst",
}


def check_destination(path: str | Path, *, previous: os.stat_result | None = None):
    path = Path(path).absolute()
    if ".." in path.parts or path.suffix.lower() in SOURCE_SUFFIXES:
        raise ValueError(f"Destino de guardado no permitido: {path}")
    for component in (*reversed(path.parents), path):
        if not component.is_symlink():
            continue
        # macOS sitúa sus directorios temporales bajo estos alias del sistema.
        if (sys.platform == "darwin" and component in (Path("/tmp"), Path("/var"))
                and component.resolve() == Path("/private") / component.name):
            continue
        raise ValueError(f"Enlace simbólico en el destino: {component}")
    if previous is None:
        if path.exists():
            raise FileExistsError(path)
    else:
        # Solo puede rotar archivos ya identificados de la ejecución en curso.
        if path.name not in {"last.pt", "best.pt", "metrics.jsonl"} or not path.is_file():
            raise ValueError(f"No se puede actualizar {path}")
        current = path.stat()
        if (not os.path.samestat(previous, current) or current.st_size != previous.st_size
                or current.st_mtime_ns != previous.st_mtime_ns):
            raise FileExistsError(f"El archivo ha cambiado: {path}")
    return path


@contextmanager
def safe_save(path: str | Path, *, previous: os.stat_result | None = None):
    """Escribe en el mismo volumen. Por defecto, la publicación es exclusiva."""
    path = check_destination(path, previous=previous)
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder) / path.name
        yield staged
        if staged.is_symlink() or not staged.is_file():
            raise ValueError("Se esperaba un archivo temporal ordinario")
        check_destination(path, previous=previous)
        if previous is None:
            os.link(staged, path)
        else:
            os.replace(staged, path)
