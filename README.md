# COSC 329 Mini Co-pilot

This is a small tool that suggests what to type next while writing Python code. We'll compare models that learn patterns from existing code with an approach that uses the structure of the code, then try two models in a basic editor.

## Where we're at

Python is the implementation and dataset language. The editor supports a demo vocabulary and a comparison between a trained n-gram and its AST hybrid.

## Try the editor

Run from the repository root with Tkinter available. `python editor.py` starts the demo. Type `pri`, then select `print`. To test replacement in the middle of an identifier, put the cursor after `pri` in `printrange` and select `print`. The whole identifier becomes `print`.

To try the two real models, prepare the dataset, install `requirements.txt`, and train an example n-gram using Python 3.12.

```sh
python -m pip install -r requirements.txt
python scripts/prepare_data.py
python scripts/train_model.py --family word --n 3 --fold 1 --output models/editor-provisional.json
python editor.py --family word --model models/editor-provisional.json
```

Use the model menu to switch between the n-gram and its hybrid without changing the text. The order-3 word model is an example configuration. Use the selected model file and its `--family` for the final comparison. The tuned hybrid settings can be passed with `--pool-size` and `--ast-weight`.

The [editor comparison exercise](docs/EDITOR_COMPARISON.md) gives both participants the same tasks and a worksheet for their observations.

## What's in the repo

- `docs/PLAN.md`: proposed roles, milestones and decisions to settle.
- `docs/BACKLOG.md`: tasks with owners, dependencies and checks for when each is done.
- `docs/backlog.json`: the same task list in a structured format.
- `docs/INTERFACES.md`: the accepted predictor, token and metric contract.
- `docs/Mini-Copilot-Work-Split.pdf`: shareable copy of the work split and milestones.
- `data/sources.csv`: 20 pinned source projects, licenses and selected file counts.

## Implementation and verification

| Planned feature | Location and evidence |
| --- | --- |
| Pinned corpus and project splits | [Dataset instructions](docs/DATASET.md), `scripts/prepare_data.py` and `tests/test_data.py` |
| N-gram models | `ngram_models.py`, `tests/test_models.py` and [five-fold results](results/ngram-cross-validation.json) |
| AST and hybrid | `ast_predictor.py`, `hybrid_predictor.py`, their unit tests and [held-out results](results/ast-hybrid-evaluation.json) |
| Two-mode editor | `editor.py`, `tests/test_editor.py` and [automated editor scenarios](results/editor-comparison.json) |

The models, evaluator and editor are implemented. The paired editor observations and recording are pending. The training vocabulary limits new identifier suggestions and the hybrid can only rerank its existing candidates. GUI tests require a working Tk display. See the [report](docs/REPORT.md) for results and limitations.

## How we'll work

Pick a task from the backlog, work on a separate branch and have the other person review the pull request. Keep the status and setup instructions current as we add code.

Keep the raw dataset out of Git and record its source URLs, exact versions and licenses in `data/sources.csv`.

## Dates

Repository link: November 1, 2026 at 11:59 p.m. Pacific.

Presentation: December 2, 2026 at 2 p.m. Pacific.

Final deliverables: December 13, 2026 at 11:59 p.m. Pacific.

The plan includes earlier internal targets. Check Canvas for the current submission instructions.

Course guidance: https://cmps-people.ok.ubc.ca/bowenhui/analytics/project.html

## Prepare the dataset

Use Python 3.12 and Git. The source projects are read as text, so their runtime dependencies are unnecessary.

```sh
python scripts/prepare_data.py
python -m unittest discover -s tests -v
```

The first command downloads exact commits into ignored `data/raw/` and writes `data/manifest.json`. Use `--offline` to rebuild from existing checkouts. See [dataset decisions](docs/DATASET.md) for sampling, exclusions, deduplication and fold usage.

## N-gram models

`ngram_models.py` implements word and character models for n=1 through 10. See [model methods and commands](docs/NGRAMS.md).

```sh
python scripts/train_model.py --family word --n 3 --fold 1 --output models/word-3-fold1.json
python scripts/train_model.py --family character --n 3 --fold 1 --output models/character-3-fold1.json
```

See [shared evaluation and model selection](docs/EVALUATION.md) for the five-fold benchmark, saved case verification and the AST/hybrid handoff.

## Try the AST predictor

Install `requirements.txt` with Python 3.12, then run a prefix through the standalone predictor. See [the AST predictor notes](docs/AST_PREDICTOR.md) for its ranking rules and fallback diagnostics.

```sh
python -m pip install -r requirements.txt
python -c "from ast_predictor import ASTPredictor; print(ASTPredictor().suggest('from math import sq'))"
```

See the [hybrid predictor notes](docs/HYBRID.md) to combine the AST predictor with a fitted word or character n-gram.

## Reproduce the selected comparison and editor

With Python 3.12, Git and Tkinter available, run these commands from the repository root. Four Tk tests require a graphical session. The corpus test verifies the pinned inputs. The evaluation runner verifies the five validation case digests and reproduces the selected n-gram’s saved fold metrics before comparing all three models.

```sh
python -m pip install -r requirements.txt
python scripts/prepare_data.py
python -m unittest discover -s tests -v
python scripts/compare_hybrid.py --workers 5 --output results/local-hybrid-evaluation.json
python scripts/check_editor_comparison.py --evaluation results/local-hybrid-evaluation.json --output results/local-editor-comparison.json
python editor.py --family word --model models/editor-selected.json --pool-size 25 --ast-weight 0.75
```

The runners record accuracy, edit distance, empty results and failures, plus the editor rankings and replacement checks. Separate output paths preserve the committed evidence. See the [demo script](docs/DEMO.md) and [Canvas handoff checklist](docs/SUBMISSION.md).
