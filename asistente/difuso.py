"""Controlador difuso Mamdani para potencia de asistencia del motor (Reglamento UE 168/2013)."""

import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl


class ControladorDifusoMotor:
    """Controlador difuso Mamdani con scikit-fuzzy para asistencia de bicicleta eléctrica."""

    def __init__(self):
        # 1. Universos de discurso (según tabla del dosier).
        self.cadencia = ctrl.Antecedent(np.arange(0, 121, 1), "cadencia")
        self.pendiente = ctrl.Antecedent(np.arange(-10, 15.5, 0.5), "pendiente")
        self.asistencia = ctrl.Consequent(np.arange(0, 251, 1), "asistencia")

        # 2. Funciones de pertenencia.
        self.cadencia["baja"] = fuzz.trapmf(self.cadencia.universe, [0, 0, 35, 55])
        self.cadencia["media"] = fuzz.trimf(self.cadencia.universe, [45, 70, 95])
        self.cadencia["alta"] = fuzz.trapmf(self.cadencia.universe, [85, 105, 120, 120])

        self.pendiente["bajada"] = fuzz.trapmf(self.pendiente.universe, [-10, -10, -4, -1])
        self.pendiente["llano"] = fuzz.trimf(self.pendiente.universe, [-2.5, 0, 3])
        self.pendiente["subida"] = fuzz.trimf(self.pendiente.universe, [1.5, 5.5, 9.5])
        self.pendiente["subida_fuerte"] = fuzz.trapmf(self.pendiente.universe, [8, 11, 15, 15])

        self.asistencia["nula"] = fuzz.trimf(self.asistencia.universe, [0, 0, 30])
        self.asistencia["suave"] = fuzz.trimf(self.asistencia.universe, [20, 75, 130])
        self.asistencia["media"] = fuzz.trimf(self.asistencia.universe, [110, 165, 215])
        self.asistencia["maxima"] = fuzz.trapmf(self.asistencia.universe, [195, 230, 250, 250])

        # 3. Reglas difusas.
        reglas = [
            ctrl.Rule(self.pendiente["bajada"], self.asistencia["nula"]),
            ctrl.Rule(self.pendiente["llano"] & (self.cadencia["baja"] | self.cadencia["media"]), self.asistencia["suave"]),
            ctrl.Rule(self.pendiente["llano"] & self.cadencia["alta"], self.asistencia["media"]),
            ctrl.Rule(self.pendiente["subida"] & (self.cadencia["baja"] | self.cadencia["media"]), self.asistencia["media"]),
            ctrl.Rule(self.pendiente["subida"] & self.cadencia["alta"], self.asistencia["maxima"]),
            ctrl.Rule(self.pendiente["subida_fuerte"], self.asistencia["maxima"]),
        ]

        self.sistema = ctrl.ControlSystem(reglas)
        self.simulador = ctrl.ControlSystemSimulation(self.sistema)

    def calcular(self, cadencia_rpm, pendiente_pct, velocidad_kmh=15.0):
        # Reglamento (UE) 168/2013: sin pedaleo no hay asistencia
        if cadencia_rpm <= 0:
            return 0.0

        self.simulador.input["cadencia"] = float(np.clip(cadencia_rpm, 0, 120))
        self.simulador.input["pendiente"] = float(np.clip(pendiente_pct, -10, 15))
        self.simulador.compute()
        potencia_base = float(self.simulador.output["asistencia"])

        # Corte progresivo entre 22 y 25 km/h
        if velocidad_kmh >= 25.0:
            factor_vel = 0.0
        elif velocidad_kmh > 22.0:
            factor_vel = (25.0 - velocidad_kmh) / 3.0
        else:
            factor_vel = 1.0

        return float(np.clip(potencia_base * factor_vel, 0.0, 250.0))

class ControladorEscalonadoClasico:
    """Controlador de comparación basado en umbrales rígidos (sin lógica difusa)."""

    def calcular(self, cadencia_rpm, pendiente_pct, velocidad_kmh=15.0):
        if cadencia_rpm <= 0 or velocidad_kmh >= 25.0:
            return 0.0

        if pendiente_pct < -1.0:
            pot = 0.0
        elif pendiente_pct < 2.0:
            pot = 80.0 if cadencia_rpm < 85 else 160.0
        elif pendiente_pct < 8.0:
            pot = 165.0 if cadencia_rpm < 85 else 240.0
        else:
            pot = 240.0

        if velocidad_kmh > 22.0:
            pot *= (25.0 - velocidad_kmh) / 3.0
        return float(np.clip(pot, 0.0, 250.0))