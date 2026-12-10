# Taxonomy Prediction Analysis · Section 3.5

This repository contains the code and data for Section 3.5 of Miquel Canal Esteve’s thesis, *Adaptación Semántica de Modelos de Lenguaje con Datos Seleccionados Mediante Métricas Ontológicas* (*Semantic Adaptation of Language Models with Data Selected Using Ontology Metrics*).

The analysis uses predictions from LLaMA 3.2–3B and Gemma 3–4B after one epoch of continual pretraining (CPT) on the top 10% subset, followed by supervised fine-tuning. The predictions and gold-standard references for MatOnto and OBI are in `data/`. These inputs come from [taxonomy-prediction-combination](https://github.com/gplsi/taxonomy-prediction-combination/tree/9e71f6233757e43213aa34caee60502a060cd50f).

## Run the analysis

Run the following command from the repository root with Python 3.10 or later. The code uses only the Python standard library.

```bash
python -m src
```

The command writes `resultados/MatOnto.json` and `resultados/OBI.json`. Both files contain the following fields.

| Field | Analysis |
| --- | --- |
| `parents_per_child` | Distribution of the number of distinct parents per child in the gold standard. |
| `original_overlap`, `shared_ranks` | Parent–child pairs predicted by one or both models, their correctness, and the rank of each shared candidate in both lists. |
| `individual` | Correct predictions unique to each model and their lexical overlap, shortest paths to indirect ancestors among false positives, the effect of transitive filtering on the number of parents, and performance when keeping only the highest-scoring parent. |
| `best_parent_overlap`, `best_parent_jaccard` | Overlap and Jaccard similarity after keeping only the highest-scoring parent per child in each model. |
| `metrics` | Precision, recall, and F1 for each model’s predictions, their union, and their intersection, before and after transitive filtering. |
| `second_parent` | Results of adding a second parent, with and without requiring support from the primary model. Each model serves as the primary model in turn. The output lists the added pairs and indicates whether each appears in the gold standard. |

## Evaluation

True positives are counted as unique parent–child pairs. The recall denominator includes every gold-standard record, including duplicates. The transitive filter processes edges in case-sensitive lexicographic order, first by child label and then by parent label.

With this ordering, filtered Gemma predictions on MatOnto yield a precision of 0.562 and an F1 score of 0.587. The manuscript’s revision note reports a precision of 0.559 and an F1 score of 0.586 for case-insensitive ordering.
