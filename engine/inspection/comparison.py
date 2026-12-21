"""Decisión de calidad de P20 tras comprobar los mínimos y la estabilidad."""
from dataclasses import dataclass


@dataclass(frozen=True)
class PairedDifference:
    """Candidato menos control, en proporciones sin redondear."""
    estimate: float
    lower: float
    upper: float

    def __post_init__(self):
        for value in (self.estimate, self.lower, self.upper):
            if type(value) not in (int, float) or not -1 <= value <= 1:
                raise ValueError("Se requiere una diferencia entre -1 y 1")
        if self.lower > self.upper:
            raise ValueError("Intervalo emparejado invertido")


def compare_quality(*, a: PairedDifference, f: PairedDifference, b: PairedDifference) -> dict:
    """Solo la equivalencia en A, F y B permite desempatar por recursos."""
    if not all(isinstance(item, PairedDifference) for item in (a, f, b)):
        raise ValueError("Se requieren las tres diferencias emparejadas de A, F y B")

    for criterion, difference, margin in (("A", a, 0.02), ("F", f, 0.01), ("B", b, 0.02)):
        # La estimación puede quedar fuera del intervalo de percentiles.
        low = min(difference.estimate, difference.lower)
        high = max(difference.estimate, difference.upper)
        if criterion == "F":
            # Menos afirmaciones sin fundamento favorecen al candidato.
            low, high = -high, -low

        if -margin < low and high < margin:
            continue
        if low > margin:
            outcome = "superior"
        elif high < -margin:
            outcome = "regression"
        else:
            outcome = "inconclusive"
        return {"outcome": outcome, "criterion": criterion, "compare_resources": False}

    return {"outcome": "equivalent", "criterion": None, "compare_resources": True}
