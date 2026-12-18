"""Deliberate-failure controls for tools/report_binding_check.py on the ED(i) simulation report.

Each control changes one thing and must fail for exactly the intended reason (claim ID plus reason code).
    python -B -m unittest discover -s tools -p test_report_binding_check.py
Needs pypdf. The rendered-PDF control also needs reportlab and Pillow (simulation/requirements-report.txt);
without them that one control is reported as skipped, never as passed.
"""
import contextlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location('report_binding_check', ROOT / 'tools/report_binding_check.py')
rbc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rbc)
BINDINGS = ROOT / 'paper/REPORT-NUMBER-BINDINGS.json'
MD = ROOT / 'paper/SIMULATION-PILOT.md'


def reasons(result):
    return {(f['claim'], f['reason']) for f in result['failures']}


def mutate(old, new):
    text = MD.read_text(encoding='utf-8')
    if text.count(old) != 1:
        raise AssertionError(f'control target not unique: {old!r}')
    return text.replace(old, new)


class BindingControls(unittest.TestCase):
    def test_clean_report_passes(self):
        result = rbc.run(BINDINGS)
        self.assertTrue(result['pass'], result['failures'])
        self.assertEqual(result['claims'], 65)

    def test_new_table_cell_corruption(self):
        md = mutate('| all | 21 | 607/618 (98.2%) | 10 |', '| all | 21 | 607/618 (99.2%) | 10 |')
        self.assertEqual(reasons(rbc.run(BINDINGS, md_text=md)), {('T4.all.statuses', 'MD_CELL_MISMATCH:p')})

    def test_denominator_swap(self):
        md = mutate('| typed | 7 | 203/205 (99.0%) | 4 |', '| typed | 7 | 203/236 (99.0%) | 4 |')
        self.assertEqual(reasons(rbc.run(BINDINGS, md_text=md)), {('T4.typed.statuses', 'MD_CELL_MISMATCH:t')})

    def test_row_label_swap(self):
        md = mutate('| typed | 7 | 203/205 (99.0%) | 4 |\n| handwriting-font | 8 | 231/236 (97.9%) | 3 |',
                    '| handwriting-font | 7 | 203/205 (99.0%) | 4 |\n| typed | 8 | 231/236 (97.9%) | 3 |')
        want = set()
        for k in ('typed', 'handwriting'):
            want |= {(f'T4.{k}.n', 'MD_CELL_MISMATCH:n'), (f'T4.{k}.exact', 'MD_CELL_MISMATCH:e')}
            want |= {(f'T4.{k}.statuses', f'MD_CELL_MISMATCH:{slot}') for slot in 'ctp'}
        self.assertEqual(reasons(rbc.run(BINDINGS, md_text=md)), want)

    def test_column_header_swap(self):
        md = mutate('| Condition | Contract-passing calendars | Statuses correct | Exact calendars |',
                    '| Condition | Exact calendars | Statuses correct | Contract-passing calendars |')
        self.assertEqual(reasons(rbc.run(BINDINGS, md_text=md)), {('T4.header1', 'MD_HEADER_MISMATCH'), ('T4.header3', 'MD_HEADER_MISMATCH')})

    def test_prose_number_corruption(self):
        md = mutate('607 of 618 statuses', '608 of 618 statuses')
        self.assertEqual(reasons(rbc.run(BINDINGS, md_text=md)), {('P06', 'MD_PROSE_MISMATCH:sc')})

    def test_prose_label_swap(self):
        md = mutate('Exact recovery was 4/12 typed, 3/12 handwriting-font', 'Exact recovery was 4/12 handwriting-font, 3/12 typed')
        self.assertEqual(reasons(rbc.run(BINDINGS, md_text=md)), {('P03', 'MD_PROSE_MISSING')})

    def test_pdf_only_discrepancy_in_extracted_text(self):
        def hook(frags):
            hit = [f for f in frags if f['text'].strip() == '203/205 (99.0%)']
            self.assertEqual(len(hit), 1)
            hit[0]['text'] = '203/205 (99.9%)'
            return frags
        self.assertEqual(reasons(rbc.run(BINDINGS, fragment_hook=hook)), {('T4.typed.statuses', 'PDF_CELL_MISMATCH:p')})

    def test_pdf_only_discrepancy_in_rendered_pdf(self):
        try:
            import reportlab  # noqa: F401
        except ImportError:
            self.skipTest('reportlab not installed: rendered-PDF control not run (not a pass)')
        _r = importlib.util.spec_from_file_location('render_report', ROOT / 'simulation/render_report.py')
        render = importlib.util.module_from_spec(_r)
        _r.loader.exec_module(render)
        with tempfile.TemporaryDirectory() as tmp:
            paper = Path(tmp) / 'paper'
            paper.mkdir()
            shutil.copytree(ROOT / 'simulation/results', Path(tmp) / 'simulation/results')
            bad = paper / 'bad.md'
            bad.write_text(mutate('| typed | 7 | 203/205 (99.0%) | 4 |', '| typed | 7 | 203/205 (99.9%) | 4 |'), encoding='utf-8')
            render.build(bad, paper / 'bad.pdf')
            result = rbc.run(BINDINGS, pdf_override=paper / 'bad.pdf')
        self.assertEqual(reasons(result), {('T4.typed.statuses', 'PDF_CELL_MISMATCH:p')})

    def _temp_root(self, tmp):
        for rel in ('paper/SIMULATION-PILOT.md', 'paper/SIMULATION-PILOT.pdf', 'paper/REPORT-NUMBER-BINDINGS.json',
                    'docs/SIMULATION-STUDY.md', 'simulation/report_number_sources.py'):
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / rel, tmp / rel)
        for rel in json.loads(BINDINGS.read_text(encoding='utf-8'))['source_files'] + ['simulation/gold']:
            src, dst = ROOT / rel, tmp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst) if src.is_dir() else shutil.copy2(src, dst)

    def test_source_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self._temp_root(tmp)
            scores_path = tmp / 'simulation/results/SCORES.json'
            scores = json.loads(scores_path.read_text(encoding='utf-8'))
            scores['conditions']['typed']['status_correct'] += 1
            scores_path.write_text(json.dumps(scores), encoding='utf-8')
            result = rbc.run(tmp / 'paper/REPORT-NUMBER-BINDINGS.json')
        self.assertEqual(reasons(result), {('T2.typed.statuses', 'MD_CELL_MISMATCH:n'), ('T2.typed.statuses', 'PDF_CELL_MISMATCH:n')})

    def test_duplicate_report_copy_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self._temp_root(tmp)
            copy = tmp / 'docs/SIMULATION-STUDY.md'
            copy.write_text(copy.read_text(encoding='utf-8') + '\n', encoding='utf-8')
            result = rbc.run(tmp / 'paper/REPORT-NUMBER-BINDINGS.json')
        self.assertEqual(reasons(result), {('COPY:docs/SIMULATION-STUDY.md', 'MD_COPY_DIFFERS')})

    def test_missing_pdf_fails_closed(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = rbc.main([str(BINDINGS), '--pdf', str(ROOT / 'paper/does-not-exist.pdf')])
        self.assertEqual(code, 2)


if __name__ == '__main__':
    unittest.main()
