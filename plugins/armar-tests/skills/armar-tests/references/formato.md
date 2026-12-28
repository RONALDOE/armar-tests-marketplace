# Formato de fuente.json

Material de trabajo; no se entrega. Modelo completo: [../ejemplo/fuente.json](../ejemplo/fuente.json).

| Campo del test | Contenido |
|---|---|
| `title`, `description` | Título e instrucciones que ve el candidato |
| `duration` | Minutos, número entero |
| `scoring_type` | `classic` (con respuestas correctas o abiertas) o `disc` |
| `corte` | Porcentaje sugerido; 70 si se omite |
| `necesidad`, `supuestos`, `limites` | Texto y dos listas; aparecen en la clave |
| `perfiles` | Solo DISC: por cada letra, `{"nombre", "alto", "bajo", "pregunta"}`; explica el resultado en la clave |
| `plan` | Lista de `{"competencia", "preguntas"}`; debe cuadrar con las preguntas |

| Campo de la pregunta | Contenido |
|---|---|
| `text` | Enunciado |
| `texto` | Lectura compartida. Repítela en cada pregunta que la use y déjalas seguidas |
| `competencia`, `dificultad` | Una del plan; 1, 2 o 3 |
| `options` | `{"text", "is_correct"}`; en DISC, `{"text", "peso"}` con peso de 1 a 5 |
| `type` | Se omite en opción única. `multiple_answer`: varias correctas. `shortanswer`: abierta |
| `explicacion` | Por qué la clave es correcta y la mejor alternativa no. No menciones letras |
| `verificacion` | Cálculo, por ejemplo `"5000*0.9*1.28"`; se comprueba contra la clave |
| `orden_fijo` | `true` si las opciones tienen un orden natural que no debe barajarse |
| `criterios`, `puntos`, `lineas` | Solo abiertas: lista de lo que se valora, puntaje y renglones |
| `disc_dimension` | D, I, S o C |

`respuestas.json`: `{"1": "C", "2": ["A", "D"], "3": "texto si es abierta"}`.
