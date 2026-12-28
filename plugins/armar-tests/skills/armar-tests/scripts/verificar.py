#!/usr/bin/env python3
"""Verifica un test. Acciones:
  estructura FUENTE              errores de armado y pistas que delatan la respuesta
  ciego      FUENTE              crea ciego.md, sin claves, para que alguien lo resuelva
  calificar  FUENTE RESPUESTAS   compara respuestas.json con la clave
  simular    FUENTE              nota de quien adivina o usa trucos
  documentos FUENTE CARPETA      revisa el Word/PDF: completo y sin claves para el candidato
  resultados FUENTE CSV          analiza respuestas reales, pregunta por pregunta
  todo       FUENTE [--respuestas R] [--carpeta C]   resumen con lo que pasa, falla o falta
"""
import argparse, ast, collections, contextlib, csv, io, math, operator, re, statistics, sys
from pathlib import Path
from comun import (abierta, acierta, bloques, cargar, claves, disc, letra, norm, nota, ops,
                   puntos_abiertas, rango, redondeo)

SENSIBLE = r"\b(embaraz\w+|estado civil|solter[oa]s?|casad[oa]s?|religi[oó]n|iglesia|partido pol[ií]tico|orientaci[oó]n sexual|discapacidad|enfermedad\w*|tus hijos|tienes hijos|tu edad|qu[eé] edad)\b"

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
       ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Mod: operator.mod}


def calcular(expr):
    def ev(n):
        if isinstance(n, ast.Expression): return ev(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float): return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in OPS: return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in OPS: return OPS[type(n.op)](ev(n.operand))
        raise ValueError("solo números y + - * / %")
    return ev(ast.parse(str(expr), mode="eval"))


def numeros(t):
    """Números del texto; acepta 1,234.50 y 1.234,50. Las lecturas ambiguas se devuelven todas."""
    out = set()
    for m in re.findall(r"-?\d[\d.,]*", t):
        m = m.rstrip(".,")
        for v in (m.replace(",", ""), m.replace(".", "").replace(",", ".")):
            try: out.add(float(v))
            except ValueError: pass
    return out


# ---------- validar ----------
def segundos(q):
    palabras = len(re.findall(r"\w+", q.get("text", "") + " " + " ".join(str(o.get("text", "")) for o in ops(q))))
    pensar = {1: 15, 2: 35, 3: 60}.get(q.get("dificultad"), 35)
    if abierta(q): pensar = 240
    if "disc_dimension" in q: pensar = 5
    if q.get("verificacion"): pensar += 30
    return palabras / 180 * 60 + pensar


def revisar(t):
    E, A = [], []
    qs, tipo = t.get("questions") or [], t.get("scoring_type")
    if not str(t.get("title", "")).strip(): E.append("Falta el título")
    if tipo not in ("classic", "disc"): E.append('scoring_type debe ser "classic" o "disc"')
    if not qs: E.append("No hay preguntas")
    d = t.get("duration")
    if type(d) is not int or d < 1: E.append("duration debe ser un número entero de minutos")
    if not t.get("necesidad"): A.append("Falta `necesidad`: qué decisión apoya el test")

    plan = {p.get("competencia"): p.get("preguntas") for p in t.get("plan", [])}
    if not plan and tipo == "classic": A.append("Falta `plan` con las competencias")
    vistos, inusual = {}, []
    for n, q in enumerate(qs, 1):
        P, txt = f"Pregunta {n}", str(q.get("text", "")).strip()
        if not txt: E.append(f"{P}: falta el enunciado (text)")
        k = norm(str(q.get("texto", "")) + txt) if txt else ""
        if k and k in vistos: E.append(f"{P}: repite la pregunta {vistos[k]}")
        vistos.setdefault(k, n)
        todo = str(q.get("texto", "")) + " " + txt + " " + " ".join(str(o.get("text", "")) for o in ops(q))
        m = re.search(SENSIBLE, todo, re.I)
        if m: A.append(f'{P}: menciona "{m.group(0)}"; comprueba que no indague un dato personal protegido')
        if tipo == "classic":
            if plan and q.get("competencia") not in plan: E.append(f"{P}: competencia fuera del plan: {q.get('competencia')}")
            if not str(q.get("explicacion", "")).strip(): E.append(f"{P}: falta la explicación de la clave")
            elif re.search(r"\b(opci[oó]n|letra|respuesta)\s+[A-F]\b", q["explicacion"]): A.append(f"{P}: la explicación menciona una letra y las opciones pueden cambiar de orden")
            if q.get("dificultad") not in (1, 2, 3): A.append(f"{P}: dificultad debe ser 1, 2 o 3")
        if abierta(q):
            if tipo == "disc": E.append(f"{P}: DISC no admite respuesta abierta")
            elif not q.get("criterios"): E.append(f"{P}: faltan los `criterios` de corrección")
            continue
        O = ops(q); textos = [norm(o.get("text", "")) for o in O]
        if len(O) < 2: E.append(f"{P}: necesita al menos 2 opciones"); continue
        if any(not str(o.get("text", "")).strip() for o in O): E.append(f"{P}: hay una opción sin texto")
        if len({str(o.get('text', '')).strip().lower() for o in O}) < len(O): E.append(f"{P}: hay opciones repetidas")
        if tipo == "disc":
            if q.get("type") == "multiple_answer": E.append(f"{P}: DISC no admite varias respuestas")
            if q.get("disc_dimension") not in ("D", "I", "S", "C"): E.append(f"{P}: disc_dimension debe ser D, I, S o C")
            pesos = [o.get("peso") for o in O]
            if any(type(p) not in (int, float) for p in pesos): E.append(f"{P}: cada opción necesita un peso numérico")
            elif min(pesos) < 1 or max(pesos) > 5: E.append(f"{P}: los pesos van de 1 a 5")
            elif len(set(pesos)) == 1: E.append(f"{P}: todos los pesos son iguales y no mide nada")
            continue
        if any(type(o.get("is_correct")) is not bool for o in O): E.append(f"{P}: cada opción necesita is_correct true o false")
        c = claves(q)
        if q.get("type") == "multiple_answer":
            if len(c) < 2: E.append(f"{P}: con varias respuestas hacen falta al menos 2 correctas")
            if len(c) == len(O): E.append(f"{P}: todas las opciones son correctas")
        elif q.get("type") not in (None, "multiple"): E.append(f'{P}: tipo no admitido "{q["type"]}"')
        elif len(c) != 1: E.append(f"{P}: debe tener exactamente 1 correcta (tiene {len(c)})")
        if len(O) < 4: inusual.append(n)
        if any(re.search(r"(todas|ninguna) (de )?(las|los) anteriores", x) for x in textos): A.append(f'{P}: evita "todas/ninguna de las anteriores"')
        if re.search(r"(cu[aá]l(es)?|qu[eé] (opci[oó]n|acci[oó]n))\b[^.?]{0,25}\b(no|excepto|incorrect[ao])\b[^.?]*\?", txt, re.I) and not re.search(r"\b(NO|EXCEPTO|INCORRECT[AO])\b", txt): A.append(f"{P}: si la pregunta es negativa, resalta la negación en mayúsculas")
        absol = [bool(re.search(r"\b(siempre|nunca|jamas|cualquier)\b", x)) for x in textos]
        if sum(absol) and not any(absol[i] for i in c): A.append(f"{P}: solo las incorrectas usan absolutos (siempre, nunca...)")
        if len(c) == 1:
            L = [len(str(o.get("text", ""))) for o in O]; otras = [x for i, x in enumerate(L) if i != c[0]]
            if L[c[0]] > 25 and L[c[0]] > 1.4 * max(otras): A.append(f"{P}: la correcta es mucho más larga que las demás")
        v = q.get("verificacion")
        if v:
            try:
                r = calcular(v)
                ok = [i for i, o in enumerate(O) if any(abs(x - r) < 0.006 for x in numeros(str(o.get("text", ""))))]
                if not set(c) & set(ok): E.append(f"{P}: el cálculo da {r:g} y no está en la opción correcta")
                elif set(ok) - set(c): A.append(f"{P}: el resultado {r:g} también aparece en una incorrecta")
            except (ValueError, SyntaxError, ZeroDivisionError) as e: E.append(f"{P}: verificacion no se puede calcular ({e})")

    if tipo == "classic":
        cuenta = collections.Counter(q.get("competencia") for q in qs)
        for c, n in plan.items():
            if n != cuenta[c]: E.append(f'Plan: "{c}" pide {n} preguntas y hay {cuenta[c]}')
            if cuenta[c] < 3: A.append(f'"{c}" tiene {cuenta[c]} preguntas: no permite conclusiones por separado')
        cerr = [q for q in qs if not abierta(q)]
        if inusual: A.append(f"Menos de 4 opciones, más fácil acertar al azar: preguntas {', '.join(map(str, inusual))}")
        uni = [q for q in cerr if len(claves(q)) == 1 and len(ops(q)) > 1]
        if len(uni) >= 8:
            pos = collections.Counter(claves(q)[0] for q in uni); p, m = pos.most_common(1)[0]
            if m / len(uni) > .4: A.append(f"La clave está en la posición {chr(65 + p)} en {m} de {len(uni)}; usa `barajar`")
            racha = mx = 1
            for a, b in zip(uni, uni[1:]):
                racha = racha + 1 if claves(a) == claves(b) else 1; mx = max(mx, racha)
            if mx >= 4: A.append(f"Hay {mx} claves seguidas en la misma posición; usa `barajar`")
            larga = sum(len(ops(q)[claves(q)[0]]["text"]) > max(len(o["text"]) for i, o in enumerate(ops(q)) if i != claves(q)[0]) for q in uni if all(o.get("text") for o in ops(q)))
            if larga / len(uni) > .4: A.append(f"La correcta es la opción más larga en {larga} de {len(uni)}: es una pista")
    elif tipo == "disc":
        c = collections.Counter(q.get("disc_dimension") for q in qs)
        if len({c[x] for x in "DISC"}) > 1: E.append(f"DISC: cantidades distintas por dimensión {dict(c)}; no serían comparables")
        if any(c[x] < 6 for x in "DISC"): A.append("DISC: con menos de 6 preguntas por dimensión el perfil es muy inestable")
        for x in "DISC":
            g = [q for q in qs if q.get("disc_dimension") == x and len(ops(q)) > 1 and all(type(o.get("peso")) in (int, float) for o in ops(q))]
            if g and len({ops(q)[0]["peso"] > ops(q)[-1]["peso"] for q in g}) == 1: A.append(f"DISC {x}: todas van en el mismo sentido; invierte algunas")
    if qs and type(d) is int and d > 0:
        est = (sum(map(segundos, qs)) + sum(len(x.split()) for x in {q.get("texto", "") for q in qs}) / 3) / 60
        if d < est * .8: A.append(f"Tiempo justo: {d} min para unos {est:.0f} estimados")
        if d > est * 2.5: A.append(f"Tiempo amplio: {d} min para unos {est:.0f} estimados; facilita buscar las respuestas")
    return E, A


# ---------- simular ----------
def p_azar(qs, corte, extra=0):
    """Probabilidad exacta de llegar al corte contestando al azar."""
    dist = [1.0]
    for q in qs:
        k = len(ops(q)); p = 1 / (2 ** k - 1) if q.get("type") == "multiple_answer" else 1 / k
        nueva = [0.0] * (len(dist) + 1)
        for i, x in enumerate(dist): nueva[i] += x * (1 - p); nueva[i + 1] += x * p
        dist = nueva
    N = len(qs) + extra
    return sum(x for i, x in enumerate(dist) if redondeo(i / N * 100) >= corte), sum(i * x for i, x in enumerate(dist)) / N * 100


def simular(t):
    qs = t["questions"]
    if t["scoring_type"] == "disc":
        print("Perfil simulado               D   I   S   C")
        ext = lambda q, f: f(range(len(ops(q))), key=lambda i: ops(q)[i]["peso"]); mal = False
        for x in "DISC":
            r = disc(qs, {i: ext(q, max if q["disc_dimension"] == x else min) for i, q in enumerate(qs)})
            print(f"  Alto solo en {x:<14}", *(f"{r[k]:>3}" for k in "DISC")); mal |= max(r, key=r.get) != x
        for nom, f in (("Siempre la primera", lambda q: 0), ("Siempre la última", lambda q: len(ops(q)) - 1)):
            r = disc(qs, {i: f(q) for i, q in enumerate(qs)}); print(f"  {nom:<27}", *(f"{r[k]:>3}" for k in "DISC"))
        print("Resultado:", "FALLA: un perfil extremo no destaca" if mal else "cada dimensión se distingue")
        return 1 if mal else 0
    cerr = [q for q in qs if not abierta(q)]
    if not cerr: print("Solo hay respuestas abiertas: se califican con los criterios y no se pueden simular."); return 0
    corte = t.get("corte", 70); extra = puntos_abiertas(qs); p, media = p_azar(cerr, corte, extra); fallos = []
    if extra: print(f"Las abiertas suman {extra} puntos; aquí cuentan 0, salvo en \"Todo correcto\"")
    print(f"Corte sugerido: {corte}%\n  Al azar: media {media:.0f}%, probabilidad de pasar {p:.2%}")
    if p > .05: fallos.append("el azar pasa más del 5% de las veces")
    def fila(nom, f, trampa=False):
        n, N, _ = nota(cerr, {i: f(q) for i, q in enumerate(cerr)}); n += extra if nom == "Todo correcto" else 0; N += extra; pc = redondeo(n / N * 100); print(f"  {nom}: {n}/{N} = {pc}%{'  PASA' if pc >= corte else ''}")
        if trampa and pc >= corte: fallos.append(f'"{nom}" supera el corte')
        return pc
    clave = lambda q: claves(q) if q.get("type") == "multiple_answer" else claves(q)[0]
    if fila("Todo correcto", clave) != 100: fallos.append("la clave no llega al 100%")
    for k in range(max(len(ops(q)) for q in cerr)): fila(f"Siempre {chr(65 + k)}", lambda q: k if k < len(ops(q)) else None, True)
    fila("Siempre la más larga", lambda q: max(range(len(ops(q))), key=lambda i: len(ops(q)[i]["text"])), True)
    for c in dict.fromkeys(q.get("competencia") for q in cerr):
        fila(f'Domina solo "{c}"', lambda q: clave(q) if q.get("competencia") == c else None, len({q.get("competencia") for q in cerr}) > 1)
    fila("Domina solo lo básico (dificultad 1)", lambda q: clave(q) if q.get("dificultad") == 1 else None)
    print("Resultado:", "FALLA: " + "; ".join(fallos) if fallos else "quien no sabe no supera el corte")
    return 1 if fallos else 0


def informe(E, A):
    for x in E: print("ERROR ", x)
    for x in A: print("AVISO ", x)
    print(f"{len(E)} errores, {len(A)} avisos")


def ciego(t, dir_):
    qs = t["questions"]
    L = [f"# {t['title']}", "", t.get("description", ""), "", f"Tiempo: {t['duration']} min. Responde con letras. Anota dónde dudaste.", ""]
    for tx, g in bloques(qs):
        if tx: L += [f"Texto para {rango(g)}:", "", "> " + tx, ""]
        for n, q in g:
            L += [f"## {n}", "", q["text"], ""]
            if q.get("type") == "multiple_answer": L += ["(Marca todas las correctas)", ""]
            L += [f"- {letra(i)}) {o['text']}" for i, o in enumerate(ops(q))] + [""]
    (dir_ / "ciego.md").write_text("\n".join(L), encoding="utf-8"); print(dir_ / "ciego.md")
    return 0


def calificar(t, ruta):
    """Devuelve la cantidad de discrepancias con la clave."""
    qs = t["questions"]
    num = lambda x: ord(x.strip().upper()) - 65 if isinstance(x, str) and len(x.strip()) == 1 else sys.exit(f"respuesta no válida: {x!r}; usa letras")
    r = {}
    for k, v in cargar(ruta).items():
        i = int(k) - 1
        r[i] = v if v in (None, "") or (i < len(qs) and abierta(qs[i])) else [num(x) for x in v] if isinstance(v, list) else num(v)
    for i, v in r.items():
        if not 0 <= i < len(qs): sys.exit(f"no existe la pregunta {i + 1}")
        if not abierta(qs[i]) and v not in (None, "") and any(not 0 <= int(x) < len(ops(qs[i])) for x in (v if isinstance(v, list) else [v])): sys.exit(f"pregunta {i + 1}: opción fuera de rango")
    if t["scoring_type"] == "disc": print(disc(qs, r)); return 0
    res = nota(qs, r); print("Solo abiertas: revísalas contra sus criterios." if res is None else f"Nota: {res[0]}/{res[1]} = {res[2]}%")
    g = collections.defaultdict(list)
    for i, q in enumerate(qs):
        if abierta(q): continue
        ok = acierta(q, r.get(i)); g[q.get("competencia")].append(ok)
        if not ok: print(f"DISCREPANCIA {i + 1}: respondió {', '.join(map(letra, r[i] if isinstance(r[i], list) else [r[i]])) if r.get(i) not in (None, '') else 'nada'}, clave {', '.join(map(letra, claves(q)))} | {q['text'][:90]}")
    for c, v in g.items(): print(f"  {c}: {sum(v)}/{len(v)}")
    return sum(not acierta(q, r.get(i)) for i, q in enumerate(qs) if not abierta(q))


# ---------- documentos terminados ----------
def leer_doc(p):
    if p.suffix.lower() == ".docx":
        from docx import Document
        d = Document(p); partes = [x.text for x in d.paragraphs]
        for tb in d.tables: partes += [c.text for f in tb.rows for c in f.cells]
        cp = d.core_properties; partes += [cp.title or "", cp.comments or "", cp.keywords or "", cp.subject or ""]
        return " ".join(partes)
    try:
        from pypdf import PdfReader
        r = PdfReader(p); return " ".join([x.extract_text() or "" for x in r.pages] + [str(v) for v in (r.metadata or {}).values()])
    except ImportError: sys.exit("Para revisar PDF instala pypdf")


def documentos(t, carpeta):
    comp = lambda s: re.sub(r"\W+", "", norm(s))  # sin espacios: el PDF corta líneas
    fs = [p for p in sorted(Path(carpeta).glob("*")) if p.suffix.lower() in (".docx", ".pdf") and not p.name.startswith("~$")]
    base = comp(t["title"]); fs = [p for p in fs if comp(p.stem).startswith(base)]
    if not fs: print("No hay documentos de este test en", carpeta); return 1
    mal = 0; hay_clave = hay_test = False
    for p in fs:
        tx, es_clave, F = comp(leer_doc(p)), p.stem.endswith("(clave)"), []
        hay_clave |= es_clave; hay_test |= not es_clave
        for n, q in enumerate(t["questions"], 1):
            crit = q.get("criterios") or []; crit = crit if isinstance(crit, list) else [crit]
            internos = [("explicación", q.get("explicacion"))] + [("criterio", c) for c in crit]
            if es_clave:
                if t["scoring_type"] != "disc" and any(x and comp(x) not in tx for _, x in internos): F.append(f"pregunta {n}: falta la explicación o un criterio")
                if t["scoring_type"] == "classic" and any(comp(f"{letra(i)} {ops(q)[i]['text']}") not in tx for i in claves(q)): F.append(f"pregunta {n}: la clave no coincide con la fuente; vuelve a crear el documento")
            else:
                if comp(q["text"]) not in tx or any(comp((letra(i) + " " if t["scoring_type"] == "classic" else "") + o["text"]) not in tx for i, o in enumerate(ops(q))): F.append(f"pregunta {n}: incompleta o desactualizada; vuelve a crear el documento")
                if q.get("texto") and comp(q["texto"]) not in tx: F.append(f"pregunta {n}: falta el texto de lectura")
                F += [f"pregunta {n}: REVELA {k}" for k, x in internos if x and comp(x) in tx]
        if not es_clave and "soloparaquienevalua" in tx: F.append("contiene texto de la clave")
        print(("FALLA " if F else "bien  ") + p.name); [print("   -", x) for x in F]; mal += len(F)
    if not (hay_clave and hay_test): print("Falta", "la clave" if hay_test else "el test del candidato"); mal += 1
    return 1 if mal else 0


# ---------- resultados reales ----------
def correlacion(a, b):
    if len(a) < 3 or len(set(a)) < 2 or len(set(b)) < 2: return None
    return statistics.correlation(a, b)


def resultados(t, ruta):
    """CSV: una fila por persona y columnas 1, 2, 3... con letras (AC si son varias). `desempeno` es opcional."""
    if t["scoring_type"] == "disc": sys.exit("Este análisis es para tests con respuestas correctas")
    crudo = Path(ruta).read_text(encoding="utf-8-sig"); cab = crudo.splitlines()[0]
    filas = list(csv.DictReader(io.StringIO(crudo), delimiter=";" if cab.count(";") > cab.count(",") else ","))
    qs = [(i, q) for i, q in enumerate(t["questions"], 1) if not abierta(q)]
    falta = [str(i) for i, _ in qs if str(i) not in (filas[0] if filas else {})]
    if not filas or falta: sys.exit("CSV vacío" if not filas else f"Faltan columnas: {', '.join(falta)}")
    sel = lambda f, i: [ord(c) - 65 for c in re.sub(r"[^A-Z]", "", (f[str(i)] or "").upper())]
    M = [[int(acierta(q, sel(f, i))) for i, q in qs] for f in filas]; tot = [sum(m) for m in M]; N, K = len(M), len(qs)
    print(f"{N} personas, {K} preguntas. Media {statistics.mean(tot) / K:.0%}, desde {min(tot)} hasta {max(tot)} aciertos.")
    if N < 30: print(f"Con {N} personas esto es solo orientativo: revisa las preguntas señaladas, no las elimines por este dato.")
    corte = t.get("corte", 70); ab = puntos_abiertas(t["questions"])
    if not ab: print(f"Pasan el corte de {corte}%: {sum(redondeo(x / K * 100) >= corte for x in tot)} de {N}")
    print("N.º  Aciertan  Distingue  Observación")
    for j, (i, q) in enumerate(qs):
        col = [m[j] for m in M]; p = sum(col) / N; r = correlacion(col, [x - c for x, c in zip(tot, col)]); obs = []
        if r is not None and r < 0: obs.append("la fallan quienes mejor salen: revisa la clave")
        elif r is not None and r < .15: obs.append("casi no distingue")
        if p > .9: obs.append("demasiado fácil")
        if p < .2: obs.append("demasiado difícil o clave dudosa")
        cu = collections.Counter(x for f in filas for x in sel(f, i))
        nadie = [letra(k) for k in range(len(ops(q))) if not cu[k] and k not in claves(q)]
        if nadie and N >= 20: obs.append("nadie elige " + ", ".join(nadie))
        top = max((k for k in range(len(ops(q))) if k not in claves(q)), key=lambda k: cu[k], default=None)
        if top is not None and cu[top] > max(cu[k] for k in claves(q)): obs.append(f"más gente elige {letra(top)} que la clave")
        print(f"{i:>3}  {p:>7.0%}  {'   s/d' if r is None else f'{r:>6.2f}'}     {'; '.join(obs) or 'bien'}")
    v = statistics.pvariance(tot)
    if N >= 30 and K > 1 and v:
        kr = K / (K - 1) * (1 - sum((p := sum(m[j] for m in M) / N) * (1 - p) for j in range(K)) / v)
        print(f"Consistencia (KR-20): {kr:.2f}" + ("  baja: no decidas solo con esta nota" if kr < .7 else ""))
    if "desempeno" in filas[0]:
        par = [(x, float(f["desempeno"].replace(",", "."))) for x, f in zip(tot, filas) if (f["desempeno"] or "").strip()]
        r = correlacion([a for a, _ in par], [b for _, b in par])
        if r is not None: print(f"Relación entre nota y desempeño: {r:.2f} con {len(par)} personas" + (" (pocas para concluir)" if len(par) < 30 else ""))
    return 0


def todo(t, respuestas, carpeta):
    def correr(f, *a):
        b = io.StringIO()
        with contextlib.redirect_stdout(b): r = f(*a)
        return r, b.getvalue().strip()
    E, A = revisar(t); est = []
    informe(E, A); est.append(("Estructura y pistas", "FALLA" if E else f"PASA con {len(A)} avisos por justificar" if A else "PASA"))
    if E: print("\nCorrige los errores para seguir con las demás pruebas."); return 1
    r, tx = correr(simular, t); est.append(("Simulación", "FALLA" if r else "PASA")); print("\n" + tx)
    if respuestas:
        r, tx = correr(calificar, t, respuestas); print("\n" + tx)
        est.append(("Resolución a ciegas", "HECHA" if t["scoring_type"] == "disc" else f"{r} DISCREPANCIAS por investigar" if r else "PASA"))
    else: est.append(("Resolución a ciegas", "PENDIENTE"))
    if carpeta: r, tx = correr(documentos, t, carpeta); est.append(("Documentos", "FALLA" if r else "PASA")); print("\n" + tx)
    else: est.append(("Documentos", "PENDIENTE"))
    print("\nRESUMEN"); [print(f"  {a:<22}{b}") for a, b in est]
    listo = all(b.startswith(("PASA", "HECHA")) for _, b in est); print("Listo para entregar." if listo else "Todavía NO está listo.")
    return 0 if listo else 1


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accion", choices=["estructura", "ciego", "calificar", "simular", "documentos", "resultados", "todo"])
    ap.add_argument("fuente"); ap.add_argument("archivo", nargs="?"); ap.add_argument("--respuestas"); ap.add_argument("--carpeta")
    a = ap.parse_args(); t = cargar(a.fuente); E, A = revisar(t)
    if a.accion == "todo": return todo(t, a.respuestas, a.carpeta)
    if a.accion == "estructura": informe(E, A); return 1 if E else 0
    if E: informe(E, []); print("Corrige los errores antes de continuar."); return 1
    if a.accion == "ciego": return ciego(t, Path(a.fuente).resolve().parent)
    if a.accion == "simular": return simular(t)
    if not a.archivo: ap.error("falta el archivo o la carpeta")
    if a.accion == "calificar": return 1 if calificar(t, a.archivo) else 0
    return {"documentos": documentos, "resultados": resultados}[a.accion](t, a.archivo)


if __name__ == "__main__": sys.exit(main())
