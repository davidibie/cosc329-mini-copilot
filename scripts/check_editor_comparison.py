"""Exercise both locked model modes in the Tk editor and record observable behavior."""

import argparse
import ast
import json
import platform
import sys
import time
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from editor import Editor
from hybrid_predictor import HybridPredictor
from ngram_models import CharacterNGramModel, WordNGramModel
from text_processing import identifier_suffix

SCENARIOS = (
    ('open_call', 'call(pri', '', 'print', ')'),
    ('list_method', 'items = []\nitems.ap', '', 'append', '(3)'),
    ('mid_word_import', 'from pathlib import Pa', 'thBuilder', 'Path', ''),
    ('comment', '# pri', '', None, ''),
)


def observe(root, editor, task):
    name, prefix, suffix, target, punctuation = task
    text = editor.text
    text.replace('1.0', 'end-1c', prefix + suffix)
    text.mark_set('insert', f'1.0 + {len(prefix)} chars')
    start = time.perf_counter()
    editor.queue_update()
    while True:
        root.update()
        status = editor.status.cget('text')
        if status in {'Suggestions', 'No suggestions'}:
            break
        if status.startswith('Suggestions unavailable') or time.perf_counter() - start > 10:
            raise RuntimeError(f'Prediction failed to settle for {name}: {status}')
        time.sleep(0.005)
    elapsed = round((time.perf_counter() - start) * 1000)
    buttons = editor.suggestions.winfo_children()
    words = [button.cget('text') for button in buttons]
    rank = words.index(target) + 1 if target in words else None
    accepted = None
    typed_letters = 0
    method = 'none'
    if rank is not None:
        buttons[rank - 1].invoke()
        accepted = {'text': text.get('1.0', 'end-1c'), 'cursor': text.index('insert')}
        method = 'suggestion'
    elif target is None:
        if words:
            raise RuntimeError('Comment unexpectedly produced suggestions')
    else:
        partial = identifier_suffix(prefix)
        remainder = target[len(partial):]
        text.replace('insert', f'insert + {len(suffix)} chars', remainder)
        text.mark_set('insert', f'1.0 + {len(prefix) + len(remainder)} chars')
        typed_letters = len(remainder)
        method = 'typed'

    expected = prefix if target is None else prefix.removesuffix(identifier_suffix(prefix)) + target
    cursor = text.index(f'1.0 + {len(expected)} chars')
    if text.get('1.0', 'end-1c') != expected or text.index('insert') != cursor:
        raise RuntimeError(f'Unexpected identifier edit in {name}')
    if punctuation:
        text.insert('insert', punctuation)
    completed = text.get('1.0', 'end-1c')
    if completed != expected + punctuation:
        raise RuntimeError(f'Unexpected completed buffer in {name}: {completed!r}')
    ast.parse(completed)
    return {'task': name, 'target': target, 'suggestions': words, 'rank': rank,
            'refresh_ms': elapsed, 'accepted': accepted, 'completion_method': method,
            'identifier_letters_typed': typed_letters, 'completed_text': completed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evaluation', type=Path, default=ROOT / 'results/ast-hybrid-evaluation.json')
    parser.add_argument('--model', type=Path, default=ROOT / 'models/editor-selected.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = json.loads(args.evaluation.read_bytes())
    if 'development' not in result:
        parser.error('Run development selection to lock the model settings first')
    ngram_settings = result['ngram']
    family = ngram_settings['family']
    cls = {'word': WordNGramModel, 'character': CharacterNGramModel}[family]
    ngram = cls.load(args.model)
    if (ngram.n, ngram.alpha) != (ngram_settings['n'], ngram_settings['alpha']):
        parser.error('The saved n-gram does not match the evaluation settings')
    settings = {key: result['hybrid'][key] for key in ('pool_size', 'ast_weight')}
    hybrid = HybridPredictor(ngram, **settings)
    ngram_name = f'{family.capitalize()} {ngram.n}-gram'

    root = tk.Tk()
    root.withdraw()
    try:
        editor = Editor(root, ngram, model_name=ngram_name, alternative=('Hybrid', hybrid))
        observations = {}
        for mode in (ngram_name, 'Hybrid'):
            editor.model_name.set(mode)
            observations[mode] = [observe(root, editor, task) for task in SCENARIOS]
        payload = {'evidence': 'automated_tk_check', 'manifest_sha256': result['manifest_sha256'],
                   'python_version': platform.python_version(), 'platform': platform.platform(),
                   'tk_version': root.tk.call('info', 'patchlevel'), 'ngram': ngram_settings,
                   'hybrid': settings, 'observations': observations}
    finally:
        root.destroy()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
