#!/usr/bin/env python3
"""Crea el test y su clave en Word o PDF. Uso: documento.py fuente.json --formato word|pdf|ambos --salida carpeta"""
import argparse, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from comun import abierta, bloques, cargar, claves, letra, ops, puntos_abiertas, rango, redondeo
from verificar import informe, revisar


def nuevo_doc(pie, titulo):
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
    d = Document(); s = d.sections[0]; c = d.core_properties
    c.title, c.author, c.comments, c.language = titulo, "", "", "es-DO"
    s.page_width, s.page_height = Cm(21.59), Cm(27.94)
    s.left_margin = s.right_margin = Cm(2.3); s.top_margin = s.bottom_margin = Cm(2)
    for nom, tam in (("Normal", 11), ("Title", 20), ("Heading 1", 14), ("Heading 2", 12)):
        e = d.styles[nom]; e.font.name = "Calibri"; e.font.size = Pt(tam); e.font.color.rgb = RGBColor(0x1C, 0x24, 0x30)
        rf = e.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(rf.attrib):
            if "Theme" in a: del rf.attrib[a]
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), "Calibri")
    lang = OxmlElement("w:lang"); lang.set(qn("w:val"), "es-DO"); d.styles["Normal"].element.get_or_add_rPr().append(lang)
    d.styles["Normal"].paragraph_format.space_after = Pt(6)
    b = d.styles["Title"].element.pPr.find(qn("w:pBdr"))
    if b is not None: d.styles["Title"].element.pPr.remove(b)
    p = s.footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.add_run(pie + " · Página ")
    for tipo, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        x = OxmlElement("w:fldChar" if tipo else "w:instrText")
        if tipo: x.set(qn("w:fldCharType"), tipo)
        else: x.text = txt
        p.add_run()._r.append(x)
    for r in p.runs: r.font.size = Pt(9)
    return d


def tabla(d, cab, filas, anchos):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm
    t = d.add_table(rows=1, cols=len(cab)); t.style = "Table Grid"; t.autofit = False
    for i, c in enumerate(cab): t.rows[0].cells[i].paragraphs[0].add_run(c).bold = True
    h = OxmlElement("w:tblHeader"); h.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(h)
    for f in filas:
        for c, v in zip(t.add_row().cells, f): c.text = str(v)
    for col, a in zip(t.columns, anchos): col.width = Cm(a)
    for r in t.rows:
        x = OxmlElement("w:cantSplit"); r._tr.get_or_add_trPr().append(x)
        for c, a in zip(r.cells, anchos): c.width = Cm(a); c.paragraphs[0].paragraph_format.space_after = 0
    d.add_paragraph()
    return t


def doc_test(t):
    from docx.shared import Cm, Pt
    d = nuevo_doc(t["title"], t["title"]); qs = t["questions"]
    d.add_heading(t["title"], 0)
    d.add_paragraph("Nombre: " + "_" * 44 + "   Fecha: " + "_" * 16)
    if t.get("description"): d.add_paragraph(t["description"])
    p = d.add_paragraph(); p.add_run(f"Tiempo: {t['duration']} minutos. Preguntas: {len(qs)}.").bold = True
    escala = [o["text"] for o in ops(qs[0])]
    if t["scoring_type"] == "disc" and all([o["text"] for o in ops(q)] == escala for q in qs) and len(escala) <= 6:
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        p.add_run(" Marca una casilla por fila.")
        w = 9.4 / len(escala)
        g = tabla(d, ["Afirmación"] + escala, [[f"{n}. {q['text']}"] + ["☐"] * len(escala) for n, q in enumerate(qs, 1)], [7.5] + [w] * len(escala))
        for i, r in enumerate(g.rows):
            for c in r.cells[1:]:
                c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                for x in c.paragraphs[0].runs: x.font.size = Pt(8 if i == 0 else 12)
        return d
    if not all(map(abierta, qs)): p.add_run(" Encierra en un círculo la letra de tu respuesta.")
    for tx, g in bloques(qs):
        if tx:
            p = d.add_paragraph(); p.paragraph_format.space_before = Pt(14); p.paragraph_format.keep_with_next = True
            p.add_run(f"Lee este texto para responder {rango(g)}:").bold = True
            p = d.add_paragraph(tx); p.paragraph_format.left_indent = Cm(.8); p.paragraph_format.keep_with_next = True
        for n, q in g:
            p = d.add_paragraph(); p.paragraph_format.space_before = Pt(12); p.paragraph_format.keep_with_next = True; p.paragraph_format.keep_together = True
            p.add_run(f"{n}. {q['text']}").bold = True
            if q.get("type") == "multiple_answer": p.add_run(" (Marca todas las correctas)")
            if abierta(q) and t["scoring_type"] == "classic": p.add_run(f" ({q.get('puntos', 1)} puntos)" if q.get("puntos", 1) != 1 else " (1 punto)")
            L = [f"{letra(i)})  {o['text']}" for i, o in enumerate(ops(q))] or ["_" * 82] * q.get("lineas", 6)
            for i, x in enumerate(L):
                p = d.add_paragraph(x); f = p.paragraph_format; f.space_after = Pt(3 if ops(q) else 8); f.keep_with_next = i < len(L) - 1
                if ops(q): f.left_indent = Cm(1.4); f.first_line_indent = Cm(-.7)
    return d


def doc_clave(t):
    from docx.shared import Pt
    d = nuevo_doc("Solo para quien evalúa", "Clave: " + t["title"]); qs = t["questions"]
    d.add_heading("Clave: " + t["title"], 0)
    d.add_paragraph().add_run("Solo para quien evalúa. No lo entregues a candidatos.").bold = True
    d.add_heading("Para qué sirve", 1); d.add_paragraph(t.get("necesidad") or "Sin definir")
    for k, tit in (("supuestos", "Supuestos"), ("limites", "Qué no mide")):
        if t.get(k):
            d.add_heading(tit, 1)
            for x in t[k]: d.add_paragraph(x, style="List Bullet")
    d.add_heading("Cómo calificar", 1)
    if t["scoring_type"] == "disc":
        escala = [o["text"] for o in ops(qs[0])]; igual = all([o["text"] for o in ops(q)] == escala for q in qs)
        pat = lambda q: tuple(o["peso"] for o in ops(q))
        formas = sorted({pat(q) for q in qs}); simple = igual and len(formas) <= 2
        inv = lambda q: simple and pat(q) != formas[0]
        d.add_paragraph("Anota los puntos de la casilla marcada en cada afirmación y suma por dimensión. Compara las cuatro sumas entre sí: la más alta indica el estilo preferido. Si dos quedan muy cerca, lee ambas como un estilo combinado. No hay perfiles buenos ni malos, y el resultado no debe usarse para descartar.")
        if simple: tabla(d, ["Afirmaciones"] + escala, [[("Sin asterisco", "Con asterisco (*)")[i]] + list(f) for i, f in enumerate(formas)], [5] + [12 / len(escala)] * len(escala))
        tabla(d, ["Dimensión", "Preguntas", "Suma"], [[n, ", ".join(f"{i}{'*' if inv(q) else ''}" for i, q in enumerate(qs, 1) if q["disc_dimension"] == k), ""] for k, n in (("D", "D: Dominancia"), ("I", "I: Influencia"), ("S", "S: Estabilidad"), ("C", "C: Cumplimiento"))], [4.5, 9.5, 3])
        d.add_paragraph(f"Cada suma va de {sum(min(pat(q)) for q in qs) // 4} a {sum(max(pat(q)) for q in qs) // 4} puntos.")
        for k, x in (t.get("perfiles") or {}).items():
            d.add_heading(f"{k}: {x['nombre']}", 2)
            for tit, c in (("Puntaje alto", "alto"), ("Puntaje bajo", "bajo"), ("Para la entrevista", "pregunta")):
                p = d.add_paragraph(); p.add_run(tit + ": ").bold = True; p.add_run(x[c]); p.paragraph_format.space_after = Pt(3)
        if simple: return d
        d.add_heading("Puntos por opción", 1)
        m = max(len(ops(q)) for q in qs)
        tabla(d, ["N.º", "Dim."] + (escala if igual else [letra(i) for i in range(m)]), [[n, q["disc_dimension"]] + [o["peso"] for o in ops(q)] + [""] * (m - len(ops(q))) for n, q in enumerate(qs, 1)], [1.5, 1.5] + [2] * m)
        return d
    n = sum(not abierta(q) for q in qs); ab = puntos_abiertas(qs); tot = n + ab; corte = t.get("corte", 70)
    minimo = next(i for i in range(tot + 1) if redondeo(i / tot * 100) >= corte)
    partes = ([f"1 punto por cada respuesta correcta ({n} en total); en blanco o incorrecta vale 0."] if n else []) + ([f"Las abiertas suman hasta {ab} puntos según sus criterios."] if ab else [])
    if any(q.get("type") == "multiple_answer" for q in qs): partes.append("En las de varias respuestas hay que marcar exactamente las correctas.")
    d.add_paragraph(" ".join(partes) + f" Máximo: {tot} puntos.")
    d.add_paragraph().add_run(f"Corte sugerido: {minimo} de {tot} puntos ({corte}%).").bold = True
    d.add_paragraph("Es un punto de partida. Ajústalo cuando tengas resultados de personas cuyo desempeño conozcas.")
    nums = lambda c: ", ".join(str(i) for i, q in enumerate(qs, 1) if q.get("competencia") == c)
    if t.get("plan"): tabla(d, ["Competencia", "Preguntas", "Puntos"], [[p["competencia"], nums(p["competencia"]), ""] for p in t["plan"]], [8, 6, 3])
    if n:
        d.add_heading("Respuestas correctas", 1); cel = [(i, ", ".join(map(letra, claves(q))) if not abierta(q) else "Abierta") for i, q in enumerate(qs, 1)]
        alto = -(-len(cel) // 3); cols = [cel[i * alto:(i + 1) * alto] for i in range(3)]
        tabla(d, ["N.º", "Clave"] * 3, [[v for c in cols for v in (c[r] if r < len(c) else ("", ""))] for r in range(alto)], [1.6, 3.9] * 3)
    d.add_heading("Explicaciones", 1)
    for i, q in enumerate(qs, 1):
        p = d.add_paragraph(); p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(10); p.add_run(f"{i}. {q['text']}").bold = True
        if abierta(q):
            d.add_paragraph(f"Hasta {q.get('puntos', 1)} punto(s). Una buena respuesta:")
            for x in (q["criterios"] if isinstance(q["criterios"], list) else [q["criterios"]]): d.add_paragraph(x, style="List Bullet")
        else: d.add_paragraph("Correcta: " + "; ".join(f"{letra(k)}) {ops(q)[k]['text']}" for k in claves(q))).paragraph_format.keep_with_next = True
        d.add_paragraph(q["explicacion"])
    return d


def a_pdf(docx, destino):
    exe = shutil.which("soffice") or next((x for x in ("C:/Program Files/LibreOffice/program/soffice.exe", "/Applications/LibreOffice.app/Contents/MacOS/soffice") if Path(x).exists()), None)
    if not exe: sys.exit("Para crear PDF hace falta LibreOffice. Entrega el Word o conviértelo con otra herramienta.")
    with tempfile.TemporaryDirectory() as perfil:
        subprocess.run([exe, f"-env:UserInstallation={Path(perfil).as_uri()}", "--headless", "--convert-to", "pdf", "--outdir", str(destino), str(docx)], check=True, capture_output=True, timeout=120)
    pdf = Path(destino) / (Path(docx).stem + ".pdf")
    if not pdf.exists(): sys.exit("LibreOffice no generó el PDF")
    return pdf


def documento(t, formato, salida):
    salida = Path(salida); salida.mkdir(parents=True, exist_ok=True)
    base = re.sub(r'[\\/:*?"<>|]+', " -", t["title"]).strip(" .")
    with tempfile.TemporaryDirectory() as tmp:
        for nombre, f in ((base, doc_test), (base + " (clave)", doc_clave)):
            p = Path(salida if formato != "pdf" else tmp) / (nombre + ".docx"); f(t).save(p)
            if formato != "pdf": print(p)
            if formato != "word": print(a_pdf(p, salida))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("fuente"); ap.add_argument("--formato", choices=["word", "pdf", "ambos"], default="word"); ap.add_argument("--salida", default=".")
    a = ap.parse_args(); t = cargar(a.fuente); E, _ = revisar(t)
    if E: informe(E, []); sys.exit("Corrige los errores antes de crear el documento.")
    documento(t, a.formato, a.salida)
