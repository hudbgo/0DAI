"""Compara por validación y abre la partición de prueba tras elegir candidato."""
import argparse
import hashlib
import json
import math
import time
from itertools import islice
from pathlib import Path

import torch

from engine.data.corpus import Corpus
from engine.safe_save import check_destination, safe_save
from engine.training.language import MEMORY_LIMIT_MIB, choose_device, load_best, load_checkpoint, score
from engine.training.run_lock import elapsed_seconds, run_lock
from experiments.train_language import document_data, training_data
from experiments.train_tokenizer import load_corpus_tokenizer


TRAIN_SAMPLE_BATCHES = 256
EVAL_BATCH_SIZE = 4
SAMPLE_SEED = 101


def target_counts(dataset, vocab_size):
    # El primer token de cada documento no es un objetivo. Tampoco el relleno.
    return torch.bincount(torch.cat([w[1:] for w in dataset.windows]), minlength=vocab_size)


def unigram(train_counts, dataset):
    """Referencia de frecuencias suavizada con una observación por token."""
    counts = train_counts.double() + 1
    probs = counts / counts.sum()
    targets = target_counts(dataset, len(counts))
    n = targets.sum().item()
    loss = -(probs.log() * targets).sum().item() / n
    return {"loss": loss, "perplexity": math.exp(loss), "targets": n,
            "accuracy": targets[probs.argmax()].item() / n}


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def scale_checks(history, validation, baseline, *, elapsed_s=None):
    """Presupuesto conservador para duplicar el coste en un equipo de 16 GiB."""
    losses = [row["validation"]["loss"] for row in history if "validation" in row]
    if elapsed_s is None:
        elapsed_s = history[-1]["elapsed_s"]
    return {
        "beats_unigram": validation["loss"] < baseline["loss"],
        "validation_improves": len(losses) >= 2 and losses[-1] < min(losses[:-1]),
        "complete_epochs": history[-1]["epoch"] == 3 and history[-1]["offset"] == 0,
        "time_budget": 2 * elapsed_s <= 2700,
        "memory_budget": all(row["rss_mib"] is not None
                             and row["rss_mib"] + row.get("mps_mib", 0) < MEMORY_LIMIT_MIB
                             and row.get("cuda_mib", 0) < MEMORY_LIMIT_MIB
                             for row in history)
    }


def continuations(model, tokenizer, device):
    samples = []
    torch.manual_seed(SAMPLE_SEED)
    for prompt in ("The Python interpreter", "A dictionary", "When an exception is raised"):
        ids = torch.tensor([tokenizer.encode(prompt)], device=device)
        output = model.generate(ids, max_new_tokens=48, temperature=0.8, top_k=20)
        tokens = output[0, ids.shape[1]:].tolist()
        triples = list(zip(tokens, tokens[1:], tokens[2:]))
        samples.append({"prompt": prompt, "generated": tokenizer.decode(tokens),
                        "repeated_trigrams": 1 - len(set(triples)) / len(triples)})
    return samples


def evaluate_run(path, run, *, final, device, deadline=None):
    if not run.is_dir():
        raise FileNotFoundError(run)
    if (run / "evaluation.json").exists():
        if final:
            raise FileExistsError("La selección final ya está cerrada")
        # Una ejecución cerrada es inmutable. No crear un bloqueo en P15.
        return _evaluate_run(path, run, final=False, device=device, deadline=deadline)
    with run_lock(run):
        return _evaluate_run(path, run, final=final, device=device, deadline=deadline)


def _snapshot(folder):
    hashes = {}
    names = ["best.pt", "last.pt", "metrics.jsonl"]
    if (folder / "budget.jsonl").exists():
        names.append("budget.jsonl")
    for name in names:
        path = folder / name
        if folder.is_symlink() or path.is_symlink() or not path.is_file():
            raise ValueError(f"Archivo de ejecución no válido: {path}")
        hashes[name] = file_hash(path)
    return hashes


def _evaluate_run(path, run, *, final, device, deadline):
    output = run / "evaluation.json"
    if final:
        check_destination(output)
    names = ["base"]
    if final and (run / "large").exists():
        names.append("large")
    snapshots = {name: _snapshot(run / name) for name in names}
    corpus = Corpus(path)
    tokenizer, metadata = load_corpus_tokenizer(corpus)
    model, base = load_best(run / "base", metadata, device)
    length = model.config.context_length
    training, validation = training_data(corpus, tokenizer, metadata, length)
    counts = target_counts(training, metadata["vocab_size"])
    baseline = unigram(counts, validation)
    candidates = {}
    report = {"device": device, "corpus": metadata, "validation_documents": validation.document_count,
              "unigram_validation": baseline, "candidates": candidates,
              "train_sample": {"seed": SAMPLE_SEED, "max_batches": TRAIN_SAMPLE_BATCHES,
                               "batch_size": EVAL_BATCH_SIZE}}
    for name in names:
        folder = run / name
        if name == "base":
            state = base
        else:
            model, state = load_best(folder, metadata, device)
            if (state["settings"] != base["settings"] or model.config.context_length != length
                    or model.config.n_layers != base["config"]["n_layers"]
                    or model.config.dropout != base["config"]["dropout"]):
                raise ValueError("Configuraciones de entrenamiento no comparables")
        last = load_checkpoint(folder / "last.pt", metadata, "last")
        history = [json.loads(line) for line in
                   (folder / "metrics.jsonl").read_text(encoding="utf-8").splitlines()]
        if not history or any(row["run_id"] != state["run_id"] for row in history):
            raise ValueError("Registro de entrenamiento incompatible")
        if (last["history"] != history or last["step"] != history[-1]["step"]
                or last["best_step"] != state["step"]
                or any(last[key] != state[key] for key in ("run_id", "best_loss", "settings", "config"))):
            raise ValueError("Publicación incompleta. Recupera la ejecución antes de evaluar")
        elapsed_s = elapsed_seconds(folder, last)
        del last
        if history[-1].get("validation_timeout"):
            raise ValueError("Validación pendiente. Reanuda antes de evaluar")
        if not any(row["step"] == state["step"] and "validation" in row
                   and row["validation"]["loss"] == state["best_loss"] for row in history):
            raise ValueError("No consta la validación del checkpoint")
        sample = training.iter_train_batches(EVAL_BATCH_SIZE, device, seed=SAMPLE_SEED)
        train_metrics = score(model, islice(sample, TRAIN_SAMPLE_BATCHES), deadline=deadline)
        metrics = score(model, validation.iter_eval_batches(EVAL_BATCH_SIZE, device),
                        deadline=deadline)
        snapshot = snapshots[name]
        candidates[name] = {
            "step": state["step"], "run_id": state["run_id"], "parameters": model.count_parameters(),
            "sha256": snapshot["best.pt"], "snapshot": snapshot, "config": state["config"],
            "train_sample": train_metrics, "validation": metrics, "elapsed_s": elapsed_s,
            "loss_gap": metrics["loss"] - train_metrics["loss"],
            "samples": continuations(model, tokenizer, device)
        }
        if name == "base":
            report["scale_checks"] = scale_checks(history, metrics, baseline, elapsed_s=elapsed_s)
    if any(_snapshot(run / name) != snapshots[name] for name in names):
        raise ValueError("La ejecución ha cambiado durante la validación")
    if not final:
        return report

    winner = min(candidates, key=lambda name: candidates[name]["validation"]["loss"])
    report["selected"] = winner
    folder = run / winner
    model, _ = load_best(folder, metadata, device)
    test = document_data(corpus, tokenizer, metadata, "test", length)
    report["test_documents"] = test.document_count
    report["test"] = score(model, test.iter_eval_batches(EVAL_BATCH_SIZE, device), deadline=deadline)
    report["unigram_test"] = unigram(counts, test)
    for name, record in candidates.items():
        if _snapshot(run / name) != record["snapshot"]:
            raise ValueError("La ejecución ha cambiado durante la evaluación")
    with safe_save(output) as staged:
        staged.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--device", choices=("auto", "mps", "cpu", "cuda"), default="auto")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--validation", action="store_true")
    mode.add_argument("--final", action="store_true")
    args = parser.parse_args()
    result = evaluate_run(args.corpus, args.run, final=args.final, device=choose_device(args.device),
                          deadline=time.monotonic() + 540)
    print(json.dumps(result, indent=2, allow_nan=False))
