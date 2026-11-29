"""Tune the hybrid on the saved folds and evaluate the locked settings once."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import cache
from pathlib import Path
from statistics import mean, stdev
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ast_predictor import ASTPredictor
from evaluation import evaluate
from hybrid_predictor import HybridPredictor
from ngram_models import CharacterNGramModel, WordNGramModel
from scripts.compare_ngrams import cached_ranker, load_cases
from scripts.prepare_data import read_sources
from text_processing import prediction_context

WEIGHTS = (0.25, 0.5, 0.75, 1.0)
POOL_SIZE = 25
METRICS = ('top1_accuracy', 'top5_accuracy', 'mean_edit_distance')
FAMILIES = {'word': WordNGramModel, 'character': CharacterNGramModel}


def case_digest(case_ids):
    return hashlib.sha256('\n'.join(case_ids).encode()).hexdigest()


def compare(model, family, cases, weights):
    contexts = {}
    for case in cases:
        context = prediction_context(case.prefix)
        contexts[case.id] = None if context is None else (context[0][-9:], context[1])
    ngram_pool = cache(cached_ranker(model, family, contexts, limit=POOL_SIZE))
    ast_model = ASTPredictor()
    parser_counts = Counter()

    @cache
    def syntax(case):
        result = ast_model.predict(case.prefix, limit=POOL_SIZE)
        parser_counts[result.parser or 'not_attempted'] += 1
        return result

    def ast_top_five(case):
        result = syntax(case)
        return replace(result, suggestions=result.suggestions[:5])

    results = {'ngram': evaluate(model, cases, suggest_case=lambda case: ngram_pool(case)[:5]),
               'ast': evaluate(ast_model, cases, predict_case=ast_top_five)}
    for weight in weights:
        hybrid = HybridPredictor(model, pool_size=POOL_SIZE, ast_weight=weight)

        def predict_case(case):
            pool = ngram_pool(case)
            return hybrid.rerank(pool, syntax(case) if pool else None)

        results[f'hybrid_{weight}'] = evaluate(hybrid, cases, predict_case=predict_case)
    return results, dict(parser_counts)


def fit(args, selection, projects):
    model = FAMILIES[selection['family']](selection['n'], selection['alpha'])
    model.fit(read_sources(args.manifest, projects, args.raw))
    return model


def development_fold(args, selection, fold, reference):
    cases = list(load_cases(args.manifest, fold['validation_projects'], args.raw))
    digest = case_digest(case.id for case in cases)
    if digest != reference['case_ids_sha256']:
        raise ValueError(f"Case IDs differ from the n-gram benchmark in fold {fold['fold']}")
    print(f"Scoring development fold {fold['fold']} ({len(cases)} cases)", flush=True)
    model = fit(args, selection, fold['train_projects'])
    results, parser_counts = compare(model, selection['family'], cases, WEIGHTS)
    baseline = next(row for row in reference['models'] if
                    (row['family'], row['n']) == (selection['family'], selection['n']))
    for field in (*METRICS, 'cases', 'empty_outputs', 'failures'):
        if results['ngram'][field] != baseline[field]:
            raise ValueError(f"N-gram baseline differs in fold {fold['fold']} for {field}")
    print(f"Development fold {fold['fold']} complete ({len(cases)} cases)", flush=True)
    return {'split': fold, 'case_ids_sha256': digest, 'models': results, 'ast_parser_counts': parser_counts}


def held_out_project(args, selection, project, weight, model_path):
    cases = list(load_cases(args.manifest, [project], args.raw))
    model = FAMILIES[selection['family']].load(model_path)
    results, parser_counts = compare(model, selection['family'], cases, (weight,))
    print(f'Held-out project {project} complete ({len(cases)} cases)', flush=True)
    return {'project': project, 'case_ids': [case.id for case in cases],
            'models': results, 'ast_parser_counts': parser_counts}


def summarize_development(folds):
    summary = {}
    for name in folds[0]['models']:
        rows = [fold['models'][name] for fold in folds]
        summary[name] = {metric: {'mean': mean(row[metric] for row in rows),
                                  'sample_sd': stdev(row[metric] for row in rows)} for metric in METRICS}
    return summary


def merge_counts(rows):
    counts = Counter()
    for row in rows:
        counts.update(row)
    return dict(counts)


def summarize_holdout(projects):
    combined = {}
    for name in projects[0]['models']:
        rows = [project['models'][name] for project in projects]
        count = sum(row['cases'] for row in rows)
        combined[name] = {'cases': count, **{
            metric: sum(round(row[metric] * row['cases']) for row in rows) / count for metric in METRICS
        }, 'empty_outputs': sum(row['empty_outputs'] for row in rows),
            'failures': merge_counts(row['failures'] for row in rows),
            'fallbacks': merge_counts(row['fallbacks'] for row in rows)}
    return combined


def write_results(output, payload):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        draft = Path(directory) / output.name
        draft.write_text(json.dumps(payload, indent=2) + '\n', encoding='utf-8', newline='\n')
        draft.replace(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=ROOT / 'data/manifest.json')
    parser.add_argument('--raw', type=Path, default=ROOT / 'data/raw')
    parser.add_argument('--ngram-results', type=Path, default=ROOT / 'results/ngram-cross-validation.json')
    parser.add_argument('--model-output', type=Path, default=ROOT / 'models/editor-selected.json')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=5)
    args = parser.parse_args()
    if args.workers < 1:
        parser.error('--workers must be positive')

    raw_manifest = args.manifest.read_bytes().replace(b'\r\n', b'\n')
    manifest = json.loads(raw_manifest)
    benchmark = json.loads(args.ngram_results.read_bytes())
    manifest_hash = hashlib.sha256(raw_manifest).hexdigest()
    if benchmark['manifest_sha256'] != manifest_hash or benchmark['max_per_file'] is not None:
        raise ValueError('Use the pinned manifest and an uncapped n-gram benchmark')
    if [fold['split'] for fold in benchmark['folds']] != manifest['folds']:
        raise ValueError('The benchmark uses different folds')
    selection = {key: benchmark['selected'][key] for key in ('family', 'n')}
    selection['alpha'] = benchmark['alpha']

    with ProcessPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(development_fold, args, selection, fold, reference)
                   for fold, reference in zip(manifest['folds'], benchmark['folds'], strict=True)]
        folds = [future.result() for future in futures]
        development = summarize_development(folds)
        weight = min(WEIGHTS, key=lambda w: (-development[f'hybrid_{w}']['top1_accuracy']['mean'],
                                             development[f'hybrid_{w}']['mean_edit_distance']['mean'], w))
        print(f'Locked hybrid with pool {POOL_SIZE} and AST weight {weight}', flush=True)

        payload = {'manifest_sha256': manifest_hash, 'ngram': selection,
                   'hybrid': {'pool_size': POOL_SIZE, 'weights_tried': WEIGHTS, 'ast_weight': weight},
                   'development': {'folds': folds, 'summary': development}}
        args.model_output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=args.model_output.parent) as directory:
            model_path = Path(directory) / args.model_output.name
            fit(args, selection, manifest['development_projects']).save(model_path)
            futures = [executor.submit(held_out_project, args, selection, project, weight, model_path)
                       for project in manifest['test_projects']]
            projects = [future.result() for future in futures]
            model_path.replace(args.model_output)

    payload['held_out'] = {'test_projects': manifest['test_projects'],
                           'case_ids_sha256': case_digest(case_id for project in projects
                                                          for case_id in project.pop('case_ids')),
                           'ast_parser_counts': merge_counts(p['ast_parser_counts'] for p in projects),
                           'models': summarize_holdout(projects), 'by_project': projects}
    write_results(args.output, payload)


if __name__ == '__main__':
    main()
