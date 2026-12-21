"""Entrenamiento por ventanas documentales con reanudación explícita."""
import json
import math
import sys
import time
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

import torch
from torch.nn import functional as F

from core.language.config import LanguageConfig
from core.language.model import ODAILanguageModel
from engine.safe_save import check_destination, safe_save
from engine.training.run_lock import run_lock, training_budget


FORMAT = "0DAI-language-v1"
SEED = 42
MEMORY_LIMIT_MIB = 8192


def choose_device(requested):
    if requested == "auto":
        return "mps" if torch.backends.mps.is_available() else "cpu"
    if requested == "mps" and not torch.backends.mps.is_available():
        raise RuntimeError("MPS no está disponible")
    if requested == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA no está disponible")
    if requested not in ("cpu", "mps", "cuda"):
        raise ValueError(f"Dispositivo desconocido: {requested}")
    return requested


def peak_memory_mib():
    if sys.platform == "win32":
        return None
    import resource
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss / (1024 ** 2 if sys.platform == "darwin" else 1024)


@torch.no_grad()
def score(model, batches, *, deadline=None):
    """Calcula métricas por objetivo real, incluidos los lotes incompletos."""
    was_training = model.training
    model.eval()
    loss_sum = 0.0
    count = correct = 0
    try:
        for x, y in batches:
            if deadline is not None and time.monotonic() >= deadline:
                raise TimeoutError("Se agotó el tiempo de evaluación")
            logits = model(x)
            loss_sum += F.cross_entropy(
                logits.flatten(0, 1), y.flatten(), reduction="sum"
            ).item()
            correct += (logits.argmax(dim=-1) == y).sum().item()
            count += (y != -100).sum().item()
            del logits
    finally:
        model.train(was_training)
    if not count:
        raise ValueError("No hay objetivos para evaluar")
    loss = loss_sum / count
    if not math.isfinite(loss):
        raise FloatingPointError("Pérdida no finita en evaluación")
    return {"loss": loss, "perplexity": math.exp(loss), "accuracy": correct / count,
            "targets": count}


def load_checkpoint(path, metadata, kind):
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Enlace simbólico en el checkpoint")
    state = torch.load(path, map_location="cpu", weights_only=True)
    if state.get("format") != FORMAT or state.get("kind") != kind:
        raise ValueError("Formato o tipo de checkpoint incompatible")
    if state["corpus"] != metadata or state["config"]["vocab_size"] != metadata["vocab_size"]:
        raise ValueError("El checkpoint corresponde a otro corpus o tokenizador")
    return state


def load_best(folder, metadata, device):
    state = load_checkpoint(folder / "best.pt", metadata, "best")
    model = ODAILanguageModel(LanguageConfig(**state["config"]))
    model.load_state_dict(state["model"])
    return model.to(device).eval(), state


class RunFiles:
    """last.pt es la fuente de verdad si se interrumpe la publicación."""

    def __init__(self, folder, resume):
        self.folder = Path(folder)
        self.previous = {}
        if (self.folder.parent / "evaluation.json").exists():
            raise FileExistsError("La selección final ya está cerrada")
        if resume:
            for name in ("last.pt", "best.pt", "metrics.jsonl"):
                path = self.folder / name
                if path.exists() or path.is_symlink():
                    self.previous[name] = path.lstat()
                    check_destination(path, previous=self.previous[name])
        else:
            check_destination(self.folder)
            self.folder.mkdir(parents=True, exist_ok=False)

    def write(self, name, data):
        if (self.folder.parent / "evaluation.json").exists():
            raise FileExistsError("La selección final ya está cerrada")
        path = self.folder / name
        with safe_save(path, previous=self.previous.get(name)) as staged:
            if name == "metrics.jsonl":
                staged.write_text("".join(json.dumps(row, allow_nan=False) + "\n"
                                          for row in data), encoding="utf-8")
            else:
                torch.save(data, staged)
            stat = staged.stat()
        self.previous[name] = stat

    def restore(self, metadata, config, settings, *, repair=True):
        state = load_checkpoint(self.folder / "last.pt", metadata, "last")
        if state["config"] != asdict(config) or state["settings"] != settings:
            raise ValueError("Arquitectura o parámetros de reanudación incompatibles")
        if repair:
            self.repair(state, metadata)
        return state

    def repair(self, state, metadata):
        previous_timeout = state.pop("previous_timeout", None)
        recorded = []
        if "metrics.jsonl" in self.previous:
            lines = (self.folder / "metrics.jsonl").read_text(encoding="utf-8").splitlines()
            recorded = [json.loads(line) for line in lines]
            history = state["history"]
            if not recorded or recorded != history[:len(recorded)]:
                # Corte entre la sustitución de last.pt y la publicación de la validación.
                if previous_timeout is None or recorded != history[:-1] + [previous_timeout]:
                    raise ValueError("El registro no pertenece a esta ejecución")
        best_step = None
        if "best.pt" in self.previous:
            best = load_checkpoint(self.folder / "best.pt", metadata, "best")
            if best["run_id"] != state["run_id"] or best["config"] != state["config"]:
                raise ValueError("El mejor modelo pertenece a otra ejecución")
            best_step = best["step"]
        if best_step != state["best_step"]:
            if state["best_step"] != state["step"]:
                raise ValueError("No se puede recuperar el mejor modelo")
            self.write("best.pt", best_weights(state))
        if state["history"] and recorded != state["history"]:
            self.write("metrics.jsonl", state["history"])


def best_weights(state):
    keys = ("format", "config", "corpus", "model", "run_id", "step", "best_loss", "settings")
    return {**{key: state[key] for key in keys}, "kind": "best"}


def train(config, train_data, validation, metadata, folder, *, device, epochs,
          time_limit, batch_size, learning_rate, resume=False, max_steps=None,
          stop_on_regression=False):
    """Los límites de pasos y tiempo son totales, también al reanudar."""
    started = time.monotonic()
    if min(epochs, batch_size, time_limit) <= 0 or not math.isfinite(time_limit):
        raise ValueError("Épocas, lote y tiempo deben ser positivos")
    if max_steps is not None and max_steps <= 0:
        raise ValueError("El límite de pasos debe ser positivo")
    if (config.context_length != train_data.sequence_length
            or config.context_length != validation.sequence_length
            or config.vocab_size != metadata["vocab_size"]):
        raise ValueError("Contexto o vocabulario incompatible")
    device = choose_device(device)
    if device == "cuda":
        free, total = torch.cuda.mem_get_info()
        if free <= 0:
            raise MemoryError("No queda memoria disponible en CUDA")
        print(f"CUDA · {torch.cuda.get_device_name()} · {free // 2**20} MiB libres "
              f"de {total // 2**20} MiB", flush=True)
        torch.cuda.reset_peak_memory_stats()
    settings = {"device": device, "batch_size": batch_size, "learning_rate": learning_rate,
                "seed": SEED, "windows": len(train_data.windows),
                "stop_on_regression": stop_on_regression}
    folder = Path(folder)
    if (folder.parent / "evaluation.json").exists():
        raise FileExistsError("La selección final ya está cerrada")
    with run_lock(folder.parent):
        files = RunFiles(folder, resume)
        if resume:
            state = files.restore(metadata, config, settings, repair=False)
        else:
            state = dict(format=FORMAT, kind="last", run_id=uuid4().hex,
                         config=asdict(config), settings=settings, corpus=metadata,
                         epoch=0, offset=0, step=0, targets=0, elapsed_s=0.0,
                         best_loss=None, best_step=None, history=[])
        with training_budget(folder, state, started, time_limit) as deadline:
            return _train(config, train_data, validation, metadata, files, state,
                          epochs, resume, max_steps, started, deadline)


def _train(config, train_data, validation, metadata, files, state,
           epochs, resume, max_steps, started, deadline):
    settings = state["settings"]
    device = settings["device"]
    batch_size = settings["batch_size"]
    learning_rate = settings["learning_rate"]
    stop_on_regression = settings["stop_on_regression"]
    torch.manual_seed(SEED)
    model = ODAILanguageModel(config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=learning_rate)
    print(f"Dispositivo {device} | {model.count_parameters()} parámetros | "
          f"{len(train_data.windows)} ventanas por época", flush=True)
    if resume:
        files.repair(state, metadata)
        model.load_state_dict(state.pop("model"))
        optimizer.load_state_dict(state.pop("optimizer"))
        torch.set_rng_state(state["cpu_rng"])
        if device == "mps":
            torch.mps.set_rng_state(state["mps_rng"])
        elif device == "cuda":
            torch.cuda.set_rng_state(state["cuda_rng"])
    elapsed_before = state["elapsed_s"]
    interval_start = time.monotonic()
    interval_loss = 0.0
    interval_count = 0
    # Se reserva tiempo para validar el último lote y publicar el estado.
    reserve = min(5.0, (deadline - started) / 10)

    def publish(row, *, validate, retry=False):
        nonlocal reserve
        improved = False
        if validate:
            now = time.monotonic()
            try:
                metrics = score(model, validation.iter_eval_batches(batch_size, device),
                                deadline=deadline)
            except TimeoutError:
                row["validation_timeout"] = True
            else:
                row.pop("validation_timeout", None)
                row["validation"] = metrics
                reserve = 5.0 + 1.25 * (time.monotonic() - now)
                if state["best_loss"] is None or metrics["loss"] < state["best_loss"]:
                    state.update(best_loss=metrics["loss"], best_step=state["step"])
                    improved = True
                elif stop_on_regression and metrics["loss"] > state["best_loss"]:
                    row["stop_reason"] = "validation_regression"

        row["rss_mib"] = peak_memory_mib()
        if device == "mps":
            row["mps_mib"] = torch.mps.current_allocated_memory() / 1024 ** 2
            state["mps_rng"] = torch.mps.get_rng_state()
        elif device == "cuda":
            row["cuda_mib"] = torch.cuda.max_memory_allocated() / 1024 ** 2
            state["cuda_rng"] = torch.cuda.get_rng_state()
        row["elapsed_s"] = elapsed_before + (time.monotonic() - started)
        previous = {}
        if retry:
            previous["previous_timeout"] = state["history"][-1]
            state["history"][-1] = row
        else:
            state["history"].append(row)
        state.update(elapsed_s=row["elapsed_s"], cpu_rng=torch.get_rng_state())
        files.write("last.pt", dict(state, model=model.state_dict(),
                                    optimizer=optimizer.state_dict(), **previous))
        if improved:
            files.write("best.pt", best_weights(dict(state, model=model.state_dict())))
        files.write("metrics.jsonl", state["history"])
        print(json.dumps(row, allow_nan=False), flush=True)
        return bool(row.get("validation_timeout") or row.get("stop_reason"))

    if interval_start >= deadline:
        raise TimeoutError("Presupuesto agotado durante la preparación")
    if state["history"] and state["history"][-1].get("validation_timeout"):
        pending = state["history"][-1]
        if pending["step"] != state["step"] or "validation" in pending:
            raise ValueError("Validación pendiente incompatible con el checkpoint")
        if publish(pending.copy(), validate=True, retry=True):
            return state
        interval_start = time.monotonic()
        if interval_start + reserve >= deadline:
            return state

    while state["epoch"] < epochs:
        if max_steps is not None and state["step"] >= max_steps:
            break
        batches = train_data.iter_train_batches(
            batch_size, device, seed=SEED + state["epoch"], offset=state["offset"]
        )
        for x, y in batches:
            optimizer.zero_grad(set_to_none=True)
            logits = model(x)
            loss = F.cross_entropy(logits.flatten(0, 1), y.flatten())
            value = loss.item()
            if not math.isfinite(value):
                raise FloatingPointError(f"Pérdida no finita en el paso {state['step'] + 1}")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
            optimizer.step()
            del logits, loss
            count = (y != -100).sum().item()
            interval_loss += value * count
            interval_count += count
            state["targets"] += count
            state["step"] += 1
            state["offset"] += len(x)
            end_epoch = state["offset"] == len(train_data.windows)
            if end_epoch:
                state["epoch"] += 1
                state["offset"] = 0
            step = state["step"]
            now = time.monotonic()
            if step == 50:
                validation_batches = math.ceil(len(validation.windows) / batch_size)
                reserve += validation_batches * (now - interval_start) / 50
            rss = peak_memory_mib()
            mps = torch.mps.current_allocated_memory() / 1024 ** 2 if device == "mps" else 0
            high_memory = rss is not None and rss + mps >= MEMORY_LIMIT_MIB
            if device == "cuda":
                high_memory |= torch.cuda.max_memory_allocated() >= MEMORY_LIMIT_MIB * 1024 ** 2
            stop = now + reserve >= deadline or step == max_steps or high_memory
            if not (end_epoch or stop or step == 50 or step % 250 == 0):
                continue
            row = {key: state[key] for key in ("run_id", "step", "epoch", "offset", "targets")}
            row.update(train_loss=interval_loss / interval_count,
                       targets_s=interval_count / max(now - interval_start, 1e-9))
            if high_memory:
                row["stop_reason"] = "memory"
            if publish(row, validate=not high_memory and (end_epoch or stop)):
                return state
            interval_start = time.monotonic()
            interval_count = 0
            interval_loss = 0.0
            if stop or interval_start + reserve >= deadline:
                return state
    return state
