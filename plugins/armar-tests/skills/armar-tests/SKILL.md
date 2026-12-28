---
name: armar-tests
description: Diseña, construye y prueba tests de evaluación para candidatos o empleados, desde entender la necesidad hasta entregar un test verificado en Word o PDF con su clave de corrección (conocimientos, situacional, numérico, verbal, lógico, técnico, idiomas, respuesta abierta o DISC). Úsala siempre que alguien pida armar, crear, generar, mejorar, revisar o validar un test, prueba, examen, cuestionario, evaluación psicométrica o banco de preguntas para un puesto, aunque solo diga "necesito evaluar a unos vendedores", "hazme una prueba para recepcionistas" o "este test sale muy fácil". No es para pruebas de software (unit tests, QA, e2e).
---

# Armar tests

Un test sirve si ayuda a tomar una decisión concreta sobre una persona. Generar preguntas es la parte fácil. Lo que suele fallar es medir algo que el puesto no necesita, marcar mal una clave o dejar pistas que permiten acertar sin saber. Por eso el trabajo tiene tres partes: entender, construir y **probar**. No entregues un test que no haya pasado por la tercera.

## Carpetas

| Script | Para qué |
|---|---|
| `scripts/verificar.py` (`V`) | Todas las pruebas del test, antes y después de aplicarlo |
| `scripts/barajar.py` | Repartir las respuestas correctas entre A, B, C y D |
| `scripts/documento.py` | Crear el test y la clave en Word o PDF |

| Referencia | Léela al |
|---|---|
| [references/tipos.md](references/tipos.md) | Elegir formatos, cantidad de preguntas y tiempo |
| [references/formato.md](references/formato.md) | Escribir `fuente.json` |
| [references/redaccion.md](references/redaccion.md) | Redactar preguntas y distractores |
| [references/verificacion.md](references/verificacion.md) | Probar, investigar un hallazgo o analizar resultados reales |
| [references/interpretacion.md](references/interpretacion.md) | Fijar el corte o explicar qué significa una nota |

Los scripts están probados con Python 3.12. Word requiere `python-docx`; crear PDF, además, LibreOffice; revisar PDF, `pypdf`.

## 1. Entender la necesidad

Saca todo lo que puedas de lo que ya hay: la conversación, la vacante, la descripción del puesto, un test anterior. Necesitas saber:

| Dato | Por qué importa |
|---|---|
| Decisión que se tomará | Filtrar a muchos, elegir entre finalistas y diagnosticar para capacitar piden tests distintos |
| Puesto y nivel | Define contenido, vocabulario y dificultad |
| Qué hace bien quien rinde y en qué falla quien no | De aquí salen las competencias; es el dato más valioso |
| Condiciones | Tiempo, idioma, con o sin supervisión, calculadora |
| Formato de entrega | Word (editable) o PDF (listo para imprimir). Si no lo dicen, entrega Word |

Pregunta solo lo que cambie el test y no puedas deducir, en una única ronda de hasta 3 preguntas, cada una con tu propuesta por defecto. Si te dieron bastante, o piden que avances, asume y deja escritos los supuestos.

Después devuelve la necesidad en dos o tres frases: "Entiendo que hay que decidir X entre personas Y, y que lo que separa a quien rinde es Z".

**Di cuándo un test no es la herramienta.** La puntualidad pasada se ve en referencias; hablar inglés, en una conversación; cocinar, cocinando. Mide lo que sí se puede medir y recomienda otra vía para el resto.

## 2. Diseñar el plan

Lee [references/tipos.md](references/tipos.md) y elige de 2 a 5 competencias observables. "Actitud" no se puede medir; "elegir la respuesta adecuada ante un huésped molesto", sí. Para cada una define cuántas preguntas lleva, con qué formato y qué demuestra acertarlas. Con menos de 3 preguntas por competencia no saques conclusiones de esa competencia por separado.

| Hay que saber si... | Formato |
|---|---|
| Conoce algo o lo aplica | Opción única con un caso |
| Decide bien en situaciones del puesto | Juicio situacional: escena y 4 acciones plausibles |
| Razona con números, textos o patrones | Opción única con datos incluidos en el enunciado |
| Redacta o argumenta | Respuesta abierta con criterios de corrección |
| Qué estilo de comportamiento prefiere | DISC, solo para orientar la conversación |

Cada pregunta cerrada vale 1 punto, así que el peso de una competencia es su número de preguntas. Las abiertas pueden valer más con `puntos`. Un DISC necesita la misma cantidad por dimensión, mejor unas 10.

Muestra el plan en una tabla corta. Si el encargo es grande o ambiguo, espera el visto bueno; si es claro, sigue.

## 3. Construir

Lee [references/redaccion.md](references/redaccion.md) y [references/formato.md](references/formato.md), y escribe `fuente.json` en una carpeta temporal: es tu material de trabajo, no lo que se entrega. Guarda lo que el candidato nunca debe ver: competencia, dificultad, explicación y verificación.

- Cada pregunta lleva `explicacion`: por qué la clave es correcta y por qué la mejor alternativa no lo es. Si no puedes escribirla, la pregunta es ambigua.
- Completa `necesidad`, `supuestos` y `limites`: aparecen en la clave.
- Si hay un cálculo, agrega `verificacion` con la expresión. El motor la recalcula y comprueba que el resultado esté en la opción correcta, porque los errores de aritmética en la clave son fáciles de pasar por alto.
- Si un dato depende de una política de la empresa, de una ley o de un precio, inclúyelo en el enunciado o confírmalo. No lo inventes.
- Redacta contenido original. Las guías y los tests comerciales sirven para entender qué se mide, no para copiar preguntas.

Luego equilibra la posición de las claves; al redactar casi siempre se repite la misma letra:

```
python scripts/barajar.py fuente.json
```

## 4. Verificar

Lee [references/verificacion.md](references/verificacion.md). Cada prueba detecta fallos que las otras no ven:

1. **Estructura y pistas:** `V estructura fuente.json`. Corrige los errores; cada aviso se corrige o se justifica al entregar.
2. **Resolución a ciegas:** `V ciego fuente.json` crea `ciego.md`, sin claves. Se resuelve en `respuestas.json` y se compara con `V calificar fuente.json respuestas.json`.
   - Lo ideal es que resuelva alguien que no vio la clave: una persona o, si la sesión lo permite, un subagente que reciba **solo** `ciego.md`.
   - Si lo resuelves tú, razona cada pregunta desde cero e informa que fue autorrevisión, no una prueba independiente. No copies la clave a `respuestas.json`: la prueba dejaría de significar algo.
   - Investiga cada discrepancia. Cambiar la clave sin entender la causa esconde el problema.
3. **Simulación:** `V simular fuente.json`. Si quien adivina, marca siempre la misma letra o elige la opción más larga supera el corte, el test no filtra: agrega preguntas, mejora los distractores o ajusta el corte.

Si cambias una pregunta, repite las pruebas y vuelve a crear los documentos.

## 5. Entregar

```
python scripts/documento.py fuente.json --formato word|pdf|ambos --salida <carpeta del usuario>
V todo fuente.json --respuestas respuestas.json --carpeta <carpeta del usuario>
```

El primero crea dos archivos por formato:

- **`<Título>`**: el test para el candidato, sin ninguna pista de las respuestas.
- **`<Título> (clave)`**: para quien evalúa. Trae el objetivo, cómo calificar, el corte sugerido, las respuestas explicadas y lo que el test no mide.

El segundo es la revisión final: repite todas las pruebas y comprueba que los archivos estén completos, coincidan con la fuente y no revelen claves. No digas que el test está listo si el resumen dice otra cosa.

Además, convierte las páginas a imagen y míralas: que ninguna pregunta quede partida y no sobren páginas casi vacías. Entrega solo el formato que pidieron, sin los archivos internos.

En la respuesta final di en pocas líneas qué mide el test, qué encontraron las pruebas y qué corregiste, quién lo resolvió a ciegas y qué debe confirmar la persona, sobre todo las claves que dependen de cómo trabaja su empresa. Recuérdale que la clave no se comparte con candidatos.

## Mejorar un test existente

Pasa las preguntas del Word, PDF o texto a `fuente.json`, completa competencias y explicaciones, y empieza por la sección 4: las pruebas dirán qué arreglar. Conserva las preguntas que funcionan. Si hay respuestas de personas reales, analízalas primero con `V resultados fuente.json respuestas.csv` y corrige lo que señale.

## Honestidad y trato justo

- Un test recién hecho está **revisado**, no **validado**. Validarlo exige aplicarlo a personas y comparar con su desempeño. No le atribuyas confiabilidad, percentiles ni baremos que no tienes.
- No preguntes edad, estado civil, hijos, embarazo, religión, política, salud, origen ni orientación, ni uses preguntas que los revelen. Cuida que la dificultad venga del puesto y no de un vocabulario innecesario.
- Ningún test debe ser el único motivo de descarte, y DISC no debe descartar a nadie: describe preferencias, no capacidad.
- No uses esto para diagnosticar salud mental ni para imitar un test comercial con su marca.
