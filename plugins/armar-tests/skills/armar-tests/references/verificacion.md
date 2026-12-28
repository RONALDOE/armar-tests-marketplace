# Verificar un test

`V` abrevia `python <skill>/scripts/verificar.py`. `V todo` reúne las cuatro pruebas previas a la entrega y termina con código 0 solo si ninguna falla ni queda pendiente.

| Prueba | Pregunta que responde | Comando |
|---|---|---|
| Estructura | ¿Está bien armado y sin pistas? | `V estructura fuente.json` |
| A ciegas | ¿Alguien que sabe llega a la misma respuesta? | `V ciego`, resolver, `V calificar` |
| Simulación | ¿Puede pasar alguien que no sabe? | `V simular fuente.json` |
| Documentos | ¿El archivo final está completo, al día y sin claves? | `V documentos fuente.json <carpeta>` |
| Resultados | ¿Funcionó con personas reales? | `V resultados fuente.json respuestas.csv` |

## Qué hacer con cada hallazgo

- **La correcta es la más larga:** recorta la correcta o da el mismo detalle a las demás. No alargues con relleno.
- **Clave repetida en una posición:** `barajar.py`. Después vuelve a crear los documentos.
- **El cálculo no coincide:** rehaz la cuenta a mano. Puede estar mal la expresión, la opción o el enunciado.
- **Absolutos solo en las incorrectas, "todas las anteriores":** redacta otra opción.
- **Dato protegido:** quita la pregunta, salvo que la palabra aparezca por otro motivo legítimo.
- **Tiempo justo o amplio:** es una estimación de lectura y resolución. Confírmalo con quien haga el test a ciegas.

## Resolver a ciegas

Quien resuelve recibe solo `ciego.md`. Pídele la respuesta, la duda y el tiempo:

> Resuelve este test como lo haría una persona competente en el puesto. En cada pregunta elige una respuesta, di cuál fue tu segunda opción y si dudaste. Señala lo ambiguo, lo que exige datos que no están y lo que se adivina por la redacción. No busques las claves.

| Resultado | Lectura |
|---|---|
| Coincide y sin duda | Bien |
| Coincide, pero dudó | Aclara el enunciado o separa mejor las dos opciones |
| No coincide y su argumento es bueno | La pregunta es ambigua o la clave está mal: reescríbela |
| No coincide por un error suyo | Se queda; ese error puede ser un buen distractor |

En las situacionales, la clave la confirma alguien que conozca el puesto. Un buen argumento no basta si la empresa trabaja de otra manera.

## Resultados reales

CSV con una fila por persona, columnas `1`, `2`, `3`... con letras (`AC` si marcó varias) y, si existe, `desempeno` con un número. No incluyas nombres: no hacen falta.

- **Aciertan:** proporción que responde bien. Entre 30% y 85% suele dar información.
- **Distingue:** relación entre acertar esa pregunta y el resto de la nota. Desde 0.20 es útil; negativa casi siempre indica una clave equivocada.
- **KR-20:** consistencia del conjunto, solo con 30 personas o más. Si el test mezcla competencias distintas, es normal que baje.
- **Desempeño:** la única evidencia de que el test sirve para decidir. Si solo hay datos de los contratados, la relación sale más baja de lo real.

Con menos de 30 personas, úsalo para saber qué revisar, no para concluir.
