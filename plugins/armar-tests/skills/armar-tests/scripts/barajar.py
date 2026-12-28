#!/usr/bin/env python3
"""Reparte las respuestas correctas entre las posiciones A, B, C, D. Uso: barajar.py fuente.json"""
import argparse, collections, random, sys
from comun import cargar, claves, guardar, letra, ops


def barajar(t, semilla):
    """Reparte las claves entre las posiciones. Respeta `orden_fijo` y las escalas DISC."""
    if t["scoring_type"] == "disc": sys.exit("DISC usa escalas ordenadas: no se baraja")
    rnd = random.Random(semilla)
    movibles = [q for q in t["questions"] if len(claves(q)) == 1 and not q.get("orden_fijo")]
    for k in {len(ops(q)) for q in movibles}:
        g = [q for q in movibles if len(ops(q)) == k]
        meta = [i % k for i in range(len(g))]
        for _ in range(500):
            rnd.shuffle(meta)
            if not any(meta[i] == meta[i + 1] == meta[i + 2] for i in range(len(meta) - 2)): break
        for q, m in zip(g, meta):
            buena = ops(q)[claves(q)[0]]; resto = [o for o in ops(q) if o is not buena]
            rnd.shuffle(resto); resto.insert(m, buena); q["options"] = resto


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fuente"); ap.add_argument("--semilla", type=int, default=7)
    a = ap.parse_args(); t = cargar(a.fuente); barajar(t, a.semilla); guardar(a.fuente, t)
    c = collections.Counter(letra(claves(q)[0]) for q in t["questions"] if len(claves(q)) == 1)
    print("Claves por posición:", dict(sorted(c.items())))
