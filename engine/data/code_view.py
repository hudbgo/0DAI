"""Vista visible de P19 con intervalos UTF-8 para las citas de P21."""
import re
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class FormattedCodeView:
    text: str
    fragment_spans: tuple[tuple[int, int], ...]
    prompt_span: tuple[int, int]

    def fits_context(self, encode: Callable[[str], list[int]]) -> bool:
        """Perfil P20. El codificador incluye los controles de entrada."""
        return 1 <= len(encode(self.text)) <= 256 - 96


def format_code_view(view: dict) -> FormattedCodeView:
    """Delimita solo los campos visibles sin alterar los textos originales."""
    if not isinstance(view, dict) or view.keys() != {"fragments", "prompt"}:
        raise ValueError("La vista requiere exclusivamente fragments y prompt")
    fragments = view["fragments"]
    prompt = view["prompt"]
    if not isinstance(fragments, list):
        raise ValueError("fragments debe ser una lista")

    # Reservar el mismo prefijo de línea en todos los fragmentos y la pregunta.
    used = set()
    for text in [*fragments, prompt]:
        if not isinstance(text, str) or re.search(r"\r(?!\n)", text):
            raise ValueError("Se requiere texto con finales de línea LF o CRLF")
        used.update(re.findall(r"^(\|+) ", text, re.MULTILINE))
    marker = "|"
    while marker in used:
        marker += "|"

    parts = []
    spans = []
    offset = 0
    for index, fragment in enumerate(fragments):
        header = f"{marker} F{index}\n"
        start = offset + len(header)  # Cabeceras ASCII.
        end = start + len(fragment.encode("utf-8"))
        spans.append((start, end))
        parts.extend((header, fragment, "\n"))
        offset = end + 1

    header = f"{marker} P\n"
    start = offset + len(header)
    parts.extend((header, prompt))
    return FormattedCodeView(
        "".join(parts), tuple(spans), (start, start + len(prompt.encode("utf-8")))
    )


def parse_code_view(text: str) -> dict:
    """Recupera la vista y rechaza cabeceras, índices o separadores no canónicos."""
    marker, space, body = text.partition(" ")
    if not space or not re.fullmatch(r"\|+", marker):
        raise ValueError("Marcador de vista inválido")

    blocks = body.split(f"\n{marker} ")
    contents = [block.partition("\n")[2] for block in blocks]
    view = {"fragments": contents[:-1], "prompt": contents[-1]}
    if format_code_view(view).text != text:
        raise ValueError("Formato de vista no canónico")
    return view
