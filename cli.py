#!/usr/bin/env python3
"""Puerta de entrada única del sistema: diagnosticar, simular, validar y probar."""

import argparse
import sys
from asistente import cargar_yaml
from asistente.motor import ESTRATEGIAS, adelante, atras, cargar_base
from asistente.explicacion import crear_preguntador_consola, explicar
from asistente.validador import validar_base
from asistente.simulacion import ejecutar_simulacion
from asistente.graficas import generar_graficas

# Convertir diferentes representaciones de verdadero y falso en booleanos.
def _normalizar_bool(val):
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in ("s", "si", "sí", "true", "yes", "1")
    return bool(val)

# Ejecutar el diagnóstico interactivo del sistema experto.
def cmd_diagnosticar(args):
    base = cargar_base(args.reglas)
    reglas = base["reglas"]
    preguntas = base["preguntas"]
    incompatibles = base["incompatibles"]
    estrategia_fn = ESTRATEGIAS[args.estrategia]

    print(f"=== DIAGNÓSTICO (modo={args.modo}, estrategia={args.estrategia}) ===")
    print("Escribe 's' (sí), 'n' (no), o 'porque' para preguntar '¿por qué me lo preguntas?'.\n")

    hechos_si = set()
    hechos_no = set()
    preguntar = crear_preguntador_consola(preguntas, incompatibles, hechos_si, hechos_no)

    if args.modo == "adelante":
        for h in preguntas:
            preguntar(h, ())
        hechos_finales, _, origen = adelante(reglas, hechos_si, estrategia=estrategia_fn)
        conclusiones = hechos_finales - hechos_si
    else:
        if args.objetivo:
            objetivos = [args.objetivo]
        else:
            todas_conclusiones = {r.conclusion for r in reglas}
            todas_premisas = {p for r in reglas for p in r.premisas}
            objetivos = sorted(todas_conclusiones - todas_premisas)

        hechos_trabajo = set()
        origen = {}
        for obj in objetivos:
            atras(obj, reglas, hechos_trabajo, preguntar, estrategia=estrategia_fn, origen=origen)

        # Aplicar anulaciones (ej. C2a anula C3a y C4a si ambos sentidos van lentos)
        reglas_disparadas = {r.id for r in origen.values()}
        anuladas = {aid for r in reglas if r.id in reglas_disparadas for aid in r.anula}
        conclusiones = {
            h for h, r in origen.items()
            if r.id not in anuladas and all(origen[p].id not in anuladas for p in r.premisas if p in origen)
        }

    print("\n=== RESULTADO DEL DIAGNÓSTICO ===")
    if conclusiones:
        for c in sorted(conclusiones):
            print(f"  -> {c}")
    else:
        print("  No se ha detectado ninguna avería ni acción necesaria.")

    resp = input("\n¿Quieres ver la explicación ('¿cómo lo has concluido?')? [s/n]: ").strip().lower()
    if resp in ("s", "si", "sí", "como", "cómo", "¿cómo lo has concluido?"):
        print("\n[Explicación - ¿Cómo lo he concluido?]")
        if not conclusiones:
            print("  No se disparó ninguna regla con los datos aportados.")
        else:
            for c in sorted(conclusiones):
                for linea in explicar(c, origen):
                    print(" ", linea)

# Comprobación que la base de conocimientos no contenga errores.
def cmd_validar(args):
    base = cargar_base(args.reglas)
    informe = validar_base(base)
    print(f"=== VALIDACIÓN DE {args.reglas} ===")
    print(f"Preguntas: {informe['num_preguntas']} | Reglas: {informe['num_reglas']} | Incompatibles: {informe['num_incompatibles']}")
    if informe["advertencias"]:
        print("\nAdvertencias:")
        for adv in informe["advertencias"]:
            print(f"  [AVISO] {adv}")
    if informe["errores"]:
        print("\nErrores encontrados:")
        for err in informe["errores"]:
            print(f"  [ERROR] {err}")
        sys.exit(1)
    print("\n[OK] La base de conocimiento es válida: sin reglas muertas, ciclos ni errores.")

# Ejecutar los casos de prueba definidos en el archivo casos.yaml.
def cmd_probar(args):
    base = cargar_base(args.reglas)
    datos_casos = cargar_yaml(args.casos) or {}
    casos = datos_casos.get("casos", [])
    estrategia_fn = ESTRATEGIAS[args.estrategia]

    print(f"=== EJECUTANDO {len(casos)} CASOS DE PRUEBA (estrategia={args.estrategia}) ===\n")
    fallos = 0

    for caso in casos:
        cid = caso["id"]
        desc = caso.get("descripcion", "")
        respuestas = caso.get("respuestas", {}) or {}
        espera = set(caso.get("espera", []) or [])
        no_espera = set(caso.get("no_espera", []) or [])

        hechos_iniciales = {h for h, v in respuestas.items() if _normalizar_bool(v)}
        hechos_finales, _, _ = adelante(base["reglas"], hechos_iniciales, estrategia=estrategia_fn)
        obtenidas = hechos_finales - hechos_iniciales

        faltan = espera - obtenidas
        sobran = no_espera & obtenidas

        if not faltan and not sobran:
            print(f"[PASS] {cid}: {desc}")
        else:
            fallos += 1
            print(f"[FAIL] {cid}: {desc}")
            if faltan:
                print(f"       Faltan conclusiones esperadas : {sorted(faltan)}")
            if sobran:
                print(f"       Salieron conclusiones prohibidas: {sorted(sobran)}")

    print(f"\nResumen: {len(casos) - fallos}/{len(casos)} casos superados.")
    if fallos > 0:
        sys.exit(1)

# Ejecutar la simulación y comparar el control difuso con el control clásico.
def cmd_simular(args):
    print("=== SIMULACIÓN COMPARADA: CONTROL DIFUSO VS CONTROL CLÁSICO ===")
    res = ejecutar_simulacion(duracion_s=args.duracion)
    ruta_img = generar_graficas(res, ruta_salida=args.salida)

    m_dif = res["metricas"]["difuso"]
    m_cla = res["metricas"]["clasico"]

    print(f"\n{'Métrica':<30} | {'Control Difuso':>15} | {'Control Clásico':>15}")
    print("-" * 66)
    print(f"{'Potencia media (W)':<30} | {m_dif['potencia_media_w']:>15.2f} | {m_cla['potencia_media_w']:>15.2f}")
    print(f"{'Potencia máxima (W)':<30} | {m_dif['potencia_max_w']:>15.2f} | {m_cla['potencia_max_w']:>15.2f}")
    print(f"{'Energía consumida (Wh)':<30} | {m_dif['energia_wh']:>15.3f} | {m_cla['energia_wh']:>15.3f}")
    print(f"{'Brusquedad media (W/s)':<30} | {m_dif['brusquedad_media_w_s']:>15.2f} | {m_cla['brusquedad_media_w_s']:>15.2f}")
    print(f"{'Salto máximo en 1s (W)':<30} | {m_dif['salto_maximo_w']:>15.2f} | {m_cla['salto_maximo_w']:>15.2f}")
    print(f"{'Velocidad media (km/h)':<30} | {m_dif['velocidad_media_kmh']:>15.2f} | {m_cla['velocidad_media_kmh']:>15.2f}")
    print(f"\nGráficas guardadas en: {ruta_img}")

# Función principal.
def main():
    parser = argparse.ArgumentParser(description="Sistema Experto y Control Difuso - Bicicleta Eléctrica")
    subparsers = parser.add_subparsers(dest="comando", required=True)

    p_diag = subparsers.add_parser("diagnosticar", help="Inicia un diagnóstico interactivo")
    p_diag.add_argument("--reglas", default="conocimiento/reglas.yaml")
    p_diag.add_argument("--modo", choices=["adelante", "atras"], default="atras")
    p_diag.add_argument("--estrategia", choices=["prioridad", "especificidad", "orden"], default="prioridad")
    p_diag.add_argument("--objetivo", default=None)
    p_diag.set_defaults(func=cmd_diagnosticar)

    p_sim = subparsers.add_parser("simular", help="Ejecuta la simulación difusa y la compara con control clásico")
    p_sim.add_argument("--duracion", type=int, default=120)
    p_sim.add_argument("--salida", default="simulacion_comparada.png")
    p_sim.set_defaults(func=cmd_simular)

    p_val = subparsers.add_parser("validar", help="Valida reglas muertas, ciclos e incompatibilidades")
    p_val.add_argument("--reglas", default="conocimiento/reglas.yaml")
    p_val.set_defaults(func=cmd_validar)

    p_prob = subparsers.add_parser("probar", help="Pasa todos los casos de prueba de casos.yaml")
    p_prob.add_argument("--reglas", default="conocimiento/reglas.yaml")
    p_prob.add_argument("--casos", default="conocimiento/casos.yaml")
    p_prob.add_argument("--estrategia", choices=["prioridad", "especificidad", "orden"], default="prioridad")
    p_prob.set_defaults(func=cmd_probar)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()