# Editor comparison exercise (T15)

Kamso and David each complete the same tasks in the n-gram and hybrid modes. Both modes use the same fitted n-gram, so their comparison shows what changes when AST context reranks the suggestions.

## Choose and record the setup

Use the word 10-gram with alpha 1.0 selected in T11. T12 selected a 25-word pool and an AST weight of 0.75 on development data. Both modes share the same word model fitted on all 14 development projects. Both participants should use this configuration and perform both passes on the same device. See the [saved evaluation](../results/ast-hybrid-evaluation.json) and [model reproduction steps](HYBRID.md#reproduce-the-comparison).

Use **Hybrid** as the primary mode and **Word 10-gram** as the comparison mode. The hybrid placed the correct word in the first five on 27.15% of held-out cases, compared with 25.24% for the word model. The word model had a slightly lower mean edit distance, at 5.68 characters compared with 5.71. Sharing the same fitted word model lets the exercise show what the AST reranking changes.

If the selected model file is missing, refit the word model after [preparing the pinned corpus](DATASET.md). This uses all development projects and leaves the held-out projects untouched.

```sh
python scripts/train_model.py --family word --n 10 --alpha 1.0 --output models/editor-selected.json
```

Launch the editor with the locked settings.

```sh
python editor.py --family word --model models/editor-selected.json --pool-size 25 --ast-weight 0.75
```

## Run both passes

Kamso starts with the n-gram and David starts with the hybrid. Start each task in a fresh buffer. Enter the starting text exactly as shown, using `|` as the cursor position. Wait for the suggestions to settle and record the visible order or target rank. Use the suggestion if it is present and finish by typing if it is missing. Record the outcome before switching models.

### 1. Complete an unfinished call

```python
call(pri|
```

Complete `print` and add the closing `)`. Note where `print` appears and record any distracting alternatives.

### 2. Complete a list method

```python
items = []
items.ap|
```

Complete `append` and add `(3)`. Check whether the editor suggests the method and preserves the receiver and dot.

### 3. Replace part of an existing identifier

```python
from pathlib import Pa|thBuilder
```

Choose `Path` if it appears. Check that the line becomes `from pathlib import Path` and that the caret lands after `Path`.

### 4. Check the comment behavior

```python
# pri|
```

Check whether the suggestion area clears and the editor remains responsive while typing or moving the cursor.

## Record observations

Each participant fills in their own copy of this table before discussing the results. For approximate responsiveness, record `<0.5 s`, `0.5–1 s`, or `>1 s` from the last edit or cursor move until the list settles. Record any pause in typing independently of the time the suggestions take to appear.

- Participant, date, platform and Python version
- Model file, launch command, model order and evaluation links

| Task | Mode | Target rank or missing | Helpful or distracting suggestions | Time | Acceptance, replacement or typing behavior |
| --- | --- | --- | --- | --- | --- |
| Open call | N-gram | | | | |
| Open call | Hybrid | | | | |
| List method | N-gram | | | | |
| List method | Hybrid | | | | |
| Mid-word import | N-gram | | | | |
| Mid-word import | Hybrid | | | | |
| Comment | N-gram | | | | |
| Comment | Hybrid | | | | |

After both passes, each person records their preferred mode, why, and one context that needs improvement. Give David both sets of observations for the report alongside the separate benchmark results.

## Automated comparison with the selected models

The scripted Tk run completed each task once in each mode with the locked settings. It accepted the target from the suggestions when available, filled in missing letters when needed, and checked the final buffer and caret. Run it with Python and Tkinter available.

```sh
python scripts/check_editor_comparison.py --output results/editor-comparison.json
```

| Task | Word 10-gram | Hybrid |
| --- | --- | --- |
| Open call | Accepted `print` at rank four and finished `call(print)` | Accepted `print` at rank two and finished `call(print)` |
| List method | Typed `pend` to complete `append` | Accepted `append` at rank two, saving four typed letters |
| Mid-word import | `Path` ranked first and replaced the whole identifier | `Path` ranked first and replaced the whole identifier |
| Comment | No suggestions | No suggestions |

Both modes reached the same final buffers and placed the caret after `Path`. The hybrid moved the intended words up on the call and list tasks. `prime` and `app` still ranked first in those contexts. The eight widget refreshes took about 86–113 ms on the test machine, including debounce and polling. The [saved observations](../results/editor-comparison.json) include the rankings, completed buffers, and simulated letters typed.

The automated results support trying the hybrid for these editing scenarios. The worksheet above is for Kamso and David to record their own observations and preferences when they run both modes.
