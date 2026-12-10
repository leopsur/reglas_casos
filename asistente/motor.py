import json
from dataclasses import dataclass


@dataclass(frozen=True)
class Regla:
    """SI premisas (todas) ENTONCES conclusión (con prioridad y anulaciones opcionales)."""
    id: str
    premisas: tuple[str, ...]
    conclusion: str
    prioridad: int = 0
    anula: tuple[str, ...] = ()


def cargar_base(ruta):
    """Lee preguntas, incompatibles y reglas desde un archivo .yaml/.yml o .json."""
    with open(ruta, encoding="utf-8") as f:
        if ruta.endswith((".yaml", ".yml")):
            import yaml
            datos = yaml.safe_load(f) or {}
        else:
            datos = json.load(f)

    reglas = [
        Regla(
            id=r["id"],
            premisas=tuple(r["si"]),
            conclusion=r["entonces"],
            prioridad=r.get("prioridad", 0),
            anula=tuple(r.get("anula", [])),
        )
        for r in datos.get("reglas", [])
    ]
    return {
        "preguntas": datos.get("preguntas", {}),
        "incompatibles": datos.get("incompatibles", []),
        "reglas": reglas,
    }


# --- Estrategias de resolución de conflictos ---

def por_orden(conflicto):
    """La primera regla de la lista."""
    return conflicto[0]


def por_especificidad(conflicto):
    """La regla con más premisas (la más concreta). Empate: mayor prioridad."""
    return max(conflicto, key=lambda r: (len(r.premisas), r.prioridad))


def por_prioridad(conflicto):
    """La regla con mayor prioridad numérica. Empate: más premisas."""
    return max(conflicto, key=lambda r: (r.prioridad, len(r.premisas)))


ESTRATEGIAS = {
    "orden": por_orden,
    "especificidad": por_especificidad,
    "prioridad": por_prioridad,
}


# --- Encadenamiento hacia delante ---

def adelante(reglas, hechos, estrategia=por_prioridad):
    """Dispara reglas hasta que el conjunto conflicto queda vacío."""
    hechos = set(hechos)
    disparadas, traza, origen = set(), [], {}
    while True:
        conflicto = [
            r for r in reglas
            if set(r.premisas) <= hechos and r.id not in disparadas
        ]
        if not conflicto:
            return hechos, traza, origen

        r = estrategia(conflicto)
        disparadas.add(r.id)
        for id_anulada in r.anula:
            disparadas.add(id_anulada)

        traza.append(([c.id for c in conflicto], r.id, r.conclusion))
        if r.conclusion not in hechos:
            hechos.add(r.conclusion)
            origen[r.conclusion] = r


# --- Encadenamiento hacia atrás ---

def atras(objetivo, reglas, hechos, preguntar, estrategia=por_prioridad, pila=(), origen=None):
    """¿Se puede demostrar objetivo? Añade a hechos lo que demuestra y guarda origen."""
    if origen is None:
        origen = {}
    if objetivo in hechos:
        return True

    candidatas = [r for r in reglas if r.conclusion == objetivo]
    if not candidatas:
        if preguntar(objetivo, pila):
            hechos.add(objetivo)
            return True
        return False

    # Ordenamos las reglas candidatas según la estrategia elegida.
    ordenadas = sorted(
        candidatas,
        key=lambda r: (r.prioridad, len(r.premisas)) if estrategia == por_prioridad else (len(r.premisas), r.prioridad),
        reverse=True,
    )

    for r in ordenadas:
        if all(atras(premisa, reglas, hechos, preguntar, estrategia, pila + (r.id,), origen)
               for premisa in r.premisas):
            hechos.add(objetivo)
            origen[objetivo] = r
            return True

    return False