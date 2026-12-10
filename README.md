# Análisis de predicciones taxonómicas · Sección 3.5

Código y datos de la sección 3.5 de la tesis de Miquel Canal Esteve, *Adaptación Semántica de Modelos de Lenguaje con Datos Seleccionados Mediante Métricas Ontológicas*. El análisis parte de las predicciones de LLaMA 3.2–3B y Gemma 3–4B con CPT Top 10 %, época 1, y ajuste supervisado. Las predicciones y la referencia de MatOnto y OBI están en `data/`. Las entradas proceden de [taxonomy-prediction-combination](https://github.com/gplsi/taxonomy-prediction-combination/tree/9e71f6233757e43213aa34caee60502a060cd50f).

Desde la raíz, con Python 3.10 o posterior y sin dependencias externas:

```bash
python -m src
```

El comando escribe `resultados/MatOnto.json` y `resultados/OBI.json` con los siguientes análisis.

| Campo | Qué reproduce |
| --- | --- |
| `parents_per_child` | Distribución de padres distintos para todos los hijos del *gold*. |
| `original_overlap`, `shared_ranks` | Pares exclusivos y compartidos, aciertos y posición de los candidatos compartidos. |
| `individual` | Aciertos exclusivos y coincidencias léxicas, caminos mínimos a ancestros indirectos, efecto del filtro sobre el número de padres y resultado del mejor padre. |
| `best_parent_overlap`, `best_parent_jaccard` | Acuerdo tras conservar el candidato mejor puntuado. |
| `metrics` | Precisión, recuperación y F1 de las salidas individuales, la unión y la intersección, antes y después del filtro. |
| `second_parent` | Segundo padre con y sin respaldo para cada modelo principal, con las relaciones añadidas y su validez. |

La evaluación cuenta los verdaderos positivos como pares únicos y conserva el número de registros del *gold* como denominador de recuperación. El filtro ordena lexicográficamente por hijo y padre, distinguiendo mayúsculas. Con este orden, Gemma filtrado en MatOnto da P = 0,562 y F1 = 0,587. La nota de revisión del manuscrito atribuye P = 0,559 y F1 = 0,586 al orden sin distinguir mayúsculas.
