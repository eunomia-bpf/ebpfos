"""Counts use original definitions and failed evidence stays unknown."""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.eval import cli, measure


class Measurement(unittest.TestCase):
    def test_ladder_resolves_all_configs_before_building_each_own_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);work=p/'build';inputs=p/'inputs';events=[]
            config=dict(work=str(work),inputs=str(inputs),source='source',raw='raw',rungs=[
                dict(name=name,fragment='fragment',commands={'native':['native',name]})
                for name in ['minimal','network']])
            path=p/'ladder.json';path.write_text(json.dumps(config))
            def execute(raw,stage,argv,**options):
                events.append(stage)
                if stage.endswith('-config'):
                    work.mkdir(exist_ok=True);(work/'.config').write_text(stage)
                elif stage.endswith('-native'):
                    target=inputs/stage.removesuffix('-native')
                    (target/'inventory').mkdir()
                    (target/'inventory/functions-0.tsv').write_text('id\tfunction\tsource\n0\tf\tf.c\n')
            with patch.object(measure,'ROOT',p),patch.object(measure,'run_step',side_effect=execute), \
                    patch.object(measure,'image_definitions',side_effect=[
                        [dict(id='0',function='small',source='s.c')],
                        [dict(id='0',function='large',source='l.c'),dict(id='1',function='other',source='l.c')]]):
                self.assertEqual(measure.prepare_ladder(path),0)
            self.assertEqual(events[:2],['minimal-config','network-config'])
            self.assertEqual(json.loads((inputs/'minimal/preparation.json').read_text())['definitions'],1)
            self.assertEqual(json.loads((inputs/'network/preparation.json').read_text())['definitions'],2)

    def test_interrupted_input_read_retains_the_attempt_for_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            with patch.object(measure,'table',side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):
                    measure.measure(dict(definitions='missing'),p/'today.csv',p/'raw',completed=['A1'])
            receipt=json.loads((p/'today/result.json').read_text())
            self.assertEqual(receipt['status'],'running')
            self.assertEqual(receipt['raw'],str(p/'raw'))
            self.assertEqual(receipt['completed_items'],['A1'])

    def test_original_definitions_exclude_aliases_and_generated_helpers(self):
        definitions = [dict(id='1', function='one'), dict(id='2', function='two')]
        compiled = {name: dict(compiled=True) for name in ('one', 'two', 'gone')}
        tiers = [dict(function='one', tier='verified'), dict(function='two', tier='trusted'),
                 dict(function='alias', tier='verified'), dict(function='helper', tier='verified')]
        rows = list(measure.definition_rows(definitions, compiled, tiers, {}, booted=True))
        summary = {r['metric']: r['value'] for r in measure.summary_rows(rows, 'passed')}
        self.assertEqual(summary['definitions'], 2)
        self.assertEqual(summary['compiled'], 2)
        self.assertEqual(summary['running_ebpf_from_boot'], 2)
        self.assertEqual(summary['verified'], 1)
        self.assertEqual(summary['native'], 0)
        self.assertEqual(summary['live_replaceable'], '')

    def test_missing_image_placement_keeps_running_and_native_totals_unknown(self):
        rows = list(measure.definition_rows([dict(id='0',function='f')],
                    dict(f=dict(compiled=True)), [], {}, booted=True))
        self.assertEqual(rows[0]['tier'], 'unknown')
        summary = {r['metric']:r['value'] for r in measure.summary_rows(rows,'passed')}
        for name in ('running_ebpf_from_boot','verified','native'):
            self.assertEqual(summary[name], '')

    def test_failed_boot_and_missing_compile_receipt_are_unknown(self):
        rows = list(measure.definition_rows([dict(id='0', function='f')], {},
                    [dict(function='f', tier='verified')], {}))
        self.assertEqual(rows[0]['tier'], 'unknown')
        summary = {r['metric']: r['value'] for r in measure.summary_rows(rows, 'failed')}
        for name in ('compiled', 'running_ebpf_from_boot', 'verified', 'live_replaceable', 'native'):
            self.assertEqual(summary[name], '')

    def test_native_causes_and_explicit_mapping(self):
        definitions = [dict(id='0', function='f', native_entry='real_f'), dict(id='1', function='g')]
        compiled = dict(f=dict(compiled=False, compiler_stage='codegen'), g=dict(compiled=True))
        tiers = [dict(function='real_f', tier='native'), dict(function='g', tier='native')]
        rows = list(measure.definition_rows(definitions, compiled, tiers,
                    dict(g='jit_errno_95'), booted=True, live={'f'}))
        self.assertEqual([r['cause'] for r in rows], ['compiler:codegen', 'jit_errno_95'])
        self.assertEqual([r['live_replaceable'] for r in rows], [0, 0])
        mismatch = list(measure.definition_rows([dict(id='0', function='f', source_mismatch=True)],
                        dict(f=dict(compiled=True)), [dict(function='f', tier='verified')], {}, booted=True))[0]
        self.assertEqual(mismatch['tier'], 'unknown')
        self.assertEqual(mismatch['compiled'], '')
        self.assertEqual(mismatch['verified'], '')

    def test_nested_context_failure_survives_a_trusted_load_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'old.csv').write_text('function\nf\nmissing\n')
            (p/'functions').write_text(json.dumps(dict(function='f', tier='native'))+'\n')
            failure = dict(failure_class='unresolved_symbol', verified_failure=dict(
                failure_class='program_context', diagnostic="func 'f' size 1 must be 8"))
            (p/'components').write_text(json.dumps(dict(members=['f'], failure=failure))+'\n')
            result = measure.compare_diagnostics(dict(old_bindings=p/'old.csv',
                component_functions=p/'functions', components=p/'components'), p)
            self.assertEqual(result['program_context_functions'], 1)
            self.assertEqual(result['old_component_tiers'], dict(native=1, absent=1))

    def test_failed_link_writes_unknown_counts_and_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'census/rows').mkdir(parents=True)
            (p/'census/rows/0.json.gz').write_bytes(gzip.compress(json.dumps(
                dict(function='f', compiled=True)).encode()))
            config = dict(definitions=str(p/'definitions.tsv'), census=str(p/'census'), link={}, native_vmlinux='native')
            with patch.object(measure, 'image_definitions', return_value=[dict(id='0',function='f')]), \
                    patch.object(measure, 'run_step', side_effect=[None,RuntimeError('real linker failure')]):
                self.assertEqual(measure.measure(config, p/'daily.csv', p/'raw'), 1)
            rows = list(csv.DictReader((p/'daily.csv').open()))
            self.assertEqual(next(r for r in rows if r['metric']=='verified')['value'], '')
            self.assertIn('real linker failure', (p/'daily/analysis.md').read_text())

    def test_cli_forwards_measure_arguments_and_exit(self):
        with patch.object(measure, 'main', return_value=1) as handler:
            self.assertEqual(cli.main(['measure', '--config', 'a b.json']), 1)
            handler.assert_called_once_with(['--config', 'a b.json'])

    def test_success_calls_shared_export_link_and_kvm_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'census/rows').mkdir(parents=True)
            (p/'census/rows/0.json.gz').write_bytes(gzip.compress(json.dumps(
                dict(function='f', compiled=False, compiler_stage='codegen')).encode()))
            config = dict(definitions=str(p/'definitions.tsv'), census=str(p/'census'),
                          export=dict(files='files.json'), link=dict(manifest='manifest.json'),
                          native_vmlinux='native',boot=dict(aot_vmlinux='aot'))
            with patch.object(measure, 'image_definitions',return_value=[dict(id='0',function='f')]), \
                    patch.object(measure, 'image_tiers',return_value=[dict(function='f',tier='trusted')]) as tiers, \
                    patch.object(measure, 'compare_stderr'), \
                    patch.object(measure, 'run_step') as run:
                self.assertEqual(measure.measure(config, p/'daily.csv', p/'raw'), 0)
            self.assertEqual([c.args[2][2] for c in run.call_args_list if c.args[2][1]=='-m'],
                             ['tools.aot.census_export', 'tools.aot.build', 'tools.aot.boot'])
            row = next(r for r in csv.DictReader((p/'daily.csv').open()) if r['record']=='function')
            self.assertEqual(row['tier'], 'trusted')
            self.assertEqual(row['verified'], '0')
            self.assertEqual(row['compiled'], '1')
            self.assertEqual(row['compiler_cause'], '')
            tiers.assert_called_once_with('aot')

    def test_tiers_come_from_the_linked_elf_table(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            text = 'function,tier\nf,verified\ng,trusted\nh,native\n'
            (p/'image.c').write_text(
                'const char __ebpfos_aot_tiers_start[] = '+json.dumps(text)+';\n'
                '__asm__(".globl __ebpfos_aot_tiers_end\\n.set __ebpfos_aot_tiers_end, '
                '__ebpfos_aot_tiers_start + '+str(len(text))+'");\n'
                'void f(void) {}\n')
            subprocess.run(['clang-18', '-nostdlib', '-no-pie', '-Wl,-e,f',
                            str(p/'image.c'), '-o', str(p/'image')], check=True)
            self.assertEqual(measure.image_tiers(p/'image'), [
                dict(function='f',tier='verified'), dict(function='g',tier='trusted'),
                dict(function='h',tier='native')])

    def test_daily_limit_keeps_failed_status_and_new_done_item_triggers_run(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'docs').mkdir()
            (p/'docs/implementation.md').write_text('| A1 | **Done.** | X |\n')
            (p/'config.json').write_text('{}')
            date = measure.datetime.now(measure.timezone.utc).strftime('%Y-%m-%d')
            prior = p/'out'/date
            prior.mkdir(parents=True)
            (prior/'result.json').write_text(json.dumps(dict(status='failed',
                completed_items=['A1'], timestamp='1')))
            argv = ['--config', str(p/'config.json'), '--out', str(p/'out')]
            with patch.object(measure, 'ROOT', p), patch.object(measure, 'measure', return_value=0) as run:
                self.assertEqual(measure.main(argv), 1)
                run.assert_not_called()
                (p/'docs/implementation.md').write_text('| A1 | **Done.** | X |\n| A2 | **Done.** | X |\n')
                self.assertEqual(measure.main(argv), 0)
                self.assertEqual(run.call_args.args[1].name, date+'-02.csv')

    def test_dwarf_resolves_abstract_origins_and_excludes_assembly(self):
        text = '''0x0000000c: DW_TAG_compile_unit
  DW_AT_language (DW_LANG_C11)
0x00000020:   DW_TAG_subprogram
  DW_AT_name ("real")
  DW_AT_decl_file ("kernel/file.c")
0x00000030:   DW_TAG_subprogram
  DW_AT_low_pc (0xffffffff81000100)
  DW_AT_abstract_origin (0x00000020 "real")
0x00000040: DW_TAG_compile_unit
  DW_AT_language (DW_LANG_Mips_Assembler)
0x00000050:   DW_TAG_subprogram
  DW_AT_low_pc (0xffffffff81000200)
  DW_AT_name ("assembly")
  DW_AT_decl_file ("kernel/entry.S")
'''
        rows = measure.dwarf_definitions(text.splitlines())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['name'], 'real')
        self.assertEqual(rows[0]['address'], 0xffffffff81000100)

    def test_stderr_difference_fails_the_output_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            for arm, data in [('native', b''), ('aot', b'unexpected error\n')]:
                place = p/('00-'+arm)
                place.mkdir()
                (place/'busybox.stderr.gz').write_bytes(gzip.compress(data))
            with self.assertRaisesRegex(RuntimeError, 'stderr mismatch'):
                measure.compare_stderr(dict(cycles=1, workloads=[dict(name='busybox')]), p)
            rows = list(csv.DictReader((p/'stderr-comparison.csv').open()))
            self.assertEqual(rows[0]['matched'], '0')

    def test_resume_after_midnight_uses_the_saved_attempt(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'docs').mkdir()
            (p/'docs/implementation.md').write_text('')
            (p/'config.json').write_text('{"current":true}')
            prior = p/'out/2000-01-01'
            prior.mkdir(parents=True)
            (prior/'config.json').write_text('{"saved":true}')
            (prior/'result.json').write_text(json.dumps(dict(status='failed',
                completed_items=['A1'], timestamp='2000-01-01',raw=str(p/'raw'))))
            with patch.object(measure, 'ROOT', p), patch.object(measure, 'measure', return_value=1) as run:
                self.assertEqual(measure.main(['--config',str(p/'config.json'),
                    '--out',str(p/'out'),'--resume']),1)
                self.assertEqual(run.call_args.args[0],dict(saved=True))
                self.assertEqual(run.call_args.args[1],p/'out/2000-01-01.csv')
                self.assertTrue(run.call_args.kwargs['resume'])

    def test_configuration_rungs_have_separate_reports_and_scheduling(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'docs').mkdir()
            (p/'docs/implementation.md').write_text('')
            date = measure.datetime.now(measure.timezone.utc).strftime('%Y-%m-%d')
            prior = p/'out/rungs/minimal'/date
            prior.mkdir(parents=True)
            (prior/'result.json').write_text(json.dumps(dict(status='passed',
                completed_items=[], timestamp='1')))
            config = p/'config.json'
            config.write_text('{"native_vmlinux":"network-elf","definitions":"network-c.tsv"}')
            argv=['--config',str(config),'--out',str(p/'out')]
            with patch.object(measure,'ROOT',p), patch.object(measure,'measure',return_value=0) as run:
                self.assertEqual(measure.main(argv+['--rung','minimal']),0)
                run.assert_not_called()
                self.assertEqual(measure.main(argv+['--rung','network']),0)
                recipe,output,raw=run.call_args.args
                self.assertEqual(recipe['native_vmlinux'],'network-elf')
                self.assertEqual(recipe['definitions'],'network-c.tsv')
                self.assertEqual(recipe['measurement_rung'],'network')
                self.assertEqual(output,p/'out/rungs/network'/(date+'.csv'))
                self.assertEqual(raw,p/'results'/('measure-network-'+date))


if __name__ == '__main__':
    unittest.main()
