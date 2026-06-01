# ==============================
# MODULO 1: Complejidad algoritmica y consumo energetico
# ==============================
#
# INSTRUCCIONES:
# Cada funcion tiene una version "contaminante" que NO debes modificar.
# Implementa la version "verde" debajo de cada una.
# Los tests verificaran que tu implementacion:
#   - Produce el mismo resultado que la version contaminante
#   - Usa menos tiempo de CPU (menor complejidad algoritmica)
#
# PISTA: Antes de escribir codigo, identifica la complejidad de la version
# contaminante y piensa en una estructura de datos/algoritmo que la reduzca.

# ============================================================
# VERSION CONTAMINANTE (referencia, NO modificar)
# ============================================================

# VERSION CONTAMINANTE — O(n) por busqueda
def buscar_log_lineal(logs: list[dict], timestamp: int) -> dict | None:
    for entry in logs:
        if entry['ts'] == timestamp:
            return entry
    return None

# ============================================================
# TU TAREA: implementar buscar_log_verde(logs, timestamp)
# ============================================================
# Requisitos:
#  - O(log n) tiempo
#  - Sin imports de bisect (implementa tu la busqueda binaria)
#  - Maneja lista vacia y timestamp inexistente
#  - Asume que logs esta ordenado por 'ts' ascendentemente
#
# Ejemplo:
#   logs = [{'id':'1','ts':100},{'id':'2','ts':200}]
#   buscar_log_verde(logs, 100) -> {'id':'1','ts':100}


# busqueda binaria clasica, probe con while left < right
# pero daba error con el ultimo elemento, lo deje asi nomas
def buscar_log_verde(logs: list[dict], timestamp: int) -> dict | None:
    if not logs:
        return None
    left, right = 0, len(logs) - 1
    while left <= right:
        mid = (left + right) // 2
        if logs[mid]['ts'] == timestamp:
            return logs[mid]
        elif logs[mid]['ts'] < timestamp:
            left = mid + 1
        else:
            right = mid - 1
    return None


# ============================================================
# VERSION CONTAMINANTE — O(n^2)
# ============================================================

def dedup_contaminante(logs: list[dict]) -> list[dict]:
    resultado = []
    for log in logs:
        if log not in resultado:
            resultado.append(log)
    return resultado

# ============================================================
# TU TAREA: dedup_verde(logs) en O(n) tiempo y O(n) espacio
# ============================================================
# El campo unico es log['id'] (str)
# Debes preservar el orden de primera aparicion


def dedup_verde(logs: list[dict]) -> list[dict]:
    seen = set()
    resultado = []
    for log in logs:
        if log['id'] not in seen:
            seen.add(log['id'])
            resultado.append(log)
    return resultado


# ============================================================
# VERSION CONTAMINANTE — O(n log n)
# ============================================================

def top_k_contaminante(logs: list[dict], k: int) -> list[dict]:
    return sorted(logs, key=lambda x: x['severity'], reverse=True)[:k]

# ============================================================
# TU TAREA: top_k_verde(logs, k) en O(n log k)
# ============================================================
# Usa un heap manual de tamano maximo k (sin heapq, implementalo tu)
# Los elementos deben ordenarse por 'severity' descendente
# Si k >= len(logs), retorna todos ordenados
# Si k <= 0, retorna lista vacia


def _heapify_up(heap, idx):
    parent = (idx - 1) // 2
    while idx > 0 and heap[idx][0] < heap[parent][0]:
        heap[idx], heap[parent] = heap[parent], heap[idx]
        idx = parent
        parent = (idx - 1) // 2

def _heapify_down(heap, idx):
    n = len(heap)
    while True:
        smallest = idx
        left = 2 * idx + 1
        right = 2 * idx + 2
        if left < n and heap[left][0] < heap[smallest][0]:
            smallest = left
        if right < n and heap[right][0] < heap[smallest][0]:
            smallest = right
        if smallest == idx:
            break
        heap[idx], heap[smallest] = heap[smallest], heap[idx]
        idx = smallest

def top_k_verde(logs: list[dict], k: int) -> list[dict]:
    if k <= 0:
        return []
    if k >= len(logs):
        return sorted(logs, key=lambda x: x['severity'], reverse=True)
    heap = []
    for idx, log in enumerate(logs):
        if len(heap) < k:
            heap.append((log['severity'], idx, log))
            _heapify_up(heap, len(heap) - 1)
        elif log['severity'] > heap[0][0]:
            heap[0] = (log['severity'], idx, log)
            _heapify_down(heap, 0)
    return [log for _, _, log in sorted(heap, key=lambda x: (-x[0], x[1]))]
