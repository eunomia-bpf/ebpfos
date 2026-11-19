"""Result-I/O assertions reused by the existing measurement test node."""
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch

from tools.eval import measure


class MeasurementIOAssertions:
    def _shared_scope_io_contracts(self):
        from tools.eval.whole_image import (scope_body_records, scope_failures,
                                           scope_interval, scope_records, scope_report)
        from tools.eval.whole_image import hint_triage, hub_checks, scope_rank
        from tools.eval.whole_image import kernel_comparison
        from tools.eval.whole_image import (scope_snapshot, scope_native_report,
            scope_callx_report, module_readiness)
        from tools.eval.whole_image import component_census, running_coverage, regression_matrix
        writers = [scope_report.table, scope_records.table,
                   scope_body_records.table, scope_interval.table,
                   scope_snapshot.write, scope_native_report.write,
                   scope_callx_report.write_csv, module_readiness.table, hint_triage.write]
        rows = [dict(name='a,\n"b"', value=2)]
        expected = 'name,value\n"a,\n""b""",2\n'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, writer in enumerate(writers):
                path = root/(str(index)+'.csv')
                writer(path, rows)
                self.assertEqual(path.read_text(), expected)
                with self.assertRaises(ValueError):
                    writer(path, [*rows, dict(name='extra', value=3, unexpected=4)])
                self.assertEqual(path.read_text(), expected)
                if writer is scope_interval.table:
                    writer(path, [])
                    self.assertEqual(path.read_text(), 'observations\n')
                elif writer is module_readiness.table:
                    writer(path, [])
                    self.assertEqual(path.read_text(), 'module\n')
                else:
                    with self.assertRaises(IndexError):
                        writer(path, [])
                    self.assertEqual(path.read_bytes(), b'')
            header = root/'header.csv'
            scope_failures.write(header, [], ['value', 'name'])
            self.assertEqual(header.read_text(), 'value,name\n')
            for writer, error in [(scope_records.table, ValueError),
                                  (scope_body_records.table, AssertionError),
                                  (scope_native_report.write, ValueError),
                                  (scope_callx_report.write_csv, ValueError),
                                  (module_readiness.table, ValueError),
                                  (hint_triage.write, AssertionError)]:
                with self.assertRaises(error):
                    writer(header, [dict(value='x'*1_048_577)])
                self.assertGreater(header.stat().st_size, 1_000_000)
            # The legacy reports use both decimal MB and binary MiB limits.
            for writer in (scope_native_report.write, scope_callx_report.write_csv):
                writer(header, [dict(value='x'*1_000_001)])
            with self.assertRaises(ValueError):
                module_readiness.table(header, [dict(value='x'*1_000_001)])
            for writer in (scope_snapshot.write, hint_triage.write):
                writer(header, rows, [])
                self.assertEqual(header.read_text(), expected)
            module_readiness.table(header, [], [])
            self.assertEqual(header.read_text(), '\n')
            nested = root/'new'/'nested.csv'
            hint_triage.write(nested, rows)
            self.assertEqual(nested.read_text(), expected)
            packed = root/'saved.json.gz'
            value = dict(text='μ', numbers=[1, None, False])
            packed.write_bytes(gzip.compress(json.dumps(value).encode(), mtime=0))
            for reader in (hint_triage.read, hub_checks.read, scope_interval.read,
                           scope_report.packed, scope_rank.read):
                self.assertEqual(reader(packed), value)
            self.assertEqual(kernel_comparison.read(root, packed.name), value)
            # Binary JSON decoding accepts UTF-16; the existing text readers
            # keep their UTF-8 contract rather than silently changing it.
            packed.write_bytes(gzip.compress(json.dumps(value).encode('utf-16'), mtime=0))
            self.assertEqual(hint_triage.read(packed), value)
            with self.assertRaises(UnicodeDecodeError):
                scope_report.packed(packed)
            with self.assertRaises(UnicodeDecodeError):
                scope_rank.read(packed)
            with self.assertRaises(UnicodeDecodeError):
                kernel_comparison.read(root, packed.name)
            packed.write_bytes(gzip.compress(b'{', mtime=0))
            with self.assertRaises(json.JSONDecodeError):
                scope_report.packed(packed)
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.read(packed)
            self.assertIsInstance(pending.exception.__cause__, json.JSONDecodeError)
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.read(root/'absent.json.gz')
            self.assertIsInstance(pending.exception.__cause__, FileNotFoundError)
            for suffix in ('.json', '.gz'):
                source = root/('binary'+suffix)
                data = json.dumps(value).encode('utf-16')
                source.write_bytes(gzip.compress(data, mtime=0) if suffix == '.gz' else data)
                self.assertEqual(component_census.read(str(source)), data)
                self.assertEqual(regression_matrix.read(str(source)), value)
                self.assertEqual(running_coverage.read(source), data.decode(errors='replace'))
                with self.assertRaises(UnicodeDecodeError):
                    measure.read(source)
            source.write_bytes(b'not gzip')
            for reader in (component_census.read, regression_matrix.read, running_coverage.read):
                with self.assertRaises(gzip.BadGzipFile):
                    reader(source)
                with self.assertRaises(FileNotFoundError):
                    reader(root/'missing.gz')
            retained = root/'retained'/'matrix.json.gz'
            regression_matrix.packed(retained, value)
            self.assertEqual(regression_matrix.read(retained), value)
            self.assertGreater(int.from_bytes(retained.read_bytes()[4:8], 'little'), 0)
            scope_interval.packed(retained, value)
            self.assertEqual(retained.read_bytes()[4:8], b'\0'*4)
        self._retained_csv_pages_survive_republication()
        self._shared_packed_output_contracts()
        self._shared_json_lines_contracts()
        self._extra_field_csv_contracts()
        self._buffered_csv_contracts()
        self._partitioned_csv_contracts()

    def _partitioned_csv_contracts(self):
        from tools.common import write_csv_stream
        from tools.eval.whole_image import module_readiness, source_dependency_frontier
        stream = io.StringIO()
        write_csv_stream(stream, [dict(value='a,\n"b"')], ['value'], header=False)
        self.assertEqual(stream.getvalue(), '"a,\n""b"""\n')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            module, source = root/'modules', root/'source'
            module.mkdir(); source.mkdir()
            rows = [dict(value='μ'*240_000), dict(value='y'*480_000)]
            module_readiness.table_parts(module, 'parts', rows)
            source_dependency_frontier.parts(source, 'parts', rows)
            self.assertEqual(sorted(p.name for p in module.iterdir()),
                             ['parts-01.csv', 'parts-02.csv'])
            self.assertEqual(sorted(p.name for p in source.iterdir()), ['parts-01.csv'])
            for path, row in zip(sorted(module.iterdir()), rows):
                self.assertEqual(path.read_bytes(), ('value\n'+row['value']+'\n').encode())
            self.assertEqual((source/'parts-01.csv').read_bytes(),
                             ('value\n'+''.join(row['value']+'\n' for row in rows)).encode())
            oversized = [dict(value='μ'*500_000)]
            with self.assertRaisesRegex(ValueError, 'CSV exceeds 1 MB:'):
                module_readiness.table_parts(module, 'oversized', oversized)
            self.assertGreater((module/'oversized-01.csv').stat().st_size, 1_000_000)
            with self.assertRaisesRegex(ValueError, 'split evidence CSV before publication:'):
                source_dependency_frontier.parts(source, 'oversized', oversized)
            self.assertFalse((source/'oversized-01.csv').exists())

    def _buffered_csv_contracts(self):
        from tools.common import write_csv
        from tools.eval.whole_image import source_dependency_frontier, whole_open
        rows = [dict(name='a,\n"b"', value=2)]
        expected = b'name,value\n"a,\n""b""",2\n'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            direct, buffered = root/'direct.csv', root/'buffered.csv'
            write_csv(direct, rows)
            source_dependency_frontier.write(buffered, rows, [])
            self.assertEqual(direct.read_bytes(), expected)
            self.assertEqual(buffered.read_bytes(), expected)
            self.assertEqual(whole_open.csv_bytes(['name', 'value'], rows), expected)
            self.assertEqual(whole_open.csv_bytes([], []), b'\n')
            with self.assertRaises(TypeError):
                whole_open.csv_bytes(None, rows)
            oversized = [dict(value='μ'*500_000)]
            missing = root/'missing.csv'
            for target in (buffered, missing):
                with self.assertRaisesRegex(ValueError, 'split evidence CSV before publication:'):
                    source_dependency_frontier.write(target, oversized)
                self.assertEqual(buffered.read_bytes(), expected)
                self.assertFalse(missing.exists())
            with self.assertRaisesRegex(ValueError, 'key CSV exceeds 1 MB'):
                whole_open.csv_bytes(['value'], oversized)
            extra = [*rows, dict(name='later', value=3, unexpected=4)]
            buffered.write_bytes(b'prior buffered output')
            with self.assertRaises(ValueError):
                source_dependency_frontier.write(buffered, extra)
            self.assertEqual(buffered.read_bytes(), b'prior buffered output')
            direct.write_bytes(b'prior direct output')
            with self.assertRaises(ValueError):
                write_csv(direct, extra)
            self.assertEqual(direct.read_bytes(), expected)

    def _extra_field_csv_contracts(self):
        from tools.common import write_csv
        from tools.eval.whole_image import scope_saved, scope_ready
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/'saved.csv'
            rows = [dict(name='a,b', hidden='kept in raw')]
            scope_saved.write(path, rows, ['name'])
            self.assertEqual(path.read_text(), 'name\n"a,b"\n')
            with self.assertRaises(ValueError):
                write_csv(path, rows, ['name'])
            self.assertEqual(path.read_text(), 'name\n')
            raw, source, report = (root/name for name in ('raw', 'source', 'report'))
            raw.mkdir(); source.mkdir()
            (raw/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                image={'image.bzImage': 'image'}, compiler=dict(loader='loader'))).encode()))
            (source/'function-debug-names.tsv.gz').write_bytes(gzip.compress(b'f\tf\n'))
            (source/'compilation-only.jsonl.gz').write_bytes(gzip.compress(
                b'null\n{}\n{"id":1,"function":"f"}\n{"id":2,"function":"g"}\n'))
            excluded, selected = root/'excluded.jsonl.gz', root/'selected.jsonl.gz'
            excluded.write_bytes(gzip.compress(b'{"id":2}\n'))
            selected.write_bytes(gzip.compress(b'{"id":1}\n{"id":2}\n'))
            def verified(build, raw, selection, rows, work, **options):
                rows[1].update(own_body_verdict='admitted', rc=0, hidden='original detail')
                return dict(reused=0, fresh_verdicts=1)
            argv = ['scope-ready', '--raw', str(raw), '--source', str(source),
                    '--report', str(report), '--work', str(root/'scratch-data'),
                    '--build', str(root/'prepared-inputs'),
                    '--kernel-build', str(root/'kernel-observation'),
                    '--exclude', str(excluded), '--selection', str(selected)]
            with patch.object(sys, 'argv', argv), \
                    patch.object(scope_ready.runner, 'KERNEL_BUILD', root/'original-kernel'), \
                    patch.object(scope_ready.runner, 'file_path', side_effect=['image', 'loader']), \
                    patch.object(scope_ready, 'ready_objects', return_value=[1]) as ready, \
                    patch.object(scope_ready, 'configure_names'), \
                    patch.object(scope_ready, 'verify', side_effect=verified), \
                    patch.object(scope_ready, 'collect_evidence'):
                scope_ready.main()
            ready.assert_called_once_with(raw/'load-objects', {2}, 128, [1, 2])
            self.assertEqual((report/'functions.csv').read_text(),
                'id,function,compiled,verification,admitted,own_body_verdict,verdict_cached\n'
                '1,f,True,ready,False,admitted,\n')

    def _shared_json_lines_contracts(self):
        from tools.common import json_lines
        from tools.eval.whole_image import (scope_interval, scope_arguments,
                                            scope_context_inventory, scope_rank)
        records = [dict(id='2', function='f', compiled=True, extra='μ'),
                   dict(id='3', function='g', compiled=False)]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root/'records.jsonl.gz'
            data = ''.join(json.dumps(row)+'\n' for row in records).encode()
            path.write_bytes(gzip.compress(data, mtime=0))
            self.assertEqual(scope_interval.rows(path), records)
            self.assertEqual(scope_arguments.read_rows(path, []), records)
            self.assertEqual(scope_arguments.read_rows(path, ['function']),
                             [dict(function='f'), dict(function='g')])
            self.assertEqual(scope_context_inventory.load_rows(path),
                             {int(row['id']): row for row in records})
            self.assertEqual(scope_rank.rows([path]), {int(row['id']):
                {key: row[key] for key in ('id', 'function', 'compiled')} for row in records})
            path.write_bytes(gzip.compress(b'null\n{}\nfalse\n0\n'+data, mtime=0))
            self.assertEqual(scope_context_inventory.load_rows(path),
                             {int(row['id']): row for row in records})
            # A duplicate must be diagnosed before a later malformed record;
            # eager decoding of the complete file would change this outcome.
            path.write_bytes(gzip.compress(data+json.dumps(records[0]).encode()+b'\n{', mtime=0))
            with self.assertRaisesRegex(ValueError, 'duplicate source ID: 2'):
                scope_rank.rows([path])
            path.write_bytes(gzip.compress(json.dumps(records[0]).encode()+b'\n{', mtime=0))
            stream = json_lines(path)
            self.assertEqual(next(stream), records[0])
            with self.assertRaises(json.JSONDecodeError):
                next(stream)
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.rows([path])
            self.assertIsInstance(pending.exception.__cause__, json.JSONDecodeError)
            with self.assertRaises(scope_rank.Pending) as pending:
                scope_rank.rows([root/'missing.gz'])
            self.assertIsInstance(pending.exception.__cause__, FileNotFoundError)
            scope_interval.packed(root/'summary.json.gz', dict(denominator=2, measured=2))
            for name, row in zip(('per-function', 'auxiliary-functions'), records):
                (root/(name+'.jsonl.gz')).write_bytes(gzip.compress(
                    (json.dumps(row)+'\n').encode(), mtime=0))
            self.assertEqual(scope_interval.load_completed_baseline(root,
                {int(row['id']): row for row in records}), {int(row['id']):
                {key: row[key] for key in ('id', 'function', 'compiled')} for row in records})

    def _shared_packed_output_contracts(self):
        # A library consumer must not depend on another report setting sys.path.
        subprocess.run([sys.executable, '-c',
            'import tools.eval.whole_image.component_census; '
            'import tools.eval.whole_image.regression_matrix; '
            'import tools.eval.whole_image.module_readiness; '
            'import tools.eval.whole_image.scope_native_report; '
            'import tools.eval.whole_image.scope_callx_report; '
            'import tools.eval.whole_image.scope_report; '
            'import tools.eval.whole_image.scope_body_records; '
            'import tools.eval.whole_image.kernel_comparison'], cwd=measure.ROOT, check=True)
        from tools.eval.whole_image import (scope_interval, scope_records, scope_body_records,
            hub_checks, component_census, open_image_watch, scope_follow)
        value = dict(z='μ', a=[1, None, False])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, (writer, sorted_keys, parents) in enumerate([
                    (scope_interval.packed, False, True), (scope_records.packed, False, False),
                    (scope_body_records.packed, False, True), (hub_checks.packed, True, True),
                    (open_image_watch.write_packed, True, False), (scope_follow.packed, False, True)]):
                path = root/str(index)/'value.gz'
                if not parents:
                    with self.assertRaises(FileNotFoundError):
                        writer(path, value)
                    self.assertFalse(path.parent.exists())
                    path.parent.mkdir()
                writer(path, value)
                self.assertEqual(path.read_bytes(), gzip.compress(
                    json.dumps(value, sort_keys=sorted_keys).encode(), mtime=0))
                self.assertFalse(path.with_suffix('.tmp').exists())
            data = b'\x00raw\xff\n'
            for index, writer in enumerate((scope_body_records.packed, hub_checks.packed,
                                            component_census.packed)):
                path = root/('binary'+str(index))/'data.gz'
                writer(path, data)
                self.assertEqual(path.read_bytes(), gzip.compress(data, mtime=0))
            with self.assertRaises(TypeError):
                scope_interval.packed(root/'json-only.gz', data)
            component_census.packed(str(root/'string-path.gz'), data)
            self.assertEqual(gzip.decompress((root/'string-path.gz').read_bytes()), data)

    def _retained_csv_pages_survive_republication(self):
        from runtime.measure.measurement import table, table_rows
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            rows = [dict(value=str(index)+'x'*600_000) for index in range(3)]
            table(root, 'rows', rows)
            originals = {p.name: p.read_bytes() for p in root.glob('rows-*.csv')}
            self.assertEqual(len(originals), 3)
            table(root, 'rows', rows)
            self.assertFalse((root/'rows-previous').exists())
            table(root, 'rows', [dict(value='short')])
            self.assertEqual(table_rows(root, 'rows'), [dict(value='short')])
            self.assertEqual({p.name: p.read_bytes() for p in
                             (root/'rows-previous/001').iterdir()}, originals)
            table(root, 'rows', [dict(value='changed')])
            self.assertEqual((root/'rows-previous/002/rows.csv').read_text(), 'value\nshort\n')
            table(root, 'rows', rows)
            self.assertEqual((root/'rows-previous/003/rows.csv').read_text(), 'value\nchanged\n')
            self.assertEqual(table_rows(root, 'rows'), rows)
            with self.assertRaises(ValueError):
                table(root, 'rows', [dict(value='x'*1_000_001)])
            self.assertEqual(table_rows(root, 'rows'), rows)
            self.assertEqual(sorted(p.name for p in (root/'rows-previous').iterdir()),
                             ['001', '002', '003'])

