"""Check printed report numbers against saved source fields, in the Markdown source and in the PDF.

    python -B tools/report_binding_check.py BINDINGS.json [--root .] [--pdf OTHER.pdf] [--json OUT.json]

BINDINGS.json names the report, a sources module that recomputes every bound quantity from saved files,
and a list of claims. A table claim names a table caption, a row label, a column and a template such as
"{n}/{d} ({p})"; a prose claim names a sentence template. Each template slot names a source key and a
format. For every claim the checker formats the recomputed values and compares them, slot by slot, with
the cell or sentence actually printed. Column headers are compared as well.

Exit 0: every bound claim matches in both files. Exit 1: at least one mismatch (each is listed with its
claim ID and reason). Exit 2: the check could not run (missing file, parse failure, missing pypdf);
that is never a pass. Coverage is exactly the claims listed in BINDINGS.json, nothing else.
Requires pypdf for the PDF half. No network access; nothing is written unless --json is given.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

ORDINALS = {1: 'first', 2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth',
            9: 'ninth', 10: 'tenth', 11: 'eleventh', 12: 'twelfth'}
WORDS = {0: 'zero', 1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight',
         9: 'nine', 10: 'ten', 11: 'eleven', 12: 'twelve', 13: 'thirteen', 14: 'fourteen', 15: 'fifteen',
         16: 'sixteen', 17: 'seventeen', 18: 'eighteen', 19: 'nineteen', 20: 'twenty'}
NUMBER = r'-?[0-9][0-9,]*(?:\.[0-9]+)?%?'
PATTERNS = {'int': NUMBER, 'int_comma': NUMBER, 'fixed1': NUMBER, 'fixed2': NUMBER, 'fixed3': NUMBER,
            'pct1': NUMBER, 'pct2': NUMBER, 'pctshort': NUMBER, 'pp1': NUMBER, 'word': r'[A-Za-z]+', 'Word': r'[A-Za-z]+',
            'ordinal': r'[A-Za-z]+', 'text': r'.+?', 'json': r'\{.*?\}'}
FOOTER_Y = 45.0          # renderer footer baseline is 0.35 inch; body text starts above 0.65 inch
BODY_X = 57.84           # 0.72 inch margin plus the frame's 6 pt padding
CELL_PAD = 6.0
TABLE_WIDTH = 7.05 * 72  # renderer: 7.05 inch split into equal columns
ROW_GAP = 15.0           # cell lines are 10.5 pt apart; rows are at least 22.5 pt apart


class CheckError(Exception):
    """The check could not run; never a pass."""


def fmt(value, kind):
    if kind == 'int':
        return str(int(value))
    if kind == 'int_comma':
        return f'{int(value):,}'
    if kind in ('fixed1', 'fixed2', 'fixed3'):
        return f'{float(value) + 0.0:.{kind[-1]}f}'
    if kind == 'pct1':
        return f'{100 * float(value) + 0.0:.1f}%'
    if kind == 'pct2':
        return f'{100 * float(value) + 0.0:.2f}%'
    if kind == 'pctshort':      # whole percentages without decimals, otherwise two decimals
        scaled = round(100 * float(value), 6)
        return f'{scaled:.0f}%' if scaled == int(scaled) else f'{100 * float(value) + 0.0:.2f}%'
    if kind == 'pp1':
        return f'{round(100 * float(value), 1) + 0.0:.1f}'
    if kind == 'word':
        return WORDS[int(value)]
    if kind == 'Word':
        return WORDS[int(value)].capitalize()
    if kind == 'ordinal':
        return ORDINALS[int(value)]
    if kind in ('text', 'json'):
        return str(value)
    raise CheckError(f'unknown format {kind}')


def strip_markup(text):
    """Markdown inline markup that the renderer removes: code ticks, bold and italic markers, link targets."""
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', lambda m: m[1] if m[2].startswith(('http://', 'https://')) else f'{m[1]} ({m[2]})', text)
    return text.replace('`', '').replace('**', '')


def pdfize(text):
    """Character substitutions made by the renderer's inline() for its base fonts."""
    return text.replace('→', '->').replace('×', ' x ').replace('–', '-').replace('—', ' - ')


def squash(text):
    return re.sub(r'\s+', '', text)


def template_regex(template, slots, for_pdf, squashed):
    """Literal text must match exactly; each slot captures with its format's pattern."""
    parts, names, pos = [], [], 0
    for m in re.finditer(r'\{([a-z0-9_]+)\}', template):
        literal = template[pos:m.start()]
        literal = pdfize(literal) if for_pdf else literal
        if squashed:
            parts.append(re.escape(squash(literal)))
        else:
            parts.append(r'\s+'.join(re.escape(w) for w in re.split(r'\s+', literal)) if literal.strip() else re.escape(literal))
        name = m[1]
        names.append(name)
        parts.append('(' + slots[name].get('pattern', PATTERNS[slots[name]['format']]) + ')')
        pos = m.end()
    tail = template[pos:]
    tail = pdfize(tail) if for_pdf else tail
    parts.append(re.escape(squash(tail)) if squashed else r'\s+'.join(re.escape(w) for w in re.split(r'\s+', tail)) if tail.strip() else re.escape(tail))
    return ''.join(parts), names


def expected_slots(slots, values, requires=()):
    """Formatted expected values, or None when a bound source condition does not hold."""
    out = {}
    for key in list(requires) + [spec['key'] for spec in slots.values()]:
        if key not in values:
            raise CheckError(f'source key missing: {key}')
        if values[key] is None:
            return None
    for name, spec in slots.items():
        out[name] = fmt(values[spec['key']], spec['format'])
    return out


def condition_false(claim_id):
    return [{'claim': claim_id, 'scope': scope, 'reason': 'SOURCE_CONDITION_FALSE',
             'detail': 'the saved data no longer support this statement'} for scope in ('MD', 'PDF')]


def compare(scope, claim_id, text, template, slots, expect, full, for_pdf, squashed):
    """Compare one printed cell (full match) or sentence (search) with its bound template, slot by slot."""
    regex, names = template_regex(template, slots, for_pdf, squashed)
    if squashed:
        text = squash(text)
    m = (re.fullmatch(regex, text, flags=re.S) if full else re.search(regex, text, flags=re.S))
    kind = 'CELL' if full else 'PROSE'
    if not m:
        return [{'claim': claim_id, 'scope': scope, 'reason': f'{scope}_{kind}_SHAPE' if full else f'{scope}_PROSE_MISSING',
                 'detail': 'printed text does not have the bound shape' if full else 'bound sentence not found'}]
    out = []
    for i, name in enumerate(names, start=1):
        want = pdfize(expect[name]) if for_pdf else expect[name]
        got = m[i]
        if (squash(got) != squash(want)) if squashed else (got != want):
            out.append({'claim': claim_id, 'scope': scope, 'reason': f'{scope}_{kind}_MISMATCH:{name}',
                        'detail': f'printed {got!r}, saved source gives {want!r}'})
    return out


# ---- Markdown -----------------------------------------------------------------------------------------

def md_table(md_lines, caption):
    for i, line in enumerate(md_lines):
        if line.startswith(caption):
            rows, j = [], i + 1
            while j < len(md_lines) and not md_lines[j].startswith('|'):
                if md_lines[j].strip():
                    return None
                j += 1
            while j < len(md_lines) and md_lines[j].startswith('|'):
                cells = [strip_markup(c.strip()) for c in md_lines[j].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[:\s-]+', c) for c in cells):
                    rows.append(cells)
                j += 1
            return rows
    return None


# ---- PDF -----------------------------------------------------------------------------------------------

def pdf_fragments(path):
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise CheckError('pypdf is required for the PDF half of the check') from exc
    frags = []
    reader = PdfReader(str(path), strict=True)
    for page_number, page in enumerate(reader.pages):
        def visitor(text, cm, tm, font, size, page_number=page_number):
            if text and text.strip():
                x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
                y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
                frags.append({'page': page_number, 'x': round(x, 2), 'y': round(y, 2), 'text': text.replace('\n', '')})
        page.extract_text(visitor_text=visitor)
    return frags


def pdf_prose(frags):
    """Body text in reading order: fragments on one line are joined as printed; lines are joined by a space."""
    out, last = [], None
    for f in frags:
        if f['y'] < FOOTER_Y:
            continue
        line = (f['page'], f['y'])
        out.append(f['text'] if line == last else ' ' + f['text'])
        last = line
    return re.sub(r'\s+', ' ', ''.join(out)).strip()


def pdf_table(frags, caption, ncols):
    body = [f for f in frags if f['y'] >= FOOTER_Y]
    start = next((i for i, f in enumerate(body) if f['text'].startswith(pdfize(caption)) and abs(f['x'] - BODY_X) < 2), None)
    if start is None:
        return None
    width = TABLE_WIDTH / ncols
    cells, i = [], start + 1
    while i < len(body) and body[i]['x'] < BODY_X + 3:      # wrapped caption lines
        i += 1
    while i < len(body) and body[i]['x'] >= BODY_X + 3:
        cells.append(body[i])
        i += 1
    if not cells:
        return None
    rows, header = [], None
    for page in sorted({c['page'] for c in cells}):
        on_page = [c for c in cells if c['page'] == page]
        ys = sorted({c['y'] for c in on_page}, reverse=True)
        bands, current = [], [ys[0]]
        for y in ys[1:]:
            if current[-1] - y > ROW_GAP:
                bands.append(current)
                current = [y]
            else:
                current.append(y)
        bands.append(current)
        for band in bands:
            row = [''] * ncols
            for c in sorted((c for c in on_page if c['y'] in band), key=lambda c: (-c['y'], c['x'])):
                k = int((c['x'] - (BODY_X + CELL_PAD) + 3) // width)
                if not 0 <= k < ncols:
                    raise CheckError(f'PDF table {caption}: fragment outside the column grid')
                row[k] += c['text']
            if header is None:
                header = row
            elif row == header:      # repeated header on a continuation page
                continue
            else:
                rows.append(row)
    return [header] + rows


# ---- main check ------------------------------------------------------------------------------------------

def run(bindings_path, root=None, pdf_override=None, md_text=None, fragment_hook=None):
    bindings_path = Path(bindings_path)
    spec = json.loads(bindings_path.read_text(encoding='utf-8'))
    root = Path(root) if root else bindings_path.resolve().parents[spec.get('root_levels_up', 1)]
    module_path = root / spec['sources_module']
    loader = importlib.util.spec_from_file_location('report_number_sources', module_path)
    if loader is None:
        raise CheckError(f'cannot load {module_path}')
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    values = module.values(root)
    md_path, pdf_path = root / spec['report']['markdown'], Path(pdf_override) if pdf_override else root / spec['report']['pdf']
    if md_text is None:
        md_text = md_path.read_text(encoding='utf-8')
    if not pdf_path.is_file():
        raise CheckError(f'PDF not found: {pdf_path}')
    frags = pdf_fragments(pdf_path)
    if fragment_hook:
        frags = fragment_hook(frags)
    md_lines = md_text.splitlines()
    md_prose = re.sub(r'\s+', ' ', strip_markup(md_text))
    pdf_text = pdf_prose(frags)
    failures, checked = [], 0
    for other in spec.get('identical_copies', []):      # compared with the committed Markdown file on disk
        checked += 1
        if (root / other).read_text(encoding='utf-8') != md_path.read_text(encoding='utf-8'):
            failures.append({'claim': f'COPY:{other}', 'scope': 'MD', 'reason': 'MD_COPY_DIFFERS', 'detail': f'{other} differs from {spec["report"]["markdown"]}'})
    for table in spec['tables']:
        cols = table['columns']
        md_rows, pdf_rows = md_table(md_lines, table['caption']), pdf_table(frags, table['caption'], len(cols))
        for scope, rows, squashed in (('MD', md_rows, False), ('PDF', pdf_rows, True)):
            if rows is None:
                failures.append({'claim': table['id'], 'scope': scope, 'reason': f'{scope}_TABLE_MISSING', 'detail': table['caption']})
                continue
            for k, name in enumerate(cols):
                checked += 1
                got = rows[0][k] if k < len(rows[0]) else ''
                want = pdfize(name) if scope == 'PDF' else name
                if (squash(got) if squashed else got) != (squash(want) if squashed else want):
                    failures.append({'claim': f'{table["id"]}.header{k}', 'scope': scope, 'reason': f'{scope}_HEADER_MISMATCH',
                                     'detail': f'column {k}: printed {got!r}, expected {want!r}'})
            for row_spec in table['rows']:
                label = row_spec['label']
                key = squash(pdfize(label)) if squashed else label
                match = [r for r in rows[1:] if (squash(r[0]) if squashed else r[0]) == key]
                if len(match) != 1:
                    failures.append({'claim': f'{table["id"]}.{label}', 'scope': scope, 'reason': f'{scope}_ROW_MISSING',
                                     'detail': f'{len(match)} rows labelled {label!r}'})
                    continue
                for cell in row_spec['cells']:
                    checked += 1
                    expect = expected_slots(cell['slots'], values, cell.get('requires', ()))
                    if expect is None:
                        failures += [f for f in condition_false(cell['id']) if f['scope'] == scope]
                        continue
                    failures += compare(scope, cell['id'], match[0][cell['col']], cell['template'], cell['slots'], expect,
                                        True, scope == 'PDF', squashed)
    for claim in spec['prose']:
        expect = expected_slots(claim['slots'], values, claim.get('requires', ()))
        checked += 2
        if expect is None:
            failures += condition_false(claim['id'])
            continue
        for scope, text in (('MD', md_prose), ('PDF', pdf_text)):
            failures += compare(scope, claim['id'], text, claim['template'], claim['slots'], expect, False, scope == 'PDF', False)
    sources = {s: hashlib.sha256((root / s).read_bytes()).hexdigest() for s in spec.get('source_files', [])}
    return {'pass': not failures, 'comparisons': checked, 'claims': len(spec['prose']) + sum(len(r['cells']) for t in spec['tables'] for r in t['rows']),
            'failures': failures, 'markdown': spec['report']['markdown'], 'pdf': str(pdf_path if pdf_override else spec['report']['pdf']),
            'markdown_sha256': hashlib.sha256(md_text.encode('utf-8')).hexdigest(),
            'pdf_sha256': hashlib.sha256(pdf_path.read_bytes()).hexdigest(), 'source_sha256': sources,
            'coverage_note': spec.get('not_bound', [])}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('bindings', type=Path)
    ap.add_argument('--root', type=Path)
    ap.add_argument('--pdf', type=Path, help='check this PDF instead of the one named in the bindings file')
    ap.add_argument('--json', type=Path, help='also write the full result as JSON')
    args = ap.parse_args(argv)
    try:
        result = run(args.bindings, args.root, args.pdf)
    except (CheckError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(json.dumps({'pass': False, 'error': f'{type(exc).__name__}: {exc}', 'scope': 'check could not run; not a pass'}))
        return 2
    for f in result['failures']:
        print(f"FAIL {f['claim']} [{f['reason']}] {f['detail']}")
    print(f"{'PASS' if result['pass'] else 'FAIL'}: {result['claims']} bound claims, {result['comparisons']} comparisons "
          f"across Markdown and PDF, {len(result['failures'])} mismatches")
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return 0 if result['pass'] else 1


if __name__ == '__main__':
    sys.exit(main())
