import json
import re
from collections import Counter, defaultdict, deque
from decimal import Decimal
from operator import itemgetter
from pathlib import Path

MODELS = ("llama", "gemma")
PARTITIONS = ("Solo LLaMA", "Solo Gemma", "Ambos modelos")


def read_records(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=Decimal)


def pair(record):
    return record["parent"].strip(), record["child"].strip()


def normalize(edge):
    parent, child = edge
    return parent.lower(), child.lower()


def group_parents(pairs):
    groups = defaultdict(set)
    for parent, child in pairs:
        groups[child].add(parent)
    return groups


def rank_candidates(records):
    scores = defaultdict(dict)
    for record in records:
        parent, child = pair(record)
        score = record["score"]
        scores[child][parent] = max(score, scores[child].get(parent, score))
    return {
        child: {parent: rank for rank, (parent, _) in enumerate(
            sorted(parents.items(), key=lambda entry: (-entry[1], entry[0])), 1
        )}
        for child, parents in scores.items()
    }


def reachable(graph, child, parent):
    pending = list(graph[child])
    seen = set()
    while pending:
        node = pending.pop()
        if node == parent:
            return True
        if node not in seen:
            seen.add(node)
            pending.extend(graph.get(node, ()))
    return False


def transitive_filter(pairs):
    graph = group_parents(pairs)
    for parent, child in sorted(set(pairs), key=itemgetter(1, 0)):
        graph[child].remove(parent)
        if not reachable(graph, child, parent):
            graph[child].add(parent)
    return {(parent, child) for child, parents in graph.items() for parent in parents}


def metrics(records, reference, gold_records):
    hits = len(set(map(normalize, records)) & reference)
    n = len(records)
    return {
        "predicted_records": n,
        "true_positives": hits,
        "precision": hits / n if n else 0,
        "recall": hits / gold_records if gold_records else 0,
        "f1": 2 * hits / (n + gold_records) if n + gold_records else 0,
    }


def count_parents(pairs, children, cap):
    by_child = group_parents(pairs)
    return Counter(min(len(by_child.get(child, ())), cap) for child in children)


def overlap(llama, gemma, reference):
    results = []
    for group, pairs in zip(PARTITIONS, (llama - gemma, gemma - llama, llama & gemma)):
        hits = len(pairs & reference)
        by_child = group_parents(pairs)
        distribution = count_parents(pairs, by_child, 3)
        results.append({
            "group": group, "pairs": len(pairs), "hits": hits,
            "false_positives": len(pairs) - hits,
            "hit_rate": hits / len(pairs) if pairs else 0,
            "children_1": distribution[1], "children_2": distribution[2],
            "children_3_or_more": distribution[3],
        })
    return results


def shortest_ancestor_paths(child, parents):
    paths = {child: (child,)}
    queue = deque([child])
    while queue:
        node = queue.popleft()
        for parent in sorted(parents.get(node, ())):
            if parent not in paths:
                paths[parent] = (*paths[node], parent)
                queue.append(parent)
    return paths


def indirect_false_positives(predicted, reference):
    parents = group_parents(reference)
    paths_by_child = {}
    for parent, child in sorted(predicted - reference):
        if child not in paths_by_child:
            paths_by_child[child] = shortest_ancestor_paths(child, parents)
        path = paths_by_child[child].get(parent, ())
        if len(path) >= 3:
            yield {"parent": parent, "child": child, "distance": len(path) - 1, "path": path}


def second_parents(primary, secondary, raw_primary, reference, supported):
    first = {child: parent for parent, child in primary}
    added = set()
    detail = []
    for parent, child in sorted(secondary):
        if child not in first or parent == first[child]:
            continue
        if supported and (parent, child) not in raw_primary:
            continue
        pair = (parent, child)
        added.add(pair)
        normalized = normalize(pair)
        detail.append({
            "parent": parent, "child": child, "first_parent": first[child],
            "in_gold": normalized in reference,
            "first_in_gold": normalize((first[child], child)) in reference,
        })
    return primary | added, detail


def lexical_overlap(parent, child):
    # Heurística descriptiva: palabras completas y una lista explícita de palabras funcionales.
    stopwords = {"a", "an", "and", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"}
    parent_words = set(re.findall(r"[^\W\d_]+", parent.lower()))
    child_words = set(re.findall(r"[^\W\d_]+", child.lower()))
    return sorted((parent_words & child_words) - stopwords)


def run_domain(path: Path):
    gold = [pair(record) for record in read_records(path / "gold.json")]
    reference = set(map(normalize, gold))
    children = group_parents(reference)

    records = {model: read_records(path / f"{model}.json") for model in MODELS}
    originals = {model: [pair(row) for row in rows] for model, rows in records.items()}
    ranked = {model: rank_candidates(rows) for model, rows in records.items()}
    tops = {
        model: {(next(iter(parents)), child) for child, parents in ranks.items()}
        for model, ranks in ranked.items()
    }
    llama, gemma = (set(originals[model]) for model in MODELS)
    configurations = {**originals, "union": llama | gemma, "intersection": llama & gemma}
    filtered = {label: transitive_filter(pairs) for label, pairs in configurations.items()}
    original_sets = {model: set(map(normalize, pairs)) for model, pairs in originals.items()}
    top_sets = {model: set(map(normalize, pairs)) for model, pairs in tops.items()}

    def evaluate(pairs):
        return metrics(pairs, reference, len(gold))

    scores = {
        name: {"original": evaluate(pairs), "filtered": evaluate(filtered[name])}
        for name, pairs in configurations.items()
    }
    counts = {
        label: count_parents(pairs, children, 4)
        for label, pairs in {"gold": reference, **original_sets}.items()
    }
    parents_per_child = [
        {"source": label, "parents": category, "children": distribution[index],
         "share": distribution[index] / len(children)}
        for label, distribution in counts.items()
        for index, category in enumerate(("0", "1", "2", "3", "4+"))
    ]
    shared_ranks = []
    for parent, child in sorted(llama & gemma):
        llama_rank = ranked["llama"][child][parent]
        gemma_rank = ranked["gemma"][child][parent]
        shared_ranks.append({
            "parent": parent, "child": child, "rank_llama": llama_rank, "rank_gemma": gemma_rank,
            "same_rank": llama_rank == gemma_rank, "both_first": llama_rank == gemma_rank == 1,
            "in_gold": normalize((parent, child)) in reference,
        })
    llama_top, gemma_top = top_sets.values()
    top_union = llama_top | gemma_top

    individual = {}
    second_parent = []
    for model, other in (("llama", "gemma"), ("gemma", "llama")):
        raw = original_sets[model]
        exclusive_hits = [
            {"parent": parent, "child": child, "shared_content_words": lexical_overlap(parent, child)}
            for parent, child in sorted((raw - original_sets[other]) & reference)
        ]
        ancestors = list(indirect_false_positives(raw, reference))
        false_positives = len(raw - reference)
        after = count_parents(set(map(normalize, filtered[model])), children, 2)[2]
        original_score = scores[model]["original"]
        filtered_score = scores[model]["filtered"]
        top_score = evaluate(tops[model])
        individual[model] = {
            "exclusive_hits": exclusive_hits,
            "false_positives": false_positives,
            "indirect_ancestors": len(ancestors),
            "indirect_share": len(ancestors) / false_positives if false_positives else 0,
            "indirect_paths": ancestors,
            "multiple_parents_before": sum(counts[model][k] for k in (2, 3, 4)),
            "multiple_parents_after": after,
            "multiple_parents_after_share": after / len(children),
            "best_parent": top_score,
            "best_parent_delta_f1": top_score["f1"] - original_score["f1"],
            "filtered_delta_f1": filtered_score["f1"] - original_score["f1"],
        }

        for supported in (False, True):
            combined, detail = second_parents(tops[model], tops[other], set(originals[model]),
                                             reference, supported)
            second_parent.append({
                "principal_model": model, "requires_support": supported,
                **evaluate(combined),
                "correct_added": sum(row["in_gold"] for row in detail),
                "added": len(detail), "added_pairs": detail,
            })

    return {
        "gold_records": len(gold),
        "gold_unique_pairs": len(reference),
        "gold_children": len(children),
        "parents_per_child": parents_per_child,
        "original_overlap": overlap(*original_sets.values(), reference),
        "best_parent_overlap": overlap(llama_top, gemma_top, reference),
        "best_parent_jaccard": len(llama_top & gemma_top) / len(top_union) if top_union else 0,
        "shared_ranks": shared_ranks,
        "same_rank": sum(row["same_rank"] for row in shared_ranks),
        "first_in_both": sum(row["both_first"] for row in shared_ranks),
        "individual": individual,
        "metrics": scores,
        "second_parent": second_parent,
    }
