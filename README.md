# Sistema Experto y Controlador Difuso — Bicicleta Eléctrica

Proyecto final de **Modelos de Inteligencia Artificial (MIA)**. Combina un **sistema experto basado en reglas** para diagnóstico mecánico (inspirado en guías Park Tool) con un **controlador difuso Mamdani** (`scikit-fuzzy`) para la asistencia del motor eléctrico de una e-bike, cumpliendo con los límites del **Reglamento (UE) 168/2013** (máx. 250W, corte a 25 km/h, asistencia proporcional al esfuerzo del ciclista).

---

## Características Principales

1. **Sistema Experto de Diagnóstico**:
   - Inferencia hacia adelante y hacia atrás.
   - Estrategias de resolución de conflictos: por prioridad, especificidad y orden de reglas.
   - Motor de explicación interactivo (`¿por qué me lo preguntas?` y `¿cómo lo has concluido?`).
   - Gestión de hechos incompatibles.
2. **Controlador Difuso Mamdani**:
   - Variables de entrada: Cadencia del ciclista (rpm), Par/Esfuerzo (Nm) y Velocidad (km/h).
   - Variable de salida: Potencia del motor (W).
   - Cumplimiento normativo UE (pedelec L1e-A / EPAC).
3. **Simulación y Validación**:
   - Simulación temporal comparada entre control difuso y control clásico (todo/nada o lineal).
   - Generación automática de gráficas comparativas (`matplotlib`).
   - Validador estático de la base de conocimiento (detección de reglas muertas, ciclos e inconsistencias).
   - Batería de casos de prueba automatizados.

---

## Estructura del Proyecto

```text
.
├── cli.py                        # Interfaz de línea de comandos (CLI unificada)
├── requirements.txt              # Dependencias del proyecto
├── asistente/
│   ├── __init__.py
│   ├── motor.py                  # Motor de inferencia (adelante/atrás) y evaluación de reglas
│   ├── difuso.py                 # Controlador difuso Mamdani (scikit-fuzzy)
│   ├── explicacion.py            # Módulo de explicaciones (¿por qué? / ¿cómo?)
│   ├── validador.py              # Validador de consistencia de la base de conocimiento
│   ├── simulacion.py             # Simulación temporal del comportamiento de la e-bike
│   └── graficas.py               # Generación de gráficas comparativas
└── conocimiento/
    ├── reglas.yaml               # Base de conocimiento (síntomas, averías y reglas)
    └── casos.yaml                # Casos de prueba para validación automática
```

---

## Instalación

1. Clonar o situarse en el directorio del proyecto.
2. Crear y activar un entorno virtual de Python:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
3. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

---

## Uso y Comandos

El proyecto dispone de una interfaz de línea de comandos unificada (`cli.py`).

### 1. Diagnóstico Interactivo
Permite interactuar con el sistema experto para diagnosticar problemas mecánicos o eléctricos en la bicicleta:
```bash
python3 cli.py diagnosticar
```
Opciones adicionales:
- `--modo`: `atras` (por defecto) o `adelante`.
- `--estrategia`: `prioridad` (por defecto), `especificidad` o `orden`.
- `--objetivo`: Especificar una conclusión concreta a verificar.

### 2. Validación de la Base de Conocimiento
Verifica que `reglas.yaml` no contenga ciclos, reglas muertas o contradicciones:
```bash
python3 cli.py validar
```

### 3. Ejecución de Casos de Prueba
Ejecuta la batería de pruebas definida en `casos.yaml` para comprobar el correcto funcionamiento del motor de inferencia:
```bash
python3 cli.py probar
```

### 4. Simulación Difusa vs. Control Clásico
Simula el comportamiento de la e-bike durante un recorrido y genera una gráfica comparativa (`simulacion_comparada.png`) con métricas de potencia media, energía consumida y brusquedad:
```bash
python3 cli.py simular --duracion 120 --salida simulacion_comparada.png
```

---

## Requisitos

- Python 3.10+
- Dependencias indicadas en `requirements.txt` (`numpy`, `scipy`, `networkx`, `scikit-fuzzy`, `matplotlib`, `pyyaml`).
