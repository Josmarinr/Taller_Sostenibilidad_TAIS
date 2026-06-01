# ==============================
# MODULO 3: Estructuras de datos y acceso a disco
# ==============================
#
# INSTRUCCIONES:
# Implementa las versiones "verde" de cada estructura/algoritmo.
# Las versiones contaminantes estan como referencia.

import math
import hashlib
import csv


# ============================================================
# VERSION CONTAMINANTE — dict plano, 12GB de RAM para 50M URLs
# ============================================================

class DictURLs:
    def __init__(self):
        self.data: dict[str, bool] = {}

    def insert(self, url: str) -> None:
        self.data[url] = True

    def search(self, url: str) -> bool:
        return self.data.get(url, False)

# ============================================================
# TAREA: PatriciaTrie (Trie comprimido)
# ============================================================
# Requisitos:
# - insert(url: str) -> None
# - search(url: str) -> bool   O(m) donde m = len(url)
# - starts_with(prefix: str) -> list[str]  O(m + k)
# - memory_footprint() -> int  (bytes aproximados)
# - El trie comprimido debe usar <=30% de la RAM del dict equivalente
#   para un conjunto de 100k URLs con prefijos comunes
#
# PISTA: en un Trie normal cada caracter es un nodo.
# En un Patricia Trie, comprimes caminos sin bifurcaciones en un solo nodo.


class _PTNode:
    def __init__(self, label=''):
        self.label = label
        self.children = {}
        self.end = False


class PatriciaTrie:
    def __init__(self):
        self.root = _PTNode()

    def insert(self, url: str) -> None:
        node = self.root
        i = 0
        while i < len(url):
            child = node.children.get(url[i])
            if child is None:
                new = _PTNode(url[i:])
                node.children[url[i]] = new
                node = new
                i = len(url)
            else:
                common = 0
                lim = min(len(child.label), len(url) - i)
                while common < lim and child.label[common] == url[i + common]:
                    common += 1
                if common == len(child.label):
                    node = child
                    i += common
                else:
                    split = _PTNode(child.label[:common])
                    child.label = child.label[common:]
                    split.children[child.label[0]] = child
                    node.children[url[i]] = split
                    if i + common < len(url):
                        rest = _PTNode(url[i + common:])
                        split.children[rest.label[0]] = rest
                        node = rest
                    else:
                        node = split
                    i = len(url)
        node.end = True

    def search(self, url: str) -> bool:
        node = self.root
        i = 0
        while i < len(url):
            child = node.children.get(url[i])
            if child is None:
                return False
            if url[i:].startswith(child.label):
                node = child
                i += len(child.label)
            else:
                return False
        return node.end

    def _walk_and_collect(self, node, path, results):
        if node.end:
            results.append(path)
        for c in node.children.values():
            self._walk_and_collect(c, path + c.label, results)

    def starts_with(self, prefix: str) -> list[str]:
        node = self.root
        i = 0
        path = ''
        while i < len(prefix):
            child = node.children.get(prefix[i])
            if child is None:
                return []
            common = 0
            lim = min(len(child.label), len(prefix) - i)
            while common < lim and child.label[common] == prefix[i + common]:
                common += 1
            if common == 0:
                return []
            path += child.label
            node = child
            i += common
        results = []
        self._walk_and_collect(node, path, results)
        return results

    def memory_footprint(self) -> int:
        total = 0
        def _walk(n):
            nonlocal total
            total += 56 + len(n.label) + 8 * len(n.children)
            for c in n.children.values():
                _walk(c)
        _walk(self.root)
        return total


# ============================================================
# VERSION CONTAMINANTE — set en RAM para 500M eventos
# ============================================================

class SetDedup:
    def __init__(self):
        self.data: set[str] = set()

    def add(self, item: str):
        self.data.add(item)

    def contains(self, item: str) -> bool:
        return item in self.data

# ============================================================
# TAREA: BloomFilter
# ============================================================
# Filtro de Bloom para deduplicacion sin almacenar elementos.
#
# Requisitos:
# - __init__(n: int, fp_rate: float) — calcula automaticamente
#   tamano optimo del bitarray y numero de hash functions
# - add(item: str) -> None
# - __contains__(item: str) -> bool
# - false_positive_rate() -> float  (tasa real medida)
# - El bitarray debe ser un bytearray, NO una lista de bool
# - Para 1M inserciones con fp_rate=0.01: usar <2MB RAM
#
# Formulas:
#   m = -(n * ln(p)) / (ln(2)^2)   # tamano optimo del bitarray
#   k = (m / n) * ln(2)            # hash functions optimas
#
# PISTA: usa double hashing con sha256 + md5 para generar k posiciones


class BloomFilter:
    def __init__(self, n: int, fp_rate: float):
        self.n = n
        self.fp_rate = fp_rate
        self.m = int(-(n * math.log(fp_rate)) / (math.log(2) ** 2))
        self.k = max(1, int((self.m / n) * math.log(2)))
        self.bit_array = bytearray((self.m + 7) // 8)
        self.inserted = 0

    def _hashes(self, item: str) -> list[int]:
        h1 = int(hashlib.sha256(item.encode()).hexdigest(), 16)
        h2 = int(hashlib.md5(item.encode()).hexdigest(), 16)
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, item: str):
        for pos in self._hashes(item):
            byte_idx = pos // 8
            bit_idx = pos % 8
            self.bit_array[byte_idx] |= (1 << bit_idx)
        self.inserted += 1

    def __contains__(self, item: str) -> bool:
        for pos in self._hashes(item):
            byte_idx = pos // 8
            bit_idx = pos % 8
            if not (self.bit_array[byte_idx] & (1 << bit_idx)):
                return False
        return True

    def false_positive_rate(self) -> float:
        return (1 - math.exp(-self.k * self.inserted / self.m)) ** self.k


# ============================================================
# VERSION CONTAMINANTE — carga todo el CSV en RAM (8GB)
# ============================================================

def procesar_csv_contaminante(path: str) -> dict:
    with open(path) as f:
        datos = f.readlines()
    valores = []
    for linea in datos[1:]:
        try:
            valores.append(float(linea.split(',')[1]))
        except (ValueError, IndexError):
            pass
    n = len(valores)
    media = sum(valores) / n
    varianza = sum((x - media) ** 2 for x in valores) / n
    valores.sort()
    p95 = valores[int(n * 0.95)]
    p99 = valores[int(n * 0.99)]
    return {
        'count': n,
        'mean': media,
        'std_dev': math.sqrt(varianza),
        'p95': p95,
        'p99': p99,
    }

# ============================================================
# TAREA: procesar_csv_verde(path, chunk_size=50000)
# ============================================================
# Debe calcular: media, desviacion estandar, percentil 95 y 99
# de la columna 'latency_ms' SIN cargar todo en memoria.
#
# PISTAS:
# - Usa el algoritmo de Welford para media/varianza en streaming
# - Para percentiles: implementa reservoir sampling con 1000 muestras
# - Lee el CSV por chunks/filas, nunca tengas mas de chunk_size
#   lineas en memoria
#
# Algoritmo de Welford (una sola pasada):
#   para cada valor x:
#     count += 1
#     delta = x - mean
#     mean += delta / count
#     delta2 = x - mean
#     M2 += delta * delta2
#   varianza = M2 / count


def procesar_csv_verde(path: str, chunk_size: int = 50000, col_idx: int = 1) -> dict:
    count = 0
    mean = 0.0
    m2 = 0.0
    reservoir = []
    reservoir_size = 1000
    with open(path, newline='') as f:
        reader = csv.reader(f)
        headers = next(reader, None)
        for row in reader:
            count += 1
            try:
                x = float(row[col_idx])
            except (ValueError, IndexError):
                count -= 1
                continue
            delta = x - mean
            mean += delta / count
            delta2 = x - mean
            m2 += delta * delta2
            if len(reservoir) < reservoir_size:
                reservoir.append(x)
            else:
                j = int(hashlib.md5(str(count).encode()).hexdigest(), 16) % count
                if j < reservoir_size:
                    reservoir[j] = x
    if count == 0:
        return {'count': 0, 'mean': 0.0, 'std_dev': 0.0, 'p95': None, 'p99': None}
    var = m2 / count
    std = math.sqrt(var)
    reservoir.sort()
    p95_idx = min(int(len(reservoir) * 0.95), len(reservoir) - 1)
    p99_idx = min(int(len(reservoir) * 0.99), len(reservoir) - 1)
    return {
        'count': count,
        'mean': mean,
        'std_dev': std,
        'p95': reservoir[p95_idx],
        'p99': reservoir[p99_idx],
    }
