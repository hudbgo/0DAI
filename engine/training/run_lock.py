"""Exclusión por ejecución y presupuesto acumulado del entrenamiento local."""
import json
import math
import os
import time
from contextlib import contextmanager
from pathlib import Path

from engine.safe_save import check_destination


@contextmanager
def run_lock(run):
    """El núcleo libera el bloqueo al cerrar el descriptor, incluso tras un corte."""
    run = Path(run)
    path = run / ".0dai.lock"
    try:
        check_destination(path)
    except FileExistsError:
        if not path.is_file():
            raise
    run.mkdir(parents=True, exist_ok=True)
    # No borrar el archivo al salir. Dos procesos podrían bloquear inodos distintos.
    with path.open("a+b") as handle:
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise BlockingIOError(f"No se pudo bloquear la ejecución: {run}") from error
        yield


def elapsed_seconds(folder, state, *, as_of=None):
    """Carga el mayor consumo acreditado por el checkpoint y el registro local."""
    path = folder / "budget.jsonl"
    if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
        raise ValueError("Registro de tiempo no válido")
    previous = state["elapsed_s"]
    if path.exists():
        lines = path.read_text(encoding="utf-8").splitlines()
        if not lines:
            raise ValueError("Registro de tiempo vacío")
        last = json.loads(lines[-1])
        spent = last["elapsed_s"]
        if last["run_id"] != state["run_id"] or not math.isfinite(spent) or spent < 0:
            raise ValueError("Registro de tiempo incompatible")
        if "started_at" in last:
            # Tras un corte abrupto no se conoce el instante exacto de parada.
            since = (time.time() if as_of is None else as_of) - last["started_at"]
            if not math.isfinite(since) or since < 0:
                raise ValueError("Reloj incompatible con el intento anterior")
            spent += since
        previous = max(previous, spent)
    if not math.isfinite(previous) or previous < 0:
        raise ValueError("Tiempo acumulado inválido")
    return previous


@contextmanager
def training_budget(folder, state, started, limit):
    """Incluye restauración, validación y publicación aunque no se avance de paso."""
    path = folder / "budget.jsonl"
    started_at = time.time() - (time.monotonic() - started)
    previous = elapsed_seconds(folder, state, as_of=started_at)
    deadline = started + (limit - previous)
    if time.monotonic() >= deadline:
        raise TimeoutError("Presupuesto acumulado de entrenamiento agotado")

    def record(**fields):
        row = dict(run_id=state["run_id"], elapsed_s=state["elapsed_s"], **fields)
        with path.open("a", encoding="utf-8", newline="\n") as log:
            log.write(json.dumps(row, allow_nan=False) + "\n")
            log.flush()
            os.fsync(log.fileno())

    state["elapsed_s"] = previous
    record(started_at=started_at)
    try:
        yield deadline
    finally:
        state["elapsed_s"] = previous + (time.monotonic() - started)
        record()
