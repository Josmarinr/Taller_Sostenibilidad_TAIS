# ==============================
# MODULO 5: Medicion real del SCI
# ==============================
#
# INSTRUCCIONES:
# Implementa el harness de medicion y el benchmark integrado.
# Este modulo orquesta todos los anteriores.

import time
import json
import csv
from typing import Callable


# ============================================================
# CLASE DE APOYO: SCI_Result
# ============================================================

class SCI_Result:
    def __init__(self, funcion: str, emisiones: float, duracion: float,
                 unidad_funcional: int, energia: float, reduccion: float = None):
        self.funcion = funcion
        self.emisiones_kg_co2 = emisiones
        self.duracion_segundos = duracion
        self.unidad_funcional = unidad_funcional
        self.sci = emisiones / unidad_funcional if unidad_funcional > 0 else 0.0
        self.energia_kwh = energia
        self.reduccion_vs_baseline = reduccion

    def to_dict(self) -> dict:
        return {
            'funcion': self.funcion,
            'emisiones_kg_co2': self.emisiones_kg_co2,
            'duracion_segundos': self.duracion_segundos,
            'unidad_funcional': self.unidad_funcional,
            'sci': self.sci,
            'energia_kwh': self.energia_kwh,
            'reduccion_vs_baseline': self.reduccion_vs_baseline,
        }


class CompareResult:
    def __init__(self, verde: SCI_Result, contaminante: SCI_Result):
        self.verde = verde
        self.contaminante = contaminante
        self.reduccion_pct = (
            ((contaminante.sci - verde.sci) / contaminante.sci * 100)
            if contaminante.sci > 0
            else 0.0
        )


# ============================================================
# TAREA: SCI_Harness
# ============================================================
# Instrumenta cualquier funcion y calcula su contribucion al SCI.
#
# Requisitos:
# - measure(fn: Callable, args: tuple, functional_unit: int) -> SCI_Result
#   Mide tiempo de ejecucion y estima emisiones basado en CPU time.
#   Formula: emisiones_kg = duracion_segundos * 0.00003 * 400.0
#
# - compare(fn_verde, fn_contaminante, args, fu) -> CompareResult
#   retorna la comparacion con reduccion porcentual de SCI
#
# - export_csv(resultados: list, path: str) -> None
#   exporta los resultados a un archivo CSV con headers correctos
#
# PISTA: usa time.perf_counter() para medir con precision.
# La constante 0.00003 representa kWh por segundo de CPU (~108W).
# La constante 400.0 es la intensidad de carbono promedio (gCO2/kWh).


class SCI_Harness:
    KWH_PER_SEC = 0.00003
    CARBON_INTENSITY = 400.0

    def measure(self, fn: Callable, args: tuple, functional_unit: int,
                name: str = None) -> SCI_Result:
        start = time.perf_counter()
        fn(*args)
        elapsed = time.perf_counter() - start
        energia = elapsed * self.KWH_PER_SEC
        emisiones = energia * self.CARBON_INTENSITY / 1000
        func_name = name or getattr(fn, '__name__', str(fn))
        return SCI_Result(
            funcion=func_name,
            emisiones=emisiones,
            duracion=elapsed,
            unidad_funcional=functional_unit,
            energia=energia,
        )

    def compare(self, fn_verde: Callable, fn_contaminante: Callable,
                args: tuple, fu: int) -> CompareResult:
        cont = self.measure(fn_contaminante, args, fu, name=fn_contaminante.__name__)
        verde = self.measure(fn_verde, args, fu, name=fn_verde.__name__)
        return CompareResult(verde, cont)

    def export_csv(self, resultados: list, path: str) -> None:
        if not resultados:
            return
        keys = resultados[0].to_dict().keys()
        with open(path, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=keys)
            writer.writeheader()
            for r in resultados:
                writer.writerow(r.to_dict())


# ============================================================
# TAREA: ejecutar_benchmark_completo()
# ============================================================
# Ejecuta todos los algoritmos de modulos 1-4 instrumentados
# y genera el SCI final del taller.
#
# Retorna un dict con:
# {
#   'sci_total': float,         # SCI promedio de todas las implementaciones verdes
#   'resultados': list[dict],    # Lista de resultados individuales
# }
#
# Debes importar y ejecutar:
# - buscar_log_verde (con datos de prueba)
# - dedup_verde
# - top_k_verde
# - fib_iterativo
# - LRUCache (test de hits/misses)
# - BloomFilter (test de insercion/consulta)
# - procesar_csv_verde (crea un CSV temporal de prueba)
# - CarbonScheduler.schedule
#
# PISTA: crea datos sinteticos pequenos para cada benchmark
# (ej. 10000 logs en vez de 10M). El SCI_Harness se encarga
# de estimar las emisiones proporcionalmente.


def ejecutar_benchmark_completo() -> dict:
    from taller_green_code.modulo1_algoritmos import buscar_log_verde, dedup_verde, top_k_verde
    from taller_green_code.modulo2_cache import fib_iterativo, LRUCache
    from taller_green_code.modulo3_estructuras import BloomFilter, procesar_csv_verde
    from taller_green_code.modulo4_carbon import CarbonScheduler, Job, VentanaCarbon
    import tempfile, csv, os, random, math
    harness = SCI_Harness()
    resultados = []
    # m1 - busqueda binaria
    logs = sorted([{'id': str(i), 'ts': i * 10, 'severity': i % 100} for i in range(10000)], key=lambda x: x['ts'])
    r = harness.measure(buscar_log_verde, (logs, 50000), 10000, name='buscar_log_verde')
    resultados.append(r)
    # m1 - dedup
    logs_dup = [{'id': str(i % 500), 'ts': i, 'severity': i % 100} for i in range(10000)]
    r = harness.measure(dedup_verde, (logs_dup,), 10000, name='dedup_verde')
    resultados.append(r)
    # m1 - top k con heap
    logs_tk = [{'id': str(i), 'ts': i, 'severity': random.randint(0, 999)} for i in range(10000)]
    r = harness.measure(top_k_verde, (logs_tk, 10), 10000, name='top_k_verde')
    resultados.append(r)
    # m2 - fibonacci
    r = harness.measure(fib_iterativo, (1000,), 1, name='fib_iterativo')
    resultados.append(r)
    # m2 - lru
    cache = LRUCache(1000)
    for i in range(1000):
        cache.set(f'k{i}', i)
    def lru_test():
        for i in range(2000):
            cache.get(f'k{random.randint(0, 1500)}')
    r = harness.measure(lru_test, (), 1000, name='lru_cache')
    resultados.append(r)
    # m3 - bloom filter
    bf = BloomFilter(10000, 0.01)
    for i in range(10000):
        bf.add(f'item_{i}')
    def bf_test():
        for i in range(10000):
            _ = f'item_{i}' in bf
    r = harness.measure(bf_test, (), 10000, name='bloom_filter')
    resultados.append(r)
    # m3 - csv con welford
    tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False)
    w = csv.writer(tmp)
    w.writerow(['id', 'latency_ms', 'status'])
    for i in range(50000):
        w.writerow([i, random.gauss(50, 10), 200])
    tmp.close()
    r = harness.measure(procesar_csv_verde, (tmp.name,), 50000, name='procesar_csv_verde')
    resultados.append(r)
    os.unlink(tmp.name)
    # m4 - scheduler
    ventanas = [VentanaCarbon(hora=h, intensidad=max(10, 50 + (h - 4) * 30 if h < 12 else 300 - (h - 12) * 20)) for h in range(24)]
    jobs = [Job(id=f'j{i}', duracion_horas=1.0, deadline=23, puede_pausar=True, prioridad=3) for i in range(20)]
    scheduler = CarbonScheduler()
    def sched_test():
        return scheduler.schedule(jobs, ventanas)
    r = harness.measure(sched_test, (), 20, name='carbon_scheduler')
    resultados.append(r)
    # promedio total
    sci_total = sum(r.sci for r in resultados) / len(resultados) if resultados else 0.0
    return {
        'sci_total': sci_total,
        'resultados': [r.to_dict() for r in resultados],
    }


# ============================================================
# CONFIGURACION DE REFERENCIA (no modificar)
# ============================================================

BENCHMARK_CONFIG = {
    "m1_busqueda":      {"n": 1_000_000, "fu": 10_000},
    "m1_dedup":         {"n": 500_000,   "fu": 500_000},
    "m1_topk":          {"n": 1_000_000, "fu": 1_000_000, "k": 10},
    "m2_pipeline":      {"n": 1_000_000, "fu": 1_000_000},
    "m2_lru":           {"ops": 100_000, "fu": 100_000},
    "m3_bloom":         {"n": 1_000_000, "fu": 1_000_000},
    "m3_csv":           {"filas": 5_000_000, "fu": 5_000_000},
    "m4_scheduler":     {"jobs": 100,    "fu": 100},
}
