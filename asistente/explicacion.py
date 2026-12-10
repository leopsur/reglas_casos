def explicar(hecho, origen, nivel=0):
    """Devuelve el árbol que justifica cómo se ha concluido un hecho."""
    sangria = "  " * nivel
    if hecho not in origen:
        return [f"{sangria}{hecho}: dato inicial"]

    regla = origen[hecho]
    lineas = [f"{sangria}{hecho}: por {regla.id}"]
    for premisa in regla.premisas:
        lineas.extend(explicar(premisa, origen, nivel + 1))
    return lineas


def crear_preguntador_consola(preguntas, incompatibles, hechos_si, hechos_no):
    """Crea la función preguntar(hecho, pila) usando los textos del YAML."""
    def preguntar(hecho, pila):
        if hecho in hechos_si:
            return True
        if hecho in hechos_no:
            return False

        # Comprobar incompatibilidades con lo ya respondido.
        for a, b in incompatibles:
            if (hecho == a and b in hechos_si) or (hecho == b and a in hechos_si):
                hechos_no.add(hecho)
                return False

        texto = preguntas.get(hecho, f"¿Es cierto «{hecho}»?")
        while True:
            resp = input(f"{texto} (s/n/porque): ").strip().lower()
            if resp in ("porque", "por que", "¿por qué me lo preguntas?", "?"):
                if pila:
                    reglas_pila = ", ".join(reversed(pila))
                    print(f"  -> Lo necesito para aplicar: {reglas_pila}")
                else:
                    print(f"  -> Es un dato inicial necesario para evaluar '{hecho}'.")
            elif resp in ("s", "si", "sí"):
                hechos_si.add(hecho)
                return True
            elif resp in ("n", "no"):
                hechos_no.add(hecho)
                return False
            else:
                print("  Responde 's', 'n' o 'porque'.")

    return preguntar