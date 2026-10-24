"""Native entry aggregation preserves replacement and initcall membership."""
import unittest
import os
import subprocess
import tempfile
import gzip
import json
from unittest.mock import patch
from pathlib import Path
from runtime.native_entries import aggregate_members, source_member, reserve_archive, reservation_sources


class EntryArchives(unittest.TestCase):
    def test_report_includes_secondary_sites_and_keeps_explicit_reservations(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            names = root/'names'
            names.write_text('prior\nmissing\n')
            report = root/'report.json.gz'
            report.write_bytes(gzip.compress(json.dumps(dict(refused=[
                dict(function='missing', status='no_entry_trace_site'),
                dict(function='typed', status='emitted_native_contract_argument_0',
                     obligations=['no_entry_trace_site']),
                dict(function='init', status='outside_live_core_text'),
                dict(function='absent', status='native_symbol')])).encode()))
            with patch('runtime.source_names.source_manifest', return_value=[]) as intake:
                reservation_sources(names, root, root, report)
                intake.assert_called_once_with(['prior', 'missing', 'typed'], root, root)
                intake.reset_mock()
                reservation_sources(None, root, root, report)
                intake.assert_called_once_with(['missing', 'typed'], root, root)

    def test_merge_once_and_keep_original_tu_order(self):
        # Equal TU-local initcall ordinals must remain separate until Linux's
        # selector has been generated; its source archive cannot be aggregated.
        members = ['/base/a.o', '/base/b.o', '/base/c.o', '/base/d.o']
        replacements = ['/base/a.o=/new/a.o', '/base/c.o=/new/c.o',
                        '/base/d.o=/new/d.o', '/base/version.o=/new/version.o']
        combined, ordered = aggregate_members(members, replacements,
            {'/base/a.o', '/base/c.o'}, '/new/reserved.bc')
        self.assertEqual(combined, ['/new/reserved.bc', '/base/b.o', '/new/d.o'])
        self.assertEqual(ordered, ['/new/a.o', '/base/b.o', '/new/c.o', '/new/d.o'])

    def test_absent_selected_member_refuses(self):
        with self.assertRaises(ValueError):
            aggregate_members(['/base/a.o'], [], {'/base/missing.o'}, '/new/reserved.bc')

    def test_kbuild_source_member(self):
        self.assertEqual(str(source_member({'source_command':'kernel/sched/.fair.o.cmd'})),
                         'kernel/sched/fair.o')

    def test_native_archive_keeps_both_tu_local_initcall_ordinals(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base, out = root/'base', root/'out'
            base.mkdir(); out.mkdir()
            def command(label, argv):
                return subprocess.check_output(list(map(str, argv)), stderr=subprocess.PIPE)
            members = []
            for name, result in [('a', 1), ('b', 2), ('c', 3)]:
                source = base/(name+'.c')
                marker = (f'__attribute__((used,section(".initcall6.init..kmod_{name}__0_3_init_{name}"))) '
                          f'static const char __initcall__kmod_{name}__0_3_init_{name}6 = 0;') if name != 'c' else ''
                source.write_text(f'int entry_{name}(void) {{ return {result}; }}\n'+marker)
                obj = base/(name+'.o')
                command('compile', ['clang-18', '-O1', '-g', '-fcf-protection=branch',
                    '-emit-llvm', '-c', source, '-o', obj])
                members.append(obj)
            replacement = base/'new-a.o'
            source = base/'a.c'
            source.write_text(source.read_text().replace('return 1;', 'return 12;'))
            command('recompile', ['clang-18', '-O1', '-g', '-fcf-protection=branch',
                '-emit-llvm', '-c', source, '-o', replacement])
            archive = base/'vmlinux.a'
            command('archive', ['llvm-ar-18', 'cDPrST', archive, *members])
            repository = Path(__file__).resolve().parents[1]
            native, order, remaining = reserve_archive(rows=[
                dict(function='entry_a', source_command='.a.o.cmd'),
                dict(function='entry_b', source_command='.b.o.cmd')], base=base,
                archive=archive, replacements=[str(base/'a.o')+'='+str(replacement)],
                work=root/'entries', out=out,
                helper=repository/'tools/componentizer/native_set', run=command)
            self.assertEqual(remaining, [])
            def initcalls(path):
                return subprocess.check_output(['perl',
                    repository/'kernel/scripts/generate_initcall_order.pl', path.relative_to(root)], text=True, cwd=root,
                    env=dict(os.environ, NM='llvm-nm-18', objtree=str(root), PARALLELISM='1'))
            self.assertEqual(initcalls(order).count('.initcall6.init..'), 2)
            # The merged input really does lose one equal counter if used as
            # the ordering source. This is why the separate archive matters.
            self.assertEqual(initcalls(native).count('.initcall6.init..'), 1)
            driver = root/'driver.c'
            driver.write_text('int entry_a(void),entry_b(void),entry_c(void);'
                'int main(void){return entry_a()+entry_b()+entry_c()!=17;}')
            command('link', ['clang-18', '-fuse-ld=lld', '-flto', driver, '-Wl,--whole-archive', native,
                            '-Wl,--no-whole-archive', '-o', root/'check'])
            command('execute-host', [root/'check'])
            # Reusing the reservation directory with a larger TU set must not
            # retain its formerly separate member alongside the aggregate.
            native, order, _ = reserve_archive(rows=[
                dict(function='entry_'+name, source_command='.'+name+'.o.cmd')
                for name in ('a', 'b', 'c')], base=base, archive=archive,
                replacements=[str(base/'a.o')+'='+str(replacement)],
                work=root/'entries', out=out,
                helper=repository/'tools/componentizer/native_set', run=command)
            self.assertEqual(subprocess.check_output(
                ['llvm-ar-18', 't', native], text=True).splitlines(),
                [str(root/'entries/reserved.bc')])
            command('relink', ['clang-18', '-fuse-ld=lld', '-flto', driver,
                '-Wl,--whole-archive', native, '-Wl,--no-whole-archive', '-o', root/'check'])
            command('execute-host-resumed', [root/'check'])


if __name__ == '__main__':
    unittest.main()
