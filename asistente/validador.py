"""Validador de la base de conocimiento: reglas muertas, ciclos, premisas huérfanas e incompatibles."""


def validar_base(base):
    preguntas = base.get("preguntas", {})
    incompatibles = base.get("incompatibles", [])
    reglas = base.get("reglas", [])

    errores = []
    advertencias = []

    conclusiones = {r.conclusion for r in reglas}
    ids_vistos = set()

    # 1. IDs duplicados y premisas sin pregunta ni regla que las concluya.
    for r in reglas:
        if r.id in ids_vistos:
            errores.append(f"ID de regla duplicado: '{r.id}'.")
        ids_vistos.add(r.id)

        for premisa in r.premisas:
            if premisa not in preguntas and premisa not in conclusiones:
                errores.append(
                    f"Regla '{r.id}': la premisa '{premisa}' no tiene pregunta en 'preguntas' "
                    "ni la concluye ninguna regla."
                )

    # 2. Detección de ciclos en el grafo de dependencias (DFS).
    grafo = {}
    for r in reglas:
        for premisa in r.premisas:
            grafo.setdefault(premisa, set()).add(r.conclusion)

    estado_nodo = {}

    def dfs_ciclo(nodo, camino):
        estado_nodo[nodo] = 1
        for vecino in grafo.get(nodo, []):
            if estado_nodo.get(vecino, 0) == 1:
                idx = camino.index(vecino)
                ciclo = " -> ".join(camino[idx:] + [vecino])
                errores.append(f"Ciclo detectado en las reglas: {ciclo}.")
            elif estado_nodo.get(vecino, 0) == 0:
                dfs_ciclo(vecino, camino + [vecino])
        estado_nodo[nodo] = 2

    for nodo in list(grafo.keys()):
        if estado_nodo.get(nodo, 0) == 0:
            dfs_ciclo(nodo, [nodo])

    # 3. Revisión de hechos incompatibles.
    vocabulario = set(preguntas.keys()) | conclusiones | {p for r in reglas for p in r.premisas}
    pares_incompatibles = []
    for par in incompatibles:
        if len(par) != 2:
            errores.append(f"Entrada mal formada en 'incompatibles': {par}.")
            continue
        a, b = par
        pares_incompatibles.append((a, b))
        if a not in vocabulario or b not in vocabulario:
            advertencias.append(f"Par incompatible [{a}, {b}] contiene un hecho no usado en preguntas ni reglas.")

    # 4. Reglas muertas (exigen hechos incompatibles o premisas inalcanzables).
    alcanzables = set(preguntas.keys())
    cambio = True
    while cambio:
        cambio = False
        for r in reglas:
            if all(p in alcanzables for p in r.premisas):
                if r.conclusion not in alcanzables:
                    alcanzables.add(r.conclusion)
                    cambio = True

    for r in reglas:
        premisas = set(r.premisas)
        for a, b in pares_incompatibles:
            if a in premisas and b in premisas:
                errores.append(
                    f"Regla muerta '{r.id}': exige simultáneamente '{a}' y '{b}', que son incompatibles."
                )
        if not all(p in alcanzables for p in premisas):
            errores.append(
                f"Regla muerta '{r.id}': nunca podrá dispararse desde las preguntas observables."
            )

    return {
        "valida": len(errores) == 0,
        "errores": errores,
        "advertencias": advertencias,
        "num_preguntas": len(preguntas),
        "num_reglas": len(reglas),
        "num_incompatibles": len(incompatibles),
    }