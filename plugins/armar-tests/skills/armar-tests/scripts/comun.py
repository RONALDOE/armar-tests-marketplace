"""Lectura, formato y puntaje compartidos por los scripts de armar-tests."""
import json, math, re, unicodedata
from pathlib import Path


def norm(s):
    s = unicodedata.normalize("NFD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w%.,-]+", " ", s)).strip()


def cargar(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def guardar(p, d):
    Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ops(q):
    return q.get("options") or []


def abierta(q):
    return q.get("type") == "shortanswer"


def claves(q):
    return [i for i, o in enumerate(ops(q)) if o.get("is_correct") is True]


def letra(i):
    return chr(65 + i)


def puntos_abiertas(qs):
    return sum(q.get("puntos", 1) for q in qs if abierta(q))


def redondeo(x):
    return math.floor(x + 0.5)


# ---------- puntaje ----------
def acierta(q, r):
    if r is None or r == "" or r == []: return False
    sel = {int(x) for x in (r if isinstance(r, list) else [r])}
    return sel == set(claves(q))


def nota(qs, resp):
    cerradas = [(i, q) for i, q in enumerate(qs) if not abierta(q)]
    if not cerradas: return None
    n = sum(acierta(q, resp.get(i)) for i, q in cerradas)
    return n, len(cerradas), redondeo(n / len(cerradas) * 100)


def disc(qs, resp):
    """Porcentaje de cada dimensión entre su mínimo y su máximo posibles, con lo respondido."""
    out = {}
    for d in "DISC":
        g = [(ops(q), resp[i]) for i, q in enumerate(qs) if q["disc_dimension"] == d and resp.get(i) is not None]
        lo = sum(min(o["peso"] for o in O) for O, _ in g); hi = sum(max(o["peso"] for o in O) for O, _ in g)
        out[d] = redondeo((sum(O[int(r)]["peso"] for O, r in g) - lo) / (hi - lo) * 100) if g else 0
    return out


def bloques(qs):
    """Agrupa preguntas seguidas que comparten `texto`: (texto, [(número, pregunta)])."""
    out = []
    for n, q in enumerate(qs, 1):
        tx = q.get("texto") or None
        if out and tx and out[-1][0] == tx: out[-1][1].append((n, q))
        else: out.append((tx, [(n, q)]))
    return out


def rango(g):
    return f"la pregunta {g[0][0]}" if len(g) == 1 else f"las preguntas {g[0][0]} a {g[-1][0]}"
