"""Terminal local de 0DAI para generación y consulta documental."""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import torch

from engine.data.corpus import Corpus
from engine.training.language import choose_device, load_best
from experiments.evaluate_language import file_hash
from experiments.train_tokenizer import load_corpus_tokenizer


def display(text):
    """Los textos recuperados y generados no controlan el terminal."""
    return "".join(char if char.isprintable() or char == "\n" else " " for char in text)


def search(corpus, query, limit=3):
    """Busca palabras completas en entrenamiento y prioriza la frase literal."""
    terms = re.findall(r"\w+", query.casefold())
    if not terms:
        raise ValueError("Escribe alguna palabra para buscar")
    phrase = re.compile(r"\b" + r"\s+".join(map(re.escape, terms)) + r"\b", re.I)
    words = [re.compile(r"\b" + re.escape(word) + r"\b", re.I) for word in dict.fromkeys(terms)]
    rows = {row["content_hash"]: row for row in corpus.rows if row["split"] == "train"}
    hits = []
    for text in corpus.iter_texts("train"):
        matches = [pattern.search(text) for pattern in words]
        if not all(matches):
            continue
        row = rows[hashlib.sha256(text.encode("utf-8")).hexdigest()]
        match = phrase.search(text)
        start = (match or matches[0]).start()
        line = text.count("\n", 0, start) + 1
        excerpt = text[max(0, start - 80):start + 240].strip()
        rank = (match is None, -len(phrase.findall(text)), start, row["relative_path"])
        hits.append((rank, row, line, excerpt))
    return [(row, line, excerpt) for _, row, line, excerpt in sorted(hits)[:limit]]


def show_search(corpus, query):
    print("[Documentación local · búsqueda por palabras]")
    results = search(corpus, query)
    if not results:
        print("Sin coincidencias.")
    for row, line, excerpt in results:
        print(display(f"\n{row['relative_path']} · línea {line} · {row['revision']}"))
        print(display(row["source"]))
        print(display(excerpt))


def selected_model(run, metadata, device):
    report_path = run / "evaluation.json"
    if run.is_symlink() or report_path.is_symlink():
        raise ValueError("La selección no admite enlaces simbólicos")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    name = report["selected"]
    if name not in ("base", "large") or report["corpus"] != metadata:
        raise ValueError("Selección o corpus incompatible")
    record = report["candidates"][name]
    folder = run / name
    path = folder / "best.pt"
    if folder.is_symlink() or path.is_symlink() or file_hash(path) != record["sha256"]:
        raise ValueError("El archivo seleccionado ha cambiado")
    model, state = load_best(folder, metadata, device)
    if state["run_id"] != record["run_id"] or state["step"] != record["step"]:
        raise ValueError("La selección no corresponde a este checkpoint")
    return model, name, record


def complete(model, tokenizer, prompt, *, device, temperature, top_k, max_tokens):
    if not prompt.strip():
        raise ValueError("La entrada está vacía")
    if not math.isfinite(temperature) or temperature <= 0 or top_k < 1 or max_tokens < 1:
        raise ValueError("Usa temperatura, top-k y longitud positivos")
    ids = tokenizer.encode(prompt)
    limit = model.config.context_length
    if len(ids) > limit:
        print(f"Aviso de contexto: se conservan los últimos {limit} de {len(ids)} tokens "
              "de entrada. Se ha descartado el inicio.", file=sys.stderr)
        ids = ids[-limit:]
    output = model.generate(torch.tensor([ids], device=device), max_new_tokens=max_tokens,
                            temperature=temperature, top_k=top_k)
    return tokenizer.decode(output[0, len(ids):].tolist())


def run(args):
    corpus = Corpus(args.corpus)
    if args.search is not None:
        show_search(corpus, args.search)
        return
    tokenizer, metadata = load_corpus_tokenizer(corpus)
    device = choose_device(args.device)
    model, name, record = selected_model(args.run, metadata, device)
    torch.manual_seed(args.seed)

    def info():
        print(f"0DAI · {name} · {device} · paso {record['step']} · "
              f"{model.count_parameters()} parámetros")
        print(model.config)
        print(f"Pérdida de validación {record['validation']['loss']:.4f}")

    def generate(prompt):
        text = complete(model, tokenizer, prompt, device=device, temperature=args.temperature,
                        top_k=args.top_k, max_tokens=args.max_tokens)
        print(f"[Continuación generada por 0DAI · {name} · {device}]")
        print(display(text))

    if args.info:
        info()
    elif args.prompt is not None:
        generate(args.prompt)
    else:
        info()
        print("Escribe un inicio de texto o usa /buscar palabras, /info o /salir.")
        while True:
            try:
                line = input("0DAI> ")
            except (EOFError, KeyboardInterrupt):
                break
            if line.strip() == "/salir":
                break
            if line.strip() == "/info":
                info()
            elif line.startswith("/buscar "):
                show_search(corpus, line[8:])
            elif line.strip():
                generate(line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--device", choices=("auto", "mps", "cpu", "cuda"), default="auto")
    parser.add_argument("--max-tokens", type=int, default=48)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top-k", type=int, default=20)
    parser.add_argument("--seed", type=int, default=101)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prompt")
    mode.add_argument("--search")
    mode.add_argument("--info", action="store_true")
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, FileNotFoundError) as error:
        parser.error(str(error))
