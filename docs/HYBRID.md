# AST and n-gram hybrid (T12)

The hybrid wraps a fitted word or character n-gram. It uses the standalone AST predictor to rerank full-word suggestions. Both predictors receive the same text before the cursor. The hybrid needs no extra corpus fitting and uses the n-gram's training vocabulary.

## Run an example

Use Python 3.12 from the repository root.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

```python
from hybrid_predictor import HybridPredictor
from ngram_models import WordNGramModel

ngram = WordNGramModel(n=2)
ngram.fit(['private = 1\nprint(private)\n'])
hybrid = HybridPredictor(ngram)
print(hybrid.suggest('call(pri'))
print(hybrid.predict('call(pri')))
```

In the project evaluator, pass the already fitted n-gram into `HybridPredictor`. A saved n-gram can also be loaded using the corresponding model class before constructing the hybrid.

## Ranking and fallback

1. Ask both models for up to `max(pool_size, limit)` suggestions. The default pool size is 25, which lets AST agreement promote a candidate outside the first five.
2. For each n-gram candidate, calculate `1 / ngram_rank`. If the same word is also among the AST suggestions, add `ast_weight / ast_rank`. Ranks start at 1 and `ast_weight` defaults to 0.75. Sort by descending total and break ties lexicographically. Return up to `limit` full words.
3. Keep the original n-gram order when the AST predictor cannot identify a context, has no candidates for that context, or has no candidates in common with the n-gram. Return an empty result immediately when the n-gram has no candidates.

The AST bonus is based on exact candidate agreement, so the two models' raw scores do not need to be comparable. An n-gram candidate can still appear without AST agreement. The hybrid relies on the n-gram for partial matching, lexical suppression, and candidate coverage. It cannot recover a word outside the n-gram candidate pool.

`predict(prefix, limit)` exposes `suggestions`, `context`, `parser`, `used_fallback`, and `fallback_reason`. Fallback reasons are `ast_context_unavailable`, `no_ast_candidates`, and `no_overlap`. Empty n-gram output has no fallback reason, since there is no pool to rerank or fall back to. `suggest(prefix, limit)` returns the shared list of words.

## Reproduce the comparison

Use Python 3.12 and the pinned source checkouts. The runner takes the winning family, order, and smoothing from [the n-gram development benchmark](../results/ngram-cross-validation.json).

```sh
python -m pip install -r requirements.txt
python scripts/prepare_data.py
python scripts/compare_hybrid.py --workers 5 --output results/ast-hybrid-evaluation.json
```

Fit the n-gram separately on each development fold's training projects. Check the ordered validation case IDs and reproduce the saved n-gram metrics before using the development results for selection. The runner compares AST weights of 0.25, 0.5, 0.75, and 1.0 with a fixed 25-word candidate pool. It selects the greatest mean top-one accuracy across folds, using lower mean edit distance and then lower weight to break ties.

Once the settings are fixed, fit the n-gram on all 14 development projects and save it under `models/editor-selected.json`. Evaluate the three models on the same cases from the six remaining projects. The [saved result](../results/ast-hybrid-evaluation.json) records fold statistics, parser use, fallback counts, errors, and held-out results by project. Weighted held-out metrics give each target equal weight. The runner caches n-gram and AST rankings across settings, so per-model evaluation timings depend on what the other runs already computed.
