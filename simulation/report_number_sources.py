"""Recompute every number bound in paper/REPORT-NUMBER-BINDINGS.json from the saved simulation files.

Used by tools/report_binding_check.py. Reads only committed files; no model call, no network, no writes.
Post hoc quantities (report sections 6.2 and 6.3) are computed here from SCORES.json, ERRORS.json and
OBSERVATIONS.json; they are descriptive and do not change the prespecified results.
"""
from collections import Counter
from datetime import date
import json
from pathlib import Path

CONDITIONS = ('typed', 'handwriting', 'degraded')
CONTRACT_STATUSES = {'AVAILABLE', 'AM', 'PM', 'NIGHT', 'UNAVAILABLE', 'NOT_SPECIFIED'}
PAIRS = {'hw_typed': 'handwriting_minus_typed', 'deg_hw': 'degraded_minus_handwriting', 'deg_typed': 'degraded_minus_typed'}


def _load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def _statuses(value):
    if isinstance(value, dict):
        if isinstance(value.get('status'), str):
            yield value['status']
        for item in value.values():
            yield from _statuses(item)
    elif isinstance(value, list):
        for item in value:
            yield from _statuses(item)


def _json_object(text):
    return json.loads(text[text.find('{'):text.rfind('}') + 1])


def values(root):
    sim = Path(root) / 'simulation'
    scores, errors = _load(sim / 'results/SCORES.json'), _load(sim / 'results/ERRORS.json')
    observations = _load(sim / 'results/OBSERVATIONS.json')
    summary, settings = _load(sim / 'results/EXECUTION-SUMMARY.json'), _load(sim / 'results/EXECUTION-SETTINGS.json')
    manifest, corpus, requests = _load(sim / 'manifest.json'), _load(sim / 'evidence/CORPUS-TESTS.json'), _load(sim / 'requests.json')
    v = {}
    # Design (abstract and section 3)
    v['calendars'] = manifest['calendar_count']
    v['seed'] = manifest['seed']
    v['images'] = manifest['image_count']
    v['cells_per_condition'] = corpus['gold_day_total_per_condition']
    v['cells_total'] = sum(c['days'] for c in manifest['calendars']) * len(CONDITIONS)
    # Execution (section 4, Table 1)
    v['observed'], v['scheduled'] = scores['observed'], scores['scheduled']
    v['outcomes_json'] = json.dumps(summary['outcomes'])
    v['finish_json'] = json.dumps(summary['finish_reasons'])
    v['model_label'] = summary['model_labels'][0] if len(summary['model_labels']) == 1 else None
    v['snapshot'] = summary['model_snapshot']
    v['weights_sha'] = summary['weights_sha256']
    v['projector_sha'] = summary['projector_sha256']
    v['gen_seconds'] = round(summary['measured_generation_seconds_sum'], 2)
    v['timed'] = summary['timed_observations']
    records = settings['records']
    limits = {json.dumps(r['requested_limits'], sort_keys=True) for r in records}
    if len(limits) != 1:
        raise ValueError('requested limits differ between records')
    limit = records[0]['requested_limits']
    if requests['settings_requested']['temperature'] != limit['temperature'] or requests['settings_requested']['max_tokens'] != limit['max_output_tokens']:
        raise ValueError('requests.json and execution settings disagree')
    v['temperature'], v['max_tokens'], v['timeout'] = limit['temperature'], limit['max_output_tokens'], limit['timeout_seconds']
    loaded = [r['effective_load'] for r in records if r['effective_load'].get('context_length') is not None]
    single = lambda key: {r[key] for r in loaded}
    for key, name in (('context_length', 'context'), ('cache_type_kv', 'kv'), ('parallel_slots', 'slots'), ('gguf_variant', 'gguf')):
        found = single(key)
        if len(found) != 1:
            raise ValueError(f'{key} differs between loaded records')
        v[name] = found.pop()
    drafters = {r['drafter']['spec_drafter_kind'] for r in records if r.get('drafter')}
    v['drafter'] = drafters.pop() if len(drafters) == 1 else None
    v['vision'] = 'enabled' if all(r['vision_enabled'] for r in records) else 'not enabled for every request'
    # Prespecified results (Tables 2 and 3, section 6.1)
    rows = scores['rows']
    for k in CONDITIONS:
        c = scores['conditions'][k]
        v[f'{k}.scheduled'], v[f'{k}.exact'] = c['scheduled'], c['calendar_exact']
        v[f'{k}.wilson_lo'], v[f'{k}.wilson_hi'] = c['calendar_exact_wilson_95']
        v[f'{k}.status_correct'], v[f'{k}.status_total'] = c['status_correct'], c['status_total']
        v[f'{k}.note_correct'], v[f'{k}.note_total'] = c['nonempty_note_correct'], c['nonempty_note_total']
        v[f'{k}.unscorable'], v[f'{k}.flips'] = c['unscorable_calendars'], c['critical_flips_in_scored_responses']
    for short, name in PAIRS.items():
        p = scores['paired'][name]
        for metric, m in (('exact', 'calendar_exact'), ('status', 'status_accuracy')):
            v[f'{short}.{metric}_mean'] = p[m]['mean_difference']
            v[f'{short}.{metric}_lo'], v[f'{short}.{metric}_hi'] = p[m]['bootstrap_95_percentile']
    draws = {scores['paired'][n][m]['bootstrap_draws'] for n in PAIRS.values() for m in ('calendar_exact', 'status_accuracy')}
    v['bootstrap_draws'] = draws.pop() if len(draws) == 1 else None
    exact_total = sum(v[f'{k}.exact'] for k in CONDITIONS)
    v['nonexact'] = v['observed'] - exact_total
    failures = Counter(r['failure'] for r in rows if r['failure'])
    v['failure_json'] = json.dumps(dict(failures.most_common()))
    invalid = [r for r in rows if not (r['schema_valid'] and r['month_correct'])]
    v['invalid'] = len(invalid)
    v['status_fail'] = failures['invalid_json_or_schema: status']
    dateset = [r for r in invalid if r['failure'] == 'invalid_json_or_schema: date set does not equal actual month']
    v['dateset_fail'] = len(dateset)
    if len(dateset) == 1:
        row = dateset[0]
        gold = _load(sim / f"gold/{row['calendar_id']}.json")
        obs = next(o for o in observations if o['request_id'] == row['request_id'])
        returned = set(_json_object(obs['text'])['days'])
        missing = sorted(set(gold['days']) - returned)
        if len(missing) == 1:
            d = date.fromisoformat(missing[0])
            v['omitted_date'] = f'{d:%B} {d.day}, {d.year}'
    # Post hoc: contract failures (section 6.2)
    by_id = {r['request_id']: r for r in rows}
    codes = Counter()
    for o in observations:
        if by_id[o['request_id']]['failure'] == 'invalid_json_or_schema: status':
            codes.update(s for s in _statuses(_json_object(o['text'])) if s not in CONTRACT_STATUSES)
    v['codes_total'] = sum(codes.values())
    for code in ('NOC', 'X', 'A'):
        v[f'code.{code}'] = codes[code]
    v['codes_by_frequency'] = ', '.join(code for code, _ in codes.most_common())
    per_calendar = {}
    for r in invalid:
        per_calendar.setdefault(r['calendar_id'], set()).add(r['condition'])
    grouped = {n: sorted(c for c, conds in per_calendar.items() if len(conds) == n) for n in (1, 2, 3)}
    v['invalid_all3_count'] = len(grouped[3])
    v['invalid_all3_list'] = ', '.join(grouped[3])
    v['invalid_two_list'] = ', '.join(grouped[2])
    v['invalid_one_list'] = ', '.join(grouped[1])
    # Post hoc: contract-passing responses (Table 4, section 6.3)
    valid = [r for r in rows if r['schema_valid'] and r['month_correct']]
    v['valid'] = len(valid)
    for k in CONDITIONS + ('all',):
        sel = valid if k == 'all' else [r for r in valid if r['condition'] == k]
        v[f'valid.{k}.n'] = len(sel)
        v[f'valid.{k}.status_correct'] = sum(r['status_correct'] for r in sel)
        v[f'valid.{k}.status_total'] = sum(r['status_total'] for r in sel)
        v[f'valid.{k}.status_ratio'] = v[f'valid.{k}.status_correct'] / v[f'valid.{k}.status_total']
        v[f'valid.{k}.exact'] = sum(bool(r['calendar_exact']) for r in sel)
    notes_ok, notes_all = sum(r['nonempty_note_correct'] for r in valid), sum(r['nonempty_note_total'] for r in valid)
    v['valid.notes_all_correct'] = notes_all if notes_ok == notes_all else None
    globals_ok = sum(bool(r['global_notes_exact']) for r in valid)
    v['valid.globals_all_exact'] = globals_ok if globals_ok == len(valid) else None
    scorable_errors = [e for e in errors if not e['failure']]
    note_mm = [m for e in scorable_errors for m in e['note_mismatches']]
    v['note_mismatches_all_added'] = len(note_mm) if all(m['gold'] == '' and m['predicted'] for m in note_mm) else None
    # Classify each added note: copied from another date of the same calendar, a legend code letter, or other text.
    copied, codes_in_notes, other_notes = [], [], []
    legend = {'A', 'AM', 'PM', 'NOC', 'X'}
    for e in sorted(scorable_errors, key=lambda e: (e['calendar_id'], e['condition'])):
        gold = _load(sim / f"gold/{e['calendar_id']}.json")
        for m in e['note_mismatches']:
            sources = [day for day, cell in gold['days'].items() if cell.get('note') == m['predicted'] and day != m['date']]
            if sources:
                copied.append((e['condition'], m['predicted'], date.fromisoformat(sources[0]), date.fromisoformat(m['date'])))
            elif m['predicted'] in legend:
                codes_in_notes.append((m['predicted'], gold['days'][m['date']]['status']))
            elif m['predicted'] not in gold['global_notes']:
                other_notes.append(m['predicted'])
    if len(copied) + len(codes_in_notes) + len(other_notes) == len(note_mm):
        v['added.copied'], v['added.code'], v['added.other'] = len(copied), len(codes_in_notes), len(other_notes)
        if copied:
            cond, note, src, dst = copied[0]
            v['swap_condition'] = {'handwriting': 'handwriting-font'}.get(cond, cond)
            v['swap_note'], v['swap_month'] = note, f'{dst:%B}'
            v['swap_from_day'], v['swap_to_day'] = src.day, dst.day
        if len(set(codes_in_notes)) == 1:
            v['added.code_letter'], v['added.code_status'] = codes_in_notes[0]
        if len(other_notes) == 1:
            v['added.other_text'] = other_notes[0]
    status_mm = Counter((m['gold'], m['predicted']) for e in scorable_errors for m in e['status_mismatches'])
    v['status_mismatches'] = sum(status_mm.values())
    v['blank_mismatches'] = sum(n for (g, _), n in status_mm.items() if g == 'NOT_SPECIFIED')
    for target in ('AVAILABLE', 'UNAVAILABLE', 'PM'):
        v[f'blank_to.{target}'] = status_mm[('NOT_SPECIFIED', target)]
    other = [(g, p) for (g, p), n in status_mm.items() if g != 'NOT_SPECIFIED' for _ in range(n)]
    v['other_mismatch'] = f'an {other[0][0]} date returned as {other[0][1]}' if len(other) == 1 else None
    v['valid.unavailable'] = sum(r['unavailable_total'] for r in valid)
    v['valid.flips'] = sum(r['critical_flips'] for r in valid)
    v['valid.unavailable_if_no_flips'] = v['valid.unavailable'] if v['valid.flips'] == 0 else None
    return v
