"""Orchestration controls; these fixtures are not admission/execution evidence."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from runtime import source, source_providers


class ProviderSelection(unittest.TestCase):
    def replay(self, provider_load, joined_load, caller_load=False):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        rows = []
        for ident, name, load in [(1, 'caller', caller_load), (2, 'provider', provider_load)]:
            terminal = root / (name + '.bc')
            terminal.write_bytes(name.encode())
            fields = root / (name + '.fields')
            fields.write_text('function\tbtf_id\toffset\tsize\n' + name + '\t9\t8\t8\n')
            rows.append(dict(id=ident, function=name, ready=True, terminal=str(terminal),
                source=str(terminal), fields=str(fields), verdict=dict(admitted=True,
                    load_verification='admitted' if load else 'verifier_failure')))
        args = SimpleNamespace(work=root/'work', out=root/'out', btf=root/'image',
                               runtime_tools=root/'tools')
        imports = []
        def command(argv, **kwargs):
            if argv[0] == 'llvm-nm-18':
                stdout = 'provider U 0 0\n' if Path(argv[-1]).name == 'caller.bc' else ''
            else:
                imports.append(argv)
                Path(argv[4]).write_bytes(b'joined host fixture')
                stdout = 'compiled_import provider\n'
            return SimpleNamespace(returncode=0, stdout=stdout.encode(), stderr=b'')
        def load(args, row, source, terminal, work, logs, command, authorities):
            self.assertEqual(set(row['component_imports']), {'provider'})
            self.assertEqual(set(authorities), {r['fields'] for r in rows})
            return dict(row, ready=True, terminal=str(terminal))
        def verify(wk, args, candidates):
            return [dict(row, verdict=dict(admitted=joined_load,
                    load_verification='admitted' if joined_load else 'verifier_failure'))
                    for row in candidates]
        with patch.object(source_providers.subprocess, 'run', side_effect=command), \
             patch.object(source, 'load_unit', side_effect=load), \
             patch.object(source, 'verify', side_effect=verify) as checked:
            result = source_providers.link_verified_providers(None, args, rows)
        return rows, result, imports, checked.call_count

    def test_own_body_admission_with_failed_load_is_not_a_provider(self):
        rows, result, imports, checks = self.replay(False, True)
        self.assertEqual(result, rows)
        self.assertEqual((imports, checks), ([], 0))

    def test_linking_a_body_requires_a_fresh_complete_graph_check(self):
        rows, result, imports, checks = self.replay(True, True)
        self.assertEqual(len(imports), 1)
        self.assertEqual(checks, 1)
        self.assertEqual(result[0]['component_imports'], ['provider'])
        self.assertNotEqual(result[0]['terminal'], rows[0]['terminal'])

    def test_failed_graph_retains_previously_admitted_caller(self):
        rows, result, imports, checks = self.replay(True, False, caller_load=True)
        self.assertEqual(len(imports), 1)
        self.assertEqual(checks, 1)
        self.assertEqual(result, rows)

    def test_failed_joined_graph_reports_the_new_stop_for_a_refused_caller(self):
        rows, result, imports, checks = self.replay(True, False)
        self.assertEqual(len(imports), 1)
        self.assertEqual(checks, 1)
        self.assertFalse(source_providers.admitted(result[0]))
        self.assertEqual(result[0]['component_imports'], ['provider'])
        self.assertNotEqual(result[0]['terminal'], rows[0]['terminal'])


if __name__ == '__main__':
    unittest.main()
