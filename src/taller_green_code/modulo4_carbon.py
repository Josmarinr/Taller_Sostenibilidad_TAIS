# ==============================
# MODULO 4: Carbon awareness y time/demand shifting
# ==============================
#
# INSTRUCCIONES:
# Implementa las versiones "verde" de cada clase/funcion.
# Las versiones contaminantes estan como referencia.

from dataclasses import dataclass
from typing import Callable
import time
import math


@dataclass
class Job:
    id: str
    duracion_horas: float
    deadline: int
    puede_pausar: bool
    prioridad: int           # 1=critico, 2=normal, 3=diferible


@dataclass
class VentanaCarbon:
    hora: int                # 0-23
    intensidad: float        # gCO2/kWh


# ============================================================
# VERSION CONTAMINANTE — asigna todos los jobs a la hora actual
# ============================================================

class NaiveScheduler:
    def schedule(self, jobs: list[Job], ventanas: list[VentanaCarbon]) -> dict:
        return {j.id: 0 for j in jobs}

# ============================================================
# TAREA: CarbonScheduler
# ============================================================
# Scheduler que minimiza SCI de la cola de jobs.
#
# Algoritmo requerido:
# 1. Clasifica ventanas de 24h en: verde (<100), amarilla (100-250), roja (>250)
# 2. Asigna jobs diferibles (prioridad >= 2) a ventanas verdes usando greedy
# 3. Jobs criticos (prioridad = 1) se asignan a la primera hora disponible
# 4. Calcula SCI_total = suma(E_job * I_ventana) / total_requests_procesados
#
# Metodos:
# - schedule(jobs, ventanas) -> dict[str, int]  (job_id -> hora_inicio)
# - sci_estimado(schedule, jobs, ventanas) -> float
# - carbon_evitado_vs_naive(schedule, jobs, ventanas) -> float  (gCO2)
#
# PISTA: ordena las ventanas por intensidad ascendente.
# Para cada job diferible, busca la ventana verde con menor intensidad.


class CarbonScheduler:
    def schedule(self, jobs: list[Job], ventanas: list[VentanaCarbon]) -> dict:
        verdes = sorted([v for v in ventanas if v.intensidad < 100], key=lambda x: x.intensidad)
        amarillas = sorted([v for v in ventanas if 100 <= v.intensidad <= 250], key=lambda x: x.intensidad)
        rojas = sorted([v for v in ventanas if v.intensidad > 250], key=lambda x: x.intensidad)
        schedule = {}
        green_idx = 0
        for job in sorted(jobs, key=lambda j: j.prioridad):
            if job.prioridad >= 2:
                assigned = False
                while green_idx < len(verdes):
                    v = verdes[green_idx]
                    if v.hora + job.duracion_horas <= job.deadline:
                        schedule[job.id] = v.hora
                        green_idx += 1
                        assigned = True
                        break
                    green_idx += 1
                if not assigned:
                    for v in amarillas + rojas:
                        if v.hora + job.duracion_horas <= job.deadline:
                            schedule[job.id] = v.hora
                            assigned = True
                            break
                if not assigned:
                    schedule[job.id] = 0
            else:
                schedule[job.id] = 0
        return schedule

    def sci_estimado(self, schedule: dict, jobs: list[Job], ventanas: list[VentanaCarbon]) -> float:
        ventana_map = {v.hora: v for v in ventanas}
        total_emissions = 0.0
        total_r = 0
        for job in jobs:
            hora = schedule.get(job.id, 0)
            v = ventana_map.get(hora, ventanas[0])
            energia = job.duracion_horas * 0.1
            total_emissions += energia * v.intensidad
            total_r += 1
        return total_emissions / total_r if total_r > 0 else 0.0

    def carbon_evitado_vs_naive(self, schedule: dict, jobs: list[Job], ventanas: list[VentanaCarbon]) -> float:
        naive = NaiveScheduler()
        naive_sched = naive.schedule(jobs, ventanas)
        sci_naive = self.sci_estimado(naive_sched, jobs, ventanas)
        sci_opt = self.sci_estimado(schedule, jobs, ventanas)
        return sci_naive - sci_opt


# ============================================================
# VERSION CONTAMINANTE — llama a la API cada vez
# ============================================================

class NaivePredictor:
    def predict(self, horizon_hours: int) -> list[float]:
        return [300.0] * horizon_hours

# ============================================================
# TAREA: CarbonPredictor
# ============================================================
# Predice intensidad de carbono para las proximas N horas
# usando datos historicos (serie temporal de 30 dias).
#
# Requisitos:
# - fit(historical: list[tuple[int,float]]) -> None
#   entrena con (unix_timestamp, gCO2_kWh)
# - predict(horizon_hours: int) -> list[float]
#   usa promedio movil ponderado + patron diario (24h seasonality)
# - cache: cada prediccion valida por 30min evita recalculo
# - error_mae() -> float  (mean absolute error sobre holdout set)
#
# PISTA: calcula el promedio de intensidad para cada hora del dia (0-23)
# usando los datos historicos. Combina ese patron diario (70%)
# con un promedio movil reciente (30%) para suavizar.


class CarbonPredictor:
    def __init__(self):
        self.hourly_pattern = {}
        self.recent_avg = 0.0
        self._fitted = False
        self._last_predict = 0
        self._cached = []
        self._historical = []

    def fit(self, historical: list[tuple[int, float]]) -> None:
        self._historical = historical
        hours = [[] for _ in range(24)]
        recent = []
        for ts, val in historical:
            h = time.gmtime(ts).tm_hour
            hours[h].append(val)
            recent.append(val)
        self.hourly_pattern = {}
        for h in range(24):
            if hours[h]:
                self.hourly_pattern[h] = sum(hours[h]) / len(hours[h])
            else:
                self.hourly_pattern[h] = 0.0
        if recent:
            n = min(len(recent), 168)
            self.recent_avg = sum(recent[-n:]) / n
        split = int(len(historical) * 0.8)
        if split > 0:
            train = historical[:split]
            test = historical[split:]
            self._mae = sum(abs(pred - actual)
                for _, pred, actual in [
                    (None, self.hourly_pattern.get(time.gmtime(ts).tm_hour, 0), val)
                    for ts, val in test
                ]) / len(test) if test else 0.0
        else:
            self._mae = 0.0
        self._fitted = True

    def predict(self, horizon_hours: int) -> list[float]:
        now = int(time.time())
        if now - self._last_predict < 1800 and len(self._cached) >= horizon_hours:
            return self._cached[:horizon_hours]
        preds = []
        for h in range(horizon_hours):
            hour_of_day = time.gmtime(now + h * 3600).tm_hour
            seasonal = self.hourly_pattern.get(hour_of_day, 50.0)
            pred = seasonal * 0.7 + self.recent_avg * 0.3
            preds.append(pred)
        self._cached = preds
        self._last_predict = now
        return preds

    def error_mae(self) -> float:
        return self._mae


# ============================================================
# VERSION CONTAMINANTE — ejecuta sin importar intensidad
# ============================================================

class NoBreaker:
    def check_and_act(self, intensidad: float, job: Job) -> tuple[bool, str]:
        return (True, "sin control")

# ============================================================
# TAREA: EnergyCircuitBreaker
# ============================================================
# Patron Circuit Breaker aplicado a consumo energetico.
#
# Estados: VERDE -> AMARILLO -> ROJO -> VERDE (tras cooldown)
#
# En estado ROJO:
# - Rechaza jobs de prioridad 3
# - Jobs aceptados corren con degradacion
# - Loguea gCO2 evitado por cada accion
#
# Implementa:
# - check_and_act(intensidad: float, job: Job) -> tuple[bool, str]
#   retorna (puede_ejecutar, motivo)
# - get_state() -> str
# - reset() -> None
# - carbon_saved_log() -> list[dict]
#
# Umbrales:
#   UMBRAL_AMARILLO = 150.0 gCO2/kWh
#   UMBRAL_ROJO = 280.0 gCO2/kWh
#   COOLDOWN = 1800 segundos


class EnergyCircuitBreaker:
    UMBRAL_AMARILLO = 150.0
    UMBRAL_ROJO = 280.0
    COOLDOWN_SEGUNDOS = 1800

    def __init__(self):
        self._state = "VERDE"
        self._last_red = 0
        self._log = []

    def check_and_act(self, intensidad: float, job: Job) -> tuple[bool, str]:
        now = time.time()
        if self._state == "ROJO" and now - self._last_red >= self.COOLDOWN_SEGUNDOS:
            self._state = "VERDE"
        if intensidad < self.UMBRAL_AMARILLO:
            self._state = "VERDE"
            return (True, "intensidad baja")
        elif intensidad <= self.UMBRAL_ROJO:
            self._state = "AMARILLO"
            return (True, "intensidad media, ejecutar con precaucion")
        else:
            self._state = "ROJO"
            self._last_red = now
            if job.prioridad >= 3:
                carbon_saved = job.duracion_horas * 0.1 * intensidad
                self._log.append({
                    'job_id': job.id,
                    'hora': time.strftime('%H:%M', time.gmtime(now)),
                    'carbon_saved_g': round(carbon_saved, 2),
                    'motivo': f"intensidad {intensidad} supera umbral rojo"
                })
                return (False, "intensidad demasiado alta para jobs de baja prioridad")
            return (True, "rojo pero critico, ejecutar con degradacion")

    def get_state(self) -> str:
        now = time.time()
        if self._state == "ROJO" and now - self._last_red >= self.COOLDOWN_SEGUNDOS:
            self._state = "VERDE"
        return self._state

    def reset(self) -> None:
        self._state = "VERDE"
        self._last_red = 0

    def carbon_saved_log(self) -> list[dict]:
        return self._log
