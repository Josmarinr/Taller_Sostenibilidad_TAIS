# ==============================
# MODULO 2: Cache, memoizacion y computacion lazy
# ==============================
#
# INSTRUCCIONES:
# Implementa las versiones "verde" de cada funcion.
# Las versiones contaminantes estan como referencia.

import threading
from concurrent.futures import ThreadPoolExecutor, as_completed


# ============================================================
# VERSION CONTAMINANTE — O(2^n)
# ============================================================

def fib_contaminante(n: int) -> int:
    if n <= 1:
        return n
    return fib_contaminante(n - 1) + fib_contaminante(n - 2)

# ============================================================
# TAREA 1: fib_memo(n) — memoizacion manual con dict, sin lru_cache
# TAREA 2: fib_iterativo(n) — O(n) tiempo, O(1) espacio
# TAREA 3: fib_matrix(n) — O(log n) con exponenciacion de matrices 2x2
# ============================================================


# TODO: refactor estos 3 metodos a una clase? mejor no, cada uno
# tiene perfil energetico distinto, los dejo separados

def fib_memo(n: int) -> int:
    cache = {0: 0, 1: 1}
    def _fib(x):
        if x in cache:
            return cache[x]
        cache[x] = _fib(x - 1) + _fib(x - 2)
        return cache[x]
    return _fib(n)


def fib_iterativo(n: int) -> int:
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b


def fib_matrix(n: int) -> int:
    if n <= 1:
        return n
    def mat_mul(a, b):
        return [
            [a[0][0]*b[0][0] + a[0][1]*b[1][0], a[0][0]*b[0][1] + a[0][1]*b[1][1]],
            [a[1][0]*b[0][0] + a[1][1]*b[1][0], a[1][0]*b[0][1] + a[1][1]*b[1][1]],
        ]
    def mat_pow(mat, exp):
        result = [[1, 0], [0, 1]]
        base = mat
        while exp:
            if exp & 1:
                result = mat_mul(result, base)
            base = mat_mul(base, base)
            exp >>= 1
        return result
    base = [[1, 1], [1, 0]]
    return mat_pow(base, n)[0][1]


# ============================================================
# VERSION CONTAMINANTE — recalcula cada score sin cache
# ============================================================

def calcular_sin_cache(user_id: str) -> float:
    import random
    return random.random() * 100

# ============================================================
# TAREA: LRUCache desde cero
# ============================================================
# Requisitos:
# - get(key) -> valor o None, O(1)
# - set(key, value) -> None, O(1)
# - evict al insertar cuando capacity alcanzada
# - thread-safe (usa threading.Lock)
# - metodo stats() -> {'hits': int, 'misses': int, 'hit_rate': float}
#
# PISTA: usa un dict + lista doblemente enlazada


class _Node:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class LRUCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.cache = {}
        self.head = _Node(None, None)
        self.tail = _Node(None, None)
        self.head.next = self.tail
        self.tail.prev = self.head
        self.lock = threading.Lock()
        self._hits = 0
        self._misses = 0

    def _remove(self, node):
        prev = node.prev
        nxt = node.next
        prev.next = nxt
        nxt.prev = prev

    def _add_to_front(self, node):
        node.next = self.head.next
        node.prev = self.head
        self.head.next.prev = node
        self.head.next = node

    def get(self, key):
        with self.lock:
            if key in self.cache:
                self._hits += 1
                node = self.cache[key]
                self._remove(node)
                self._add_to_front(node)
                return node.value
            self._misses += 1
            return None

    def set(self, key, value):
        with self.lock:
            if key in self.cache:
                node = self.cache[key]
                node.value = value
                self._remove(node)
                self._add_to_front(node)
            else:
                if len(self.cache) >= self.capacity and self.capacity > 0:
                    lru = self.tail.prev
                    self._remove(lru)
                    del self.cache[lru.key]
                if self.capacity > 0:
                    node = _Node(key, value)
                    self.cache[key] = node
                    self._add_to_front(node)

    def stats(self) -> dict:
        with self.lock:
            total = self._hits + self._misses
            hit_rate = self._hits / total if total > 0 else 0.0
            return {'hits': self._hits, 'misses': self._misses, 'hit_rate': hit_rate}


# ============================================================
# VERSION CONTAMINANTE — carga todos los usuarios en RAM
# ============================================================

import random as _random


def _cargar_usuario(uid):
    return {'id': uid, 'activo': _random.random() > 0.05, 'score_base': _random.random()}


def _calcular_score(u):
    return u['score_base'] * (1 + _random.random())


def pipeline_contaminante(user_ids: list) -> list:
    usuarios = [_cargar_usuario(uid) for uid in user_ids]
    activos = [u for u in usuarios if u['activo']]
    scores = [_calcular_score(u) for u in activos]
    top = sorted(scores, reverse=True)[:100]
    return top

# ============================================================
# TAREA: pipeline_verde(user_ids) usando generadores
# ============================================================
# Nunca debe tener mas de ~200 usuarios en memoria simultaneamente
# Retorna el top-100 de scores (lista de floats)


def pipeline_verde(user_ids):
    def _gen():
        for uid in user_ids:
            u = _cargar_usuario(uid)
            if u['activo']:
                yield _calcular_score(u)
    scores = []
    for s in _gen():
        scores.append(s)
        if len(scores) > 200:
            scores.sort(reverse=True)
            scores = scores[:100]
    scores.sort(reverse=True)
    return scores[:100]


def pipeline_paralelo(user_ids, workers=4):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futuros = {ex.submit(_calcular_score, _cargar_usuario(uid)): uid for uid in user_ids}
        scores = []
        for fut in as_completed(futuros):
            s = fut.result()
            if s is not None:
                scores.append(s)
                if len(scores) > 200:
                    scores.sort(reverse=True)
                    scores = scores[:100]
    scores.sort(reverse=True)
    return scores[:100]
