"""Counts use original definitions and failed evidence stays unknown."""
import csv
from collections import Counter
import gzip
import io
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.eval import measure
from tools.eval.test_measure_io import MeasurementIOAssertions


class Measurement(MeasurementIOAssertions, unittest.TestCase):
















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

        # Refusal classes use every page of one image's definition report.
        # The base page carries functions too; an older run must not leak in.
        from tools.eval.refusals import trusted_definitions, refusal_histogram
        with tempfile.TemporaryDirectory() as directory:
            tree = Path(directory)
            (tree/'inputs').mkdir()
            (tree/'inputs/measurement.json').write_text(json.dumps(dict(measurement_rung='isolation')))
            stage = tree/'measure/rungs/isolation/current/stages'
            stage.mkdir(parents=True)
            fields = 'record,function,tier\n'
            (stage/'aot-boot.csv').write_text(fields+'function,first,trusted\n')
            (stage/'aot-boot-001.csv').write_text(fields+'function,second,trusted\nfunction,admitted,verified\n')
            old = stage.parent.parent/'old/stages'
            old.mkdir(parents=True)
            (old/'aot-boot.csv').write_text(fields+'function,obsolete,trusted\n')
            import os
            os.utime(old/'aot-boot.csv', ns=(1, 1))
            unrelated = tree/'measure/rungs/other/newest/stages'
            unrelated.mkdir(parents=True)
            (unrelated/'aot-boot.csv').write_text(fields+'function,wrong_configuration,trusted\n')
            (stage.parent/'result.json').write_text(json.dumps(dict(timestamp='2026-11-12T09:21:00+00:00')))
            (old.parent/'result.json').write_text(json.dumps(dict(timestamp='2026-11-12T07:40:00+00:00')))
            # Republishing an old receipt makes its files newer, while the
            # most recent image remains the same measured cohort.
            os.utime(old/'aot-boot.csv', ns=(2_000_000_000_000_000_000,)*2)
            names = trusted_definitions(tree)
            self.assertEqual(names, {'first', 'second'})
            published = tree/'published'
            newer = published/'experiments/measure/rungs/isolation/latest/stages'
            newer.mkdir(parents=True)
            (newer/'aot-boot.csv').write_text(fields+'function,latest,trusted\n')
            (newer.parent/'result.json').write_text(json.dumps(dict(timestamp='2026-11-12T09:30:00+00:00')))
            os.utime(newer/'aot-boot.csv', ns=(1,1))
            with patch('tools.eval.refusals.ROOT', published):
                self.assertEqual(trusted_definitions(tree), {'latest'})
            exports = tree/'inputs/export/batch-000/objects'
            exports.mkdir(parents=True)
            cause = dict(cause="R1 invalid mem access 'scalar'", **{'class': 'pointer_provenance'})
            (exports/'manifest.json').write_text(json.dumps([
                dict(function=name, tier='trusted', verifier_rejection=cause)
                for name in ('first', 'second', 'second__batch_000_entry_2', 'admitted')]))
            classes, _ = refusal_histogram(tree, tree/'classes.csv', names)
            self.assertEqual(sum(row['definitions'] for row in classes), 2)
            from tools.eval.refusals import classify_loads
            import io
            loads = io.StringIO()
            writer = csv.DictWriter(loads, ['function', 'tier', 'rejection'])
            writer.writeheader()
            diagnostic = 'program of this type cannot use helper bpf_unspec#0'
            writer.writerow(dict(function='first', tier='trusted', rejection=(
                "func#0 relies on verifier option C; name='d_invalidate'\n"+
                diagnostic+'\nverification time 454 usec\nstack depth 0\n')))
            raw = tree/'loads.csv.gz'
            raw.write_bytes(gzip.compress(loads.getvalue().encode()))
            entries, causes = classify_loads(raw)
            self.assertEqual(entries, {'trusted': 1})
            self.assertEqual(causes, [('first', diagnostic)])
            records = tree/'raw/verification-kvm/batch-000/run/objects'
            records.mkdir(parents=True)
            (records/'loads.csv.gz').write_bytes(raw.read_bytes())
            classes, _ = refusal_histogram(tree, tree/'classes.csv', names)
            self.assertEqual({row['class']: row['definitions'] for row in classes},
                             {'other': 1, 'pointer_provenance': 1})

        from tools.eval.refusals import assembly_template_rows, assembly_family_ranking, native_call_site
        log = ('Validating first() func#0...\n0: R1=scalar()\n'
               'Validating second() func#1...\n80: R1=scalar()\n83: (85) call unknown#976\n')
        symbols = [(1, 'first', 1, 0, 64), (2, 'second', 2, 16, 32)]
        self.assertEqual(native_call_site(log, '83', 976, symbols, {(2, 40)}),
                         dict(logged_function='second', relative_pc=3, same_relative_pc=True))
        self.assertIs(native_call_site(log, '83', 976, symbols, {(1, 40), (2, 32)})['same_relative_pc'], False)
        self.assertEqual(native_call_site(log, '83', 0, symbols, {(2, 40)})['same_relative_pc'], '')
        self.assertEqual(native_call_site('', '83', 976, symbols, {(2, 40)})['same_relative_pc'], '')
        self.assertIs(native_call_site('Validating first() func#0...\n0: (85) call unknown#0',
                                       '0', 0, symbols, {(1, 0)})['same_relative_pc'], True)
        document = dict(templates=[
            dict(asm='', constraints='~{memory}', opcodes=[], status='decoded',
                 function_names=['first'], function_sites=dict(first=2)),
            dict(asm='cli', constraints='', opcodes=['CLI'], status='decoded',
                 function_names=['first','second','admitted'],
                 function_sites=dict(first=2,second=1,admitted=9)),
            dict(asm='unparsed', constraints='', opcodes=[], status='MC parse failed',
                 function_names=['second'], function_sites=dict(second=4))])
        forms, definitions, signatures = assembly_template_rows(document, {'first','second','missing'})
        self.assertEqual(sorted(row['sites'] for row in forms), [2,3,4])
        self.assertEqual(sum(row['definitions'] for row in signatures), 3)
        self.assertEqual({row['function']: row['status'] for row in definitions},
                         dict(first='decoded', second='partial_decode', missing='no_source_form'))
        template_ranks, opcode_ranks = assembly_family_ranking(forms, definitions, [
            dict(function='first', first_diagnostic='cannot use helper bpf_unspec#0')])
        self.assertEqual(opcode_ranks, [dict(opcode='CLI', incident_definitions=2,
                                          sole_family_candidates=1, final_unspec_candidates=1)])
        self.assertEqual(template_ranks[0]['sole_family_candidates'], 1)
        self.assertEqual(template_ranks[0]['final_unspec_candidates'], 1)
        # Retained compiled Source supplies proof priorities independently of
        # a load census; failed compilation rows and absent forms stay distinct.
        from tools.eval.refusals import assembly_template_report
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            document.update(unique_expansions=2, decode_workers=2,
                            families=[dict(opcode='CLI', function_names=['first','second','admitted'])])
            (p/'inline.json').write_text(json.dumps(document))
            (p/'compilation.json').write_text(json.dumps([
                dict(function='first', stage='compiled'),
                dict(function='admitted', stage='compiled'),
                dict(function='missing', stage='compiled'),
                dict(function='second', stage='codegen')]))
            receipt = assembly_template_report(p, p/'inline.json', None, p/'report',
                                               compilation=p/'compilation.json')
            self.assertEqual(receipt['compiled_definitions'], 3)
            self.assertEqual(receipt['no_source_form'], 1)
            self.assertIsNone(receipt['census'])
            self.assertEqual(list(csv.DictReader((p/'report/family-ranking.csv').open())),
                             [dict(family='CLI', definitions='2')])

    def test_current_aot_compiler_receipts_distinguish_backend_and_pipeline_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            (p/'compilation.json').write_text(json.dumps([
                dict(function='emitted',stage='compiled',error=''),
                dict(function='backend',stage='codegen',error='LLVM ERROR: Cannot select'),
                dict(function='unattempted',stage='source',error='missing source input')]))
            compiled=measure.compiler_rows(p)
            rows=list(measure.definition_rows([dict(id=name,function=name) for name in compiled],
                      compiled,[],{}))
            by_name={row['function']:row for row in rows}
            self.assertEqual(by_name['emitted']['compiled'],1)
            self.assertEqual(by_name['backend']['compiled'],0)
            self.assertEqual(by_name['unattempted']['compiled'],'')
            self.assertIn('unsupported LLVM opcode',by_name['backend']['compiler_cause'])

    def test_build_verdicts_are_published_before_boot_and_survive_boot_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled')]))
            (p/'loads.csv').write_text('function,load_tier\nf,verified\n')
            config=dict(staged=True,definitions=str(p/'definitions.tsv'),census=str(p),
                        native_vmlinux='native',verification_records=str(p/'loads.csv'),
                        boot=dict(aot_vmlinux='aot'))
            def step(raw,stage,*args,**kwargs):
                if stage=='boot':
                    checkpoint=p/'today/stages/verification.csv'
                    summary={r['metric']:r['value'] for r in csv.DictReader(checkpoint.open()) if r['record']=='summary'}
                    self.assertEqual(summary['verified'],'1')
                    self.assertEqual(summary['running_ebpf_from_boot'],'')
                    raise RuntimeError('boot unavailable')
            with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step):
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),1)
            self.assertTrue((p/'today/stages/compilation.csv').exists())
            self.assertTrue((p/'today/stages/verification/result.json').exists())

    def test_verifier_rejection_is_trusted_before_boot_and_backend_failure_is_native(self):
        definitions=[dict(id=n,function=n) for n in ['good','trusted','backend']]
        compiled={n:dict(compiled=n!='backend',compiler_stage='codegen') for n in ['good','trusted','backend']}
        rows=list(measure.definition_rows(definitions,compiled,[dict(function='good',tier='verified'),
                  dict(function='trusted',tier='trusted')],{},admitted=True))
        self.assertEqual([r['tier'] for r in rows],['verified','trusted','native'])
        summary={r['metric']:r['value'] for r in measure.summary_rows(rows,'verified')}
        self.assertEqual(summary['verified'],1)
        self.assertEqual(summary['native'],1)
        self.assertEqual(summary['running_ebpf_from_boot'],'')
        self.assertEqual(summary['live_replaceable'],'')

        # The normal-load census has no trusted retry or workload boot. A
        # failed/incomplete attempt contributes zero accepted programs while
        # its tier remains unknown; an absent attempt stays unknown entirely.
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            fields=['function','status','first_error_class','first_diagnostic']
            with (p/'entries.csv').open('w') as stream:
                writer=csv.DictWriter(stream,fields);writer.writeheader()
                for name,status in [('good','verified'),('trusted','rejected'),
                                    ('pending','incomplete'),('transport','load_infrastructure')]:
                    writer.writerow(dict(function=name,status=status,first_error_class=status,
                                         first_diagnostic='last rejection' if status=='rejected' else ''))
            evidence=measure.verification_rows(dict(verification_census=str(p)))
            definitions=[dict(id=n,function=n) for n in ('good','trusted','pending','transport')]
            compiled={n['function']:dict(compiled=True) for n in definitions}
            observed=list(measure.definition_rows(definitions,compiled,evidence,{},admitted=True))
            self.assertEqual([r['verified'] for r in observed],[1,0,0,0])
            self.assertEqual([r['tier'] for r in observed],['verified','trusted','unknown','unknown'])
            self.assertEqual(observed[1]['cause'],'last rejection')
            totals={r['metric']:r['value'] for r in measure.summary_rows(observed,'passed')}
            self.assertEqual(totals['verified'],1)
            self.assertEqual([totals[k] for k in ('running_ebpf_from_boot','native','live_replaceable')],['','',''])
            missing=list(measure.definition_rows([dict(id='missing',function='missing')],
                         {},[],{},admitted=True))
            self.assertEqual(missing[0]['verified'],'')
            partial={r['metric']:r['value'] for r in measure.summary_rows(observed+missing,'passed')}
            self.assertEqual(partial['verified'],1)
            self.assertEqual([partial[k] for k in ('compiled','running_ebpf_from_boot','native')],['','',''])
            absent={r['metric']:r['value'] for r in measure.summary_rows(missing,'passed')}
            self.assertEqual(absent['verified'],'')
            from tools.eval.refusals import refusal_histogram
            histogram,_=refusal_histogram(p,p/'histogram.csv',{'trusted'},census=p)
            self.assertEqual(sum(r['definitions'] for r in histogram),1)
            # An explicit normal census must win over unrelated image loads.
            image=p/'raw/verification-kvm/batch-000/run/objects'
            image.mkdir(parents=True)
            (image/'loads.csv.gz').write_bytes(gzip.compress(
                b'function,tier,rejection\nimage_only,trusted,wrong image cause\n'))
            report=p/'cli-histogram.csv'
            result=subprocess.run([sys.executable,'-m','tools.eval.refusals',
                '--tree',str(p),'--census',str(p),'--out',str(report)],
                text=True,capture_output=True,check=True)
            recorded=list(csv.DictReader(report.open()))
            self.assertEqual([(r['class'],r['definitions'],r['top_cause']) for r in recorded],
                             [('rejected','1','last rejection')])
            self.assertIn('unknown 2',result.stdout)
            description=report.with_suffix('.md').read_text()
            self.assertIn(str(p/'entries.csv'),description)
            self.assertNotIn('image_only',description)
            missing=list(measure.definition_rows([dict(id='absent',function='absent')],
                         {'absent':dict(compiled=True)},evidence,{},admitted=True))
            self.assertEqual(missing[0]['verified'],'')

    def test_census_verdicts_are_joined_to_the_plan_the_census_measured(self):
        # A relink after a kernel fast-forward renumbers LTO local-name copies
        # (`audit_cb.23342` becomes `.23343`), so the live image's DWARF no
        # longer names the definitions a retained census answered. The census
        # states its own plan; a name join to another image would drop every
        # renamed copy and report it unknown.
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            batch=p/'batch-000';batch.mkdir()
            (batch/'image.tsv').write_text(
                'object-0.o\taudit_cb.23343\taudit_cb.23343\tauto\tframes-0.tsv\n'
                'object-1.o\tgone\tgone\tauto\tframes-1.tsv\n'
                + 'object-2.o\twide\twide\tauto\tframes-2.tsv\t0\ttable\n')
            (batch/'files.json').write_text(json.dumps({'object-0.o': 'custom.o'}))
            (batch/'command.json').write_text(json.dumps([
                '--syscall-loader', '--load-cpu-seconds', '60', '--verifier-log-level', '2',
                '--memory-mib', '6144']))
            original = [dict(object=f'object-{i}.o', program=name, function=name,
                             status=status, first_error_class=status, native_sequence=False,
                             batch='batch-000', bodies=1)
                        for i, (name, status) in enumerate([('audit_cb.23343', 'incomplete'),
                                                            ('gone', 'rejected'), ('wide', 'budget_exceeded')])]
            (p/'diagnostics.json').write_text(json.dumps(original))
            (p/'progress.json').write_text(json.dumps(dict(complete=True, planned_batches=1,
                                                          completed_batches=['batch-000'], rows=3,
                                                          kernel_image=dict(path=str(p/'inputs/native.bzImage')))))
            (p/'inputs/export').mkdir(parents=True)
            (p/'inputs/export/manifest.json').write_text('[]')
            (p/'reference.json').write_text('[]')
            (p/'previous').mkdir()
            (p/'previous/accepted.json').write_text('[]')
            (p/'receipt.json').write_text(json.dumps(dict(
                target_export_manifest=str(p/'reference.json'), previous_census=str(p/'previous'))))
            def replay(argv):
                retry = Path(argv[argv.index('--output')+1])
                self.assertEqual(json.loads(Path(argv[argv.index('--files')+1]).read_text())['object-0.o'],
                                 'custom.o')
                (retry/'progress.json').write_text(json.dumps(dict(complete=False)))
                (retry/'kernel.config').write_text('')
                (retry/'diagnostics.json').write_text(json.dumps([
                    dict(r, status='verified', first_error_class='verified', batch='batch-123') for r in original]))
                return 0
            with patch.object(subprocess, 'call', side_effect=replay) as launch:
                for _ in range(2):
                    self.assertEqual(measure.measurement_main(['--retry-census', directory]), 0)
            argv, = launch.call_args.args
            combined, _ = p.glob('retry-*/combined')
            receipt = json.loads((combined/'receipt.json').read_text())
            self.assertEqual(receipt['target_export_manifest'], str(p/'reference.json'))
            self.assertEqual(receipt['previous_census'], str(p/'previous'))
            self.assertEqual(argv[argv.index('--load-jobs')+1], '1')
            self.assertEqual(argv[argv.index('--load-cpu-seconds')+1], '60')
            self.assertEqual(argv[argv.index('--retry-census')+1], directory)
            self.assertEqual(argv[argv.index('--batch-size')+1], '1')
            self.assertEqual(argv[argv.index('--memory-mib')+1], '12288')
            self.assertIn('--syscall-loader', argv)
            self.assertNotIn('--constant-pools', argv)
            self.assertEqual(argv[argv.index('--verifier-log-level')+1], '2')
            self.assertEqual(measure.census_definitions(combined), measure.census_definitions(p))
            self.assertEqual([(r['batch'], r['status']) for r in measure.table(combined/'entries.csv')],
                             [('batch-000', s) for s in ('verified', 'rejected', 'budget_exceeded')])
            self.assertEqual(json.loads((p/'diagnostics.json').read_text()), original)
            # The whole-image retry uses a stable output path. It must also
            # leave the original commands and pool ordinals usable for replay.
            prepared = p/'inputs/prepared/export'
            prepared.mkdir(parents=True)
            (prepared/'files.json').write_text(json.dumps({'object-0.o': 'other.o'}))
            common = ['--tree', directory, '--out', directory, '--jobs', '2']
            with patch.object(subprocess, 'call', return_value=0) as launch:
                self.assertEqual(measure.verified_census([*common, '--prepared', directory]), 0)
                argv, = launch.call_args.args
                self.assertEqual(Path(argv[argv.index('--files')+1]), p/'inputs/export/files.json')
                self.assertEqual(Path(argv[argv.index('--constant-pools')+1]), p/'inputs/export/pools.json')
                self.assertNotIn('--baseline-manifest', argv)
                self.assertEqual(argv[argv.index('--batch-size')+1], '16')
                plan = p/'inputs/export/image.tsv'
                numbers = list(range(320, 0, -10)) + [1000]
                plan.write_text(''.join(f'object-0_{n}.o\tf{n}\tf{n}\tauto\t-\n' for n in numbers))
                self.assertEqual(measure.verified_census([*common, '--prepared', directory]), 0)
                argv, = launch.call_args.args
                span = int(argv[argv.index('--batch-size')+1])
                self.assertEqual(span, 160)
                self.assertEqual(sorted(Counter(n//span for n in numbers).values()), [1, 1, 15, 16])
                plan.write_text('object-0_19.o\tf\tf\nobject-0_910.o\tg\tg\n')
                self.assertEqual(measure.prepared_batch_span(plan), 911)
                plan.write_text(''.join(f'object-0_{n}.o\tf\tf\n' for n in range(17)))
                self.assertEqual(measure.prepared_batch_span(plan), 16)
                plan.write_text((batch/'image.tsv').read_text())
                self.assertEqual(measure.prepared_batch_span(plan), 16)
            (batch/'command.json').write_text(json.dumps([
                '--verify-only', '--constant-pools', 'pools.json', '--load-cpu-seconds', '42']))
            (batch/'pools.json').write_text(json.dumps({'entry-2': 'table.o'}))
            with patch('sys.stdout', new_callable=io.StringIO) as preview:
                self.assertEqual(measure.verified_census([*common, '--retry', '--dry-run']), 0)
            self.assertFalse((p/'retry').exists())
            with patch.object(subprocess, 'call', side_effect=replay) as launch:
                self.assertEqual(measure.verified_census([*common, '--retry']), 0)
                argv, = launch.call_args.args
                self.assertEqual(argv, json.loads(preview.getvalue()))
                self.assertEqual(argv[argv.index('--jobs')+1], '2')
                self.assertEqual(argv[argv.index('--load-cpu-seconds')+1], '42')
                self.assertEqual(json.loads(Path(argv[argv.index('--constant-pools')+1]).read_text()),
                                 {'entry-2': 'table.o'})
            checkpoint = p/'combined'
            for name in ('receipt.json', 'diagnostics.json', 'progress.json'):
                self.assertEqual(json.loads((checkpoint/name).read_text()),
                                 json.loads((combined/name).read_text()))
            plan = measure.replay_inputs(checkpoint, [batch.name], p/'checkpoint-plan')
            self.assertEqual(plan['load_cpu_seconds'], '42')
            self.assertEqual(json.loads(plan['constant_pools'].read_text()), {'entry-2': 'table.o'})
            self.assertEqual(json.loads(plan['files'].read_text())['object-0.o'], 'custom.o')
            # Sharing a guest for missing symbols must neither coalesce
            # interrupted proofs nor drop answers from either retry.
            cases = [dict(r) for r in original]
            cases[1].update(status='load_infrastructure', load_error=-2)
            (checkpoint/'diagnostics.json').write_text(json.dumps(cases))
            progress = json.loads((checkpoint/'progress.json').read_text())
            (checkpoint/'progress.json').write_text(json.dumps(dict(progress, complete=True)))
            def split_replay(argv):
                output = Path(argv[argv.index('--output')+1])
                selection = Path(argv[argv.index('--retry-census')+1])
                selected = json.loads((selection/'diagnostics.json').read_text())
                isolated = argv[argv.index('--batch-size')+1] == '1'
                self.assertEqual(selected, [cases[0] if isolated else cases[1]])
                self.assertEqual(argv[argv.index('--load-cpu-seconds')+1], '42')
                output.mkdir(exist_ok=True)
                replay(argv)
                (output/'progress.json').write_text(json.dumps(dict(complete=isolated)))
                (output/'diagnostics.json').write_text(json.dumps([dict(selected[0], status='verified')]))
                return 0
            with patch.object(subprocess, 'call', side_effect=split_replay) as launch:
                self.assertEqual(measure.retry_census(checkpoint, checkpoint=True), 0)
                self.assertEqual(launch.call_count, 2)
            result = checkpoint/'combined'
            self.assertEqual([r['status'] for r in measure.table(result/'entries.csv')],
                             ['verified', 'verified', 'budget_exceeded'])
            self.assertFalse(json.loads((result/'progress.json').read_text())['complete'])
            from tools.eval.whole_image.tiers import project_census_remainder
            summary = project_census_remainder('sample', combined, p/'report')
            self.assertEqual(summary['batches'], dict(complete=False, planned=1, collected=1))
            self.assertEqual(summary['remaining_entries'], 1)
            with (p/'entries.csv').open('w') as stream:
                writer=csv.DictWriter(stream,['function','status','first_error_class','first_diagnostic'])
                writer.writeheader()
                for name,status in [('audit_cb.23343','verified'),('gone','rejected')]:
                    writer.writerow(dict(function=name,status=status,first_error_class=status,first_diagnostic=''))
            self.assertEqual([row['function'] for row in measure.census_definitions(p)],
                             ['audit_cb.23343','gone','wide'])
            self.assertEqual(measure.census_definitions(p)[2]['object'],'object-2.o')
            evidence=measure.verification_rows(dict(verification_census=str(p)))
            rows=list(measure.definition_rows(measure.census_definitions(p),{},evidence,{},admitted=True))
            self.assertEqual([(row['id'],row['tier']) for row in rows],
                             [('audit_cb.23343','verified'),('gone','trusted'),('wide','unknown')])
            totals={row['metric']:row['value'] for row in measure.summary_rows(rows,'passed')}
            self.assertEqual(totals['definitions'],3)
            self.assertEqual(totals['verified'],1)

            with patch.object(subprocess, 'call', side_effect=replay) as launch:
                self.assertEqual(measure.retry_census(p, log_space=True), 0)
                launch.assert_not_called()
                cases = [dict(r, diagnostic_scope='normal', load_error=-28) for r in original]
                cases[1].update(status='incomplete', diagnostic_scope='private_prototypes')
                cases[2].update(status='incomplete', load_error=-13)
                (p/'receipt.json').write_text(json.dumps(dict(target_export_manifest=None)))
                (batch/'command.json').write_text(json.dumps([
                    '--verify-only', '--load-cpu-seconds', '60', '--memory-mib', '6144']))
                (p/'diagnostics.json').write_text(json.dumps(cases))
                self.assertEqual(measure.measurement_main(['--retry-log-space', directory]), 0)
                argv, = launch.call_args.args
                selection = Path(argv[argv.index('--retry-census')+1])
                self.assertEqual(json.loads((selection/'diagnostics.json').read_text()), [cases[0]])
                result = selection.parent/'combined'
                self.assertIsNone(json.loads((result/'receipt.json').read_text())['code_bytes'])
                self.assertEqual(json.loads((result/'diagnostics.json').read_text())[1:], cases[1:])
                self.assertEqual(argv[argv.index('--verifier-log-level')+1], '0')
                self.assertEqual(argv[argv.index('--load-cpu-seconds')+1], '60')
                self.assertEqual(argv[argv.index('--memory-mib')+1], '6144')
                for case in cases:
                    case.update(diagnostic_scope='normal_userspace_syscall', syscall_executed=True,
                                load_error=-28, log_level=4, direct_load_ambiguous=False)
                cases[1].update(direct_load_ambiguous=True)
                cases[2].update(log_level=0)
                (p/'diagnostics.json').write_text(json.dumps(cases))
                self.assertEqual(measure.retry_census(p, log_space=True), 0)
                argv, = launch.call_args.args
                selection = Path(argv[argv.index('--retry-census')+1])
                self.assertEqual(json.loads((selection/'diagnostics.json').read_text()), [cases[0]])
                self.assertEqual(argv[argv.index('--verifier-log-level')+1], '0')
                (p/'diagnostics.json').write_text(json.dumps(original))

            # A private prototype run stays diagnostic. Pool numbering starts
            # at zero again in the second batch of the selected plan.
            extra = p/'batch-001'
            extra.mkdir()
            (extra/'image.tsv').write_text('next.o\tnext\tnext\tauto\tnext.tsv\n')
            (extra/'files.json').write_text(json.dumps({'next.o': 'another.o'}))
            for folder in (batch, extra):
                (folder/'command.json').write_text(json.dumps([
                    '--private-prototypes', '--constant-pools', 'pools.json', '--load-cpu-seconds', '42']))
                (folder/'pools.json').write_text(json.dumps({'entry-0': folder.name}))
            progress = json.loads((p/'progress.json').read_text())
            progress.update(planned_batches=2, completed_batches=[batch.name, extra.name])
            (p/'progress.json').write_text(json.dumps(progress))
            (p/'previous/diagnostics.json').write_text(json.dumps(original))
            (p/'receipt.json').write_text(json.dumps(dict(control_census=str(p/'previous'))))
            with patch.object(subprocess, 'call', side_effect=replay) as launch:
                self.assertEqual(measure.retry_census(p), 0)
            argv, = launch.call_args.args
            self.assertIn('--private-prototypes', argv)
            self.assertEqual(argv[argv.index('--load-cpu-seconds')+1], '42')
            self.assertEqual(json.loads(Path(argv[argv.index('--constant-pools')+1]).read_text()),
                             {'entry-0': batch.name, 'entry-3': extra.name})
            private = Path(argv[argv.index('--output')+1])/'combined'
            self.assertEqual(json.loads((private/'accepted.json').read_text()), [])
            self.assertFalse(json.loads((private/'receipt.json').read_text())['accepted_set_published'])
            self.assertEqual(json.loads((private/'receipt.json').read_text())['control_census'], str(p/'previous'))
            again = measure.replay_inputs(private, progress['completed_batches'], p/'again')
            self.assertTrue(again['private_prototypes'])
            self.assertEqual(json.loads(again['files'].read_text())['next.o'], 'another.o')
            self.assertEqual(json.loads(again['constant_pools'].read_text()),
                             {'entry-0': batch.name, 'entry-3': extra.name})

    def test_runtime_path_counts_publication_only_after_shared_workload_comparison(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled')]))
            (p/'preparation.json').write_text(json.dumps(dict(inventory=[str(p/'definitions.tsv')])))
            (p/'files.json').write_text(json.dumps({'object.o':'/source/body.o','frames.tsv':'/source/frames.tsv'}))
            config=dict(staged=True,definitions_manifest=str(p/'preparation.json'),census=str(p),native_vmlinux='native',runtime=dict(cycles=1,files_manifest=str(p/'files.json')))
            load=dict(target='f',program_id=7,target_btf_id=42,
                      publication=dict(mechanism='entry_link',published=True,restored=True))
            scope=dict(source_copy=dict(holder='f',target='f',observed=True),
                       source_copy_coverage=dict(required=[dict(holder='f',target='f')],gaps=[]))
            def step(raw,stage,*args,**kwargs):
                if stage=='runtime':
                    forwarded=json.loads((raw/'runtime.json').read_text())
                    self.assertEqual(forwarded['files'],{'image/object.o':'/source/body.o','image/frames.tsv':'/source/frames.tsv'})
                    folder=raw/'runtime/linked';folder.mkdir(parents=True,exist_ok=True)
                    receipt=dict(returncode=0,functions=[dict(function='f',tier='trusted',copies=[dict(load=load,scope_record=scope)])])
                    (folder/'tiers.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode()))
            with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step),patch.object(measure,'compare_stderr') as comparison:
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),0)
                self.assertTrue(comparison.call_args.kwargs['runtime'])
                self.assertEqual(comparison.call_args.args[1],p/'raw/runtime')
            rows=list(csv.DictReader((p/'today/stages/runtime.csv').open()))
            self.assertEqual(next(r['value'] for r in rows if r['metric']=='running_ebpf_runtime'),'1')
            self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'1')
            for damaged in ('restored','mechanism','program_id','target_btf_id'):
                with self.subTest(damaged=damaged):
                    invalid={**load,'publication':dict(load['publication'])}
                    if damaged in invalid['publication']:
                        invalid['publication'][damaged]=False if damaged=='restored' else 'unrecognized'
                    else:
                        invalid[damaged]=0
                    original=load
                    load=invalid
                    with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step),patch.object(measure,'compare_stderr'):
                        self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),0)
                    rows=list(csv.DictReader((p/'today/stages/runtime.csv').open()))
                    self.assertEqual(next(r['value'] for r in rows if r['metric']=='running_ebpf_runtime'),'1')
                    self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'')
                    load=original
            complete=scope
            for damaged in ({}, dict(source_copy=complete['source_copy']),
                            dict(source_copy_coverage=complete['source_copy_coverage']),
                            dict(complete,source_copy=dict(complete['source_copy'],observed=False)),
                            dict(complete,source_copy=dict(complete['source_copy'],target='wrong')),
                            dict(complete,source_copy_coverage=dict(required=[],gaps=[]))):
                scope=damaged
                with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step),patch.object(measure,'compare_stderr'):
                    self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),0)
                rows=list(csv.DictReader((p/'today/stages/runtime.csv').open()))
                # A source-copy gap is a reported fact, not a gate on the label
                # (2a73bec755 relaxed the three coverage gates); the cause names
                # the gap and the copy still counts as replaced.
                self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'1')
                failed=next(r for r in rows if r['record']=='function')
                self.assertTrue(failed['live_cause'])
                self.assertEqual(next(r['value'] for r in rows if r['metric']=='running_ebpf_runtime'),'1')
            scope=complete

    def test_runtime_failure_does_not_suppress_aot_and_sets_command_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled')]))
            config=dict(staged=True,definitions=str(p/'definitions.tsv'),census=str(p),native_vmlinux='native',runtime={},boot=dict(aot_vmlinux='aot'))
            config['runtime']=dict(cycles=1)
            def step(raw,stage,*args,**kwargs):
                if stage=='runtime':raise RuntimeError('runtime publication unsupported')
            with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]),patch.object(measure,'run_step',side_effect=step) as run,patch.object(measure,'compare_stderr'),patch.object(measure,'image_tiers',return_value=[dict(function='f',tier='trusted')]):
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),1)
                self.assertIn('boot',[c.args[1] for c in run.call_args_list])
            receipt=json.loads((p/'today/result.json').read_text())
            self.assertEqual(receipt['status'],'passed')
            self.assertEqual(receipt['runtime_status'],'failed')

    def test_mixed_runtime_receipt_keeps_the_healthy_siblings_evidence(self):
        # The loader carries on past an object that fails to load and writes the
        # healthy entries' publication and restoration into the same receipt
        # (33111e3a39). A nonzero aggregate returncode must not blank
        # every row: the broken definition names its own errno, its restored
        # sibling keeps its live number, and the stage says it failed.
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'definitions.tsv').write_text('id\tfunction\n0\tf\n1\tg\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled'),
                                                         dict(function='g',stage='compiled')]))
            (p/'preparation.json').write_text(json.dumps(dict(inventory=[str(p/'definitions.tsv')])))
            (p/'files.json').write_text(json.dumps({'object.o':'/source/body.o'}))
            config=dict(staged=True,definitions_manifest=str(p/'preparation.json'),census=str(p),
                native_vmlinux='native',runtime=dict(cycles=1,files_manifest=str(p/'files.json')))
            scope=dict(source_copy=dict(holder='f',target='f',observed=True),
                       source_copy_coverage=dict(required=[dict(holder='f',target='f')],gaps=[]))
            healthy=dict(load=dict(target='f',program_id=3,target_btf_id=42,load_error=0,
                target_binding=dict(error=0),
                publication=dict(mechanism='entry_link',published=True,restored=True)),scope_record=scope)
            broken=dict(load=dict(target='g',program_id=0,target_btf_id=0,load_error=-4001,
                target_binding=None,publication=None),scope_record=None)
            def step(raw,stage,*args,**kwargs):
                if stage=='runtime':
                    folder=raw/'runtime/linked';folder.mkdir(parents=True,exist_ok=True)
                    receipt=dict(returncode=-4001,linked_entries=1,restored_entries=1,
                        publication_attempted=True,publication_error=0,restoration_error=0,
                        functions=[dict(function='f',tier='trusted',copies=[healthy]),
                                   dict(function='g',tier='pipeline_bug',copies=[broken])])
                    (folder/'tiers.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode()))
            definitions=[dict(id='0',function='f'),dict(id='1',function='g')]
            with patch.object(measure,'image_definitions',return_value=definitions), \
                 patch.object(measure,'run_step',side_effect=step),patch.object(measure,'compare_stderr'):
                self.assertEqual(measure.measure(config,p/'mixed.csv',p/'raw'),1)
            rows=list(csv.DictReader((p/'mixed/stages/runtime.csv').open()))
            summary={r['metric']:r['value'] for r in rows if r['record']=='summary'}
            per_function={r['function']:r for r in rows if r['record']=='function'}
            # One definition has no evidence, so the running total is
            # unknown; the healthy sibling still counts on its own row.
            self.assertEqual(summary['running_ebpf_runtime'],'')
            self.assertEqual(per_function['f']['running_ebpf'],'1')
            self.assertEqual(summary['live_replaceable'],'1')
            self.assertEqual(summary['verified'],'')
            self.assertEqual(per_function['f']['live_replaceable'],'1')
            self.assertEqual(per_function['g']['live_replaceable'],'')
            self.assertEqual(per_function['g']['tier'],'unknown')
            self.assertIn('load_error:-4001',per_function['g']['live_cause'])
            self.assertIn('returncode=-4001',per_function['g']['live_cause'])
            self.assertNotIn('returncode=-4001',per_function['f']['live_cause'])
            receipt=json.loads((p/'mixed/result.json').read_text())
            self.assertEqual((receipt['status'],receipt['runtime_status']),('passed','failed'))
            stage=json.loads((p/'mixed/stages/runtime/result.json').read_text())
            self.assertEqual(stage['status'],'failed')
            self.assertIn('returncode=-4001',stage['error'])

    def test_live_records_require_every_copy_restore_and_matching_outputs_and_images(self):
        # A retained transaction names functions, not reusable export ordinals.
        # The old ordinal now holds a different function after a config change.
        from tools.eval.live_transaction import replay_batches
        with tempfile.TemporaryDirectory() as directory:
            prior = Path(directory)/'work-original'
            prior.mkdir()
            (prior/'image.tsv').write_text('old.o\told_entry\tf\tauto\told.tsv\n')
            current = [('new', ['old.o\tg\tg\tauto\tother.tsv',
                                'new.o\tnew_entry\tf\tauto\tnew.tsv'],
                        {'old.o': '/current/g.o', 'other.tsv': '/current/g.tsv',
                         'new.o': '/current/f.o', 'new.tsv': '/current/f.tsv'})]
            self.assertEqual(replay_batches(current, [prior]), [
                ('original', ['new.o\tnew_entry\tf\tauto\tnew.tsv'],
                 {'new.o': '/current/f.o', 'new.tsv': '/current/f.tsv'})])
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)
            def put(path,data):
                target=raw/path;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(gzip.compress(data if isinstance(data,bytes) else json.dumps(data).encode()))
            put('boot/00-native-command.json.gz',dict(image='native'))
            put('boot/00-aot-command.json.gz',dict(image='aot'))
            for arm,image in [('native','native'),('aot-view','aot')]:
                put('live/'+arm+'/run-command.json.gz',dict(image=image))
                put('live/'+arm+'/run/launch.rc.gz',b'0\n')
                put('live/'+arm+'/run/during.bin.gz',b'different-prefix!'+b'source output')
                put('live/'+arm+'/run/during.stderr.gz',b'')
            publication=dict(mechanism='kernel_rule',published=True,restored=True)
            load=dict(target='f',program_id=7,target_btf_id=42,publication=publication)
            def covered(copies):
                for copy in copies:
                    copy['scope_record']=dict(source_copy=dict(holder='f',target='f',observed=True,candidate_only=False))
                copies[0]['scope_record']['source_copy_coverage']=dict(required=[dict(holder='f',target='f')],gaps=[],
                    baseline=dict(inline_input_coverage=dict(expected_frontend=1,observed_frontend=1,expected_lto=1,observed_lto=1,consumed_pairs=2,gaps=[])))
                return copies
            receipt=dict(returncode=0,functions=[dict(function='f',tier='trusted',
                copies=covered([dict(load=load),dict(load=dict(load,publication=dict(publication,restored=False)))]))])
            put('live/aot-view/run/transaction.json.gz',receipt)
            spec=dict(native_arm='native',outputs=[dict(file='during.bin',offset=17),dict(file='during.stderr')])
            definitions=[dict(id='f',function='f'),dict(id='n',function='n')]
            args=(spec,raw,'aot-view',raw/'boot/00-aot-command.json.gz',definitions)
            tiers,live,error=measure.replacement_rows(*args)
            self.assertEqual(error,'')
            self.assertEqual([r['tier'] for r in tiers],['trusted','native'])
            self.assertEqual(live,{'f':dict(value='',cause='restoration_not_completed')})
            rows=list(measure.definition_rows(definitions,{},[dict(function='f',tier='trusted'),dict(function='n',tier='native')],{},booted=True,live=live))
            self.assertEqual([r['live_replaceable'] for r in rows],['',''])
            self.assertEqual([r['live_cause'] for r in rows],['restoration_not_completed','missing_same_image_transaction_receipt'])
            missing=list(measure.definition_rows([dict(id='g',function='g')],{},
                [dict(function='g',tier='trusted')],{},booted=True,live=live))
            self.assertEqual(missing[0]['live_replaceable'],'')
            self.assertEqual(missing[0]['live_cause'],'missing_same_image_transaction_receipt')
            self.assertEqual(next(r['value'] for r in measure.summary_rows(rows+missing,'passed')
                                 if r['metric']=='live_replaceable'),'')
            receipt['functions'][0]['copies'][1]['load']['publication']['restored']=True
            put('live/aot-view/run/transaction.json.gz',receipt)
            self.assertEqual(measure.replacement_rows(*args)[1],{'f':dict(value=1,cause='')})
            coverage=receipt['functions'][0]['copies'][0]['scope_record']['source_copy_coverage']
            coverage['required'].append(dict(holder='other_holder',target='other_target'))
            put('live/aot-view/run/transaction.json.gz',receipt)
            self.assertIn('required_holder_copy_mismatch',measure.replacement_rows(*args)[1]['f']['cause'])
            coverage['required'].pop()
            baseline=coverage['baseline']
            capture=baseline['inline_input_coverage']
            # Optimizer-input retention is raw evidence, not another publication verdict.
            for evidence in (None, {}, dict(baseline,inline_input_coverage=dict(capture,expected_lto=2)),
                             dict(baseline,inline_record_failures=['unretained optimizer remarks'])):
                if evidence is None:
                    coverage.pop('baseline',None)
                else:
                    coverage['baseline']=evidence
                put('live/aot-view/run/transaction.json.gz',receipt)
                saved=(raw/'live/aot-view/run/transaction.json.gz').read_bytes()
                self.assertEqual(measure.replacement_rows(*args)[1],{'f':dict(value=1,cause='')})
                self.assertEqual((raw/'live/aot-view/run/transaction.json.gz').read_bytes(),saved)
            coverage['baseline']=baseline
            receipt['functions'][0]['copies'].append({})
            put('live/aot-view/run/transaction.json.gz',receipt)
            self.assertEqual(measure.replacement_rows(*args)[0][0]['tier'],'unknown')
            self.assertEqual(measure.replacement_rows(*args)[1],{'f':dict(value='',cause='missing_load_record;missing_source_copy_binding')})
            receipt['functions'][0]['copies']=covered([dict(load=dict(load,publication=None))])
            put('live/aot-view/run/transaction.json.gz',receipt)
            self.assertEqual(measure.replacement_rows(*args)[1],{'f':dict(value='',cause='missing_publication_record')})
            candidate=dict(load=dict(load,publication=None),scope_record=dict(
                source_copy=dict(holder='f',target='f',observed=True,candidate_only=True),
                source_copy_coverage=dict(required=[dict(holder='holder',target='target')],gaps=[],
                    baseline=dict(inline_input_coverage=dict(expected_frontend=1,observed_frontend=1,expected_lto=1,
                        observed_lto=1,consumed_pairs=2,gaps=[])))))
            active=dict(load=dict(load,target='target'),scope_record=dict(source_copy=dict(
                holder='holder',target='target',observed=True,candidate_only=False)))
            self.assertEqual(measure.publication_outcome(dict(copies=[candidate,active])),
                             (True,dict(value=1,cause='')))
            unbound=measure.publication_outcome(dict(copies=[candidate]))[1]
            self.assertEqual(unbound['value'],'')
            self.assertIn('required_holder_copy_mismatch',unbound['cause'])
            retired=dict(reason='retired_init_text',load=dict(load,publication=None))
            mixed=dict(function='f',copies=covered([retired,dict(load=load)]))
            self.assertEqual(measure.publication_outcome(mixed),(True,dict(value=1,cause='')))
            mixed['copies']=covered([retired])
            self.assertEqual(measure.publication_outcome(mixed),(False,dict(value=0,cause='retired_init_text')))
            missing_init=dict(reason='retired_init_text',load=dict(load,program_id=0,publication=None))
            mixed['copies']=covered([retired,missing_init])
            self.assertEqual(measure.publication_outcome(mixed),
                             (False,dict(value='',cause='missing_loaded_program_id')))
            mixed['copies']=covered([retired,dict(load=dict(load,publication=None))])
            self.assertEqual(measure.publication_outcome(mixed),
                             (False,dict(value='',cause='missing_publication_record')))
            receipt.update(returncode=-2,publication_error=-2,restoration_error=0)
            put('live/aot-view/run/transaction.json.gz',receipt)
            receipt['functions'][0]['copies']=[
                dict(load=dict(load,publication=None,target_binding=dict(error=-2))),
                dict(load=dict(load,publication=None,target_binding=None))]
            put('live/aot-view/run/transaction.json.gz',receipt)
            failed_tiers,failed,error=measure.replacement_rows(*args)
            self.assertIn('publication_error=-2, restoration_error=0',error)
            self.assertEqual(failed['f']['value'],'')
            self.assertIn('target_binding_error:-2',failed['f']['cause'])
            self.assertIn('missing_publication_record',failed['f']['cause'])
            # A definition with no copy record under a reported failure has no
            # evidence; the runtime baseline of a definition the transaction
            # never named is still its native body.
            self.assertEqual([row['tier'] for row in failed_tiers],['unknown','native'])
            # The loader carries on past a failed object and keeps its healthy
            # siblings' answers in one mixed receipt (33111e3a39).
            receipt.update(returncode=-4001,publication_error=0,restoration_error=0)
            receipt['functions']=[
                dict(function='f',tier='pipeline_bug',copies=covered([dict(load=dict(
                    target='f',program_id=0,target_btf_id=0,load_error=-4001,publication=None))])),
                dict(function='g',tier='trusted',copies=covered([dict(load=dict(load,target='g'))]))]
            put('live/aot-view/run/transaction.json.gz',receipt)
            mixed_args=(*args[:4],[dict(id='f',function='f'),dict(id='g',function='g'),
                                   dict(id='n',function='n')])
            mixed_tiers,mixed,error=measure.replacement_rows(*mixed_args)
            self.assertIn('returncode=-4001',error)
            self.assertEqual({row['function']:row['tier'] for row in mixed_tiers},
                             {'f':'unknown','g':'trusted','n':'native'})
            self.assertEqual(mixed['g']['value'],1)
            self.assertEqual(mixed['f']['value'],'')
            # The batch-level failure lands on the definition it cost, and the
            # restored sibling keeps its own verdict without it.
            self.assertIn('load_error:-4001',mixed['f']['cause'])
            self.assertIn('returncode=-4001',mixed['f']['cause'])
            self.assertNotIn('returncode=-4001',mixed['g']['cause'])
            receipt['returncode']=0
            put('live/aot-view/run/transaction.json.gz',receipt)
            put('live/aot-view/run/during.stderr.gz',b'workload warning')
            measure.replacement_rows(*args)
            self.assertIn('0', (raw/'live/aot-view/measurement-comparison.csv').read_text())
            put('live/aot-view/run-command.json.gz',dict(image='another-image'))
            measure.replacement_rows(*args)
            put('live/aot-view/run-command.json.gz',dict(image='aot'))
            put('live/native/run-command.json.gz',dict(image='another-native'))
            measure.replacement_rows(*args)

    def test_live_stage_preserves_boot_result_and_reports_paths_independently(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            config=dict(staged=True,definitions=str(p/'definitions.tsv'),census=str(p),
                native_vmlinux='native',boot=dict(aot_vmlinux='aot'),live=dict(command=['existing-control'],
                    outputs=[],arms=dict(runtime='runtime-view',aot='aot-view')))
            def evidence(spec,raw,arm,*args):
                if arm=='runtime-view':raise FileNotFoundError('workload stderr missing')
                return [dict(function='f',tier='trusted')],{'f':dict(value=1,cause='')},''
            def step(raw,stage,*args,**kwargs):
                if stage=='live':raise RuntimeError('live exited 1')
            with patch.object(measure,'run_step',side_effect=step),patch.object(measure,'compare_stderr'), \
                 patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]), \
                 patch.object(measure,'image_tiers',return_value=[dict(function='f',tier='trusted')]), \
                 patch.object(measure,'replacement_rows',side_effect=evidence):
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),1)
            result=json.loads((p/'today/result.json').read_text())
            self.assertEqual((result['status'],result['live_status'],result['runtime_status']),('passed','passed','failed'))
            rows=list(csv.DictReader((p/'today.csv').open()))
            self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'1')
            rows=list(csv.DictReader((p/'today/stages/aot-boot.csv').open()))
            self.assertEqual(next(r['value'] for r in rows if r['metric']=='live_replaceable'),'')
            # An unevidenced legacy name list cannot replace the missing transaction.
            (p/'names.csv').write_text('function\nf\n')
            config.pop('live')
            config['live_replacements']=str(p/'names.csv')
            with patch.object(measure,'run_step'),patch.object(measure,'compare_stderr'), \
                 patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]), \
                 patch.object(measure,'image_tiers',return_value=[dict(function='f',tier='trusted')]):
                self.assertEqual(measure.measure(config,p/'legacy.csv',p/'legacy-raw'),0)
            legacy=list(csv.DictReader((p/'legacy.csv').open()))
            self.assertEqual(next(r['value'] for r in legacy if r['metric']=='live_replaceable'),'')
            rows=list(csv.DictReader((p/'today/stages/runtime.csv').open()))
            failed=next(r for r in rows if r['record']=='function')
            self.assertEqual(failed['live_replaceable'],'')
            self.assertIn('workload stderr missing',failed['live_cause'])
            self.assertIn('live exited 1',failed['live_cause'])
            config['live']=dict(command=['existing-control'],outputs=[],arms=dict(aot='aot-view'))
            def failed_evidence(*args):
                return [],{'f':dict(value='',cause='target_binding_error:-2;transaction failed')},'transaction failed'
            with patch.object(measure,'run_step'),patch.object(measure,'compare_stderr'), \
                 patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]), \
                 patch.object(measure,'image_tiers',return_value=[dict(function='f',tier='trusted')]), \
                 patch.object(measure,'replacement_rows',side_effect=failed_evidence):
                self.assertEqual(measure.measure(config,p/'failed.csv',p/'failed-raw'),1)
            failed_result=json.loads((p/'failed/result.json').read_text())
            self.assertEqual(failed_result['live_status'],'failed')
            failed_rows=list(csv.DictReader((p/'failed.csv').open()))
            failed_function=next(r for r in failed_rows if r['record']=='function')
            self.assertEqual(failed_function['live_replaceable'],'')
            self.assertIn('target_binding_error:-2',failed_function['live_cause'])
            self._saved_command_journal_contracts(p, config)

    def _saved_command_journal_contracts(self, p, config):
        # Exercise the saved-command boundary with ordinary Python
        # observers. New descriptors opt into the common CLI prefix;
        # old arbitrary commands retain their environment protocol.
        from tools.eval.function_table import journal_events
        child = ('from tools.eval import cli,measure; '
                 'from tools.eval.function_table import observe; '
                 'measure.main=lambda args:observe("diagnostic",label="saved-child"); '
                 'cli.main()')
        requested = [sys.executable, '-c', child, 'measure']
        actual_step = measure.run_step
        def execute_live(raw, stage, argv, **kwargs):
            if stage == 'live':
                return actual_step(raw, stage, argv, heavy=False, **kwargs)
        healthy = ([dict(function='f',tier='trusted')], {'f':dict(value=1,cause='')}, '')
        for mode, position in [('legacy', None), ('explicit', 3), ('saved-override', None)]:
            context = p/(mode+'-events.jsonl')
            destination = p/'saved-events.jsonl' if mode == 'saved-override' else context
            saved = dict(command=requested, outputs=[], arms=dict(aot='aot-view'))
            if position is not None:
                saved['function_events_position'] = position
            if mode == 'saved-override':
                saved['env'] = {'EBPFOS_FUNCTION_EVENTS': str(destination)}
            config['live'] = saved
            run_raw = p/(mode+'-raw')
            with journal_events(context), patch.object(measure, 'run_step', side_effect=execute_live), \
                    patch.object(measure, 'compare_stderr'), \
                    patch.object(measure, 'image_definitions', return_value=[dict(id='0',function='f')]), \
                    patch.object(measure, 'image_tiers', return_value=[dict(function='f',tier='trusted')]), \
                    patch.object(measure, 'replacement_rows', return_value=healthy):
                self.assertEqual(measure.measure(config, p/(mode+'.csv'), run_raw), 0)
            events = [json.loads(line) for line in destination.read_text().splitlines()]
            self.assertEqual([event['label'] for event in events if event['kind']=='diagnostic'], ['saved-child'])
            self.assertEqual(json.loads((run_raw/'live-command.json').read_text()), requested)
            status = (run_raw/'live-status.json').read_bytes()
            invoked = json.loads(status).get('invocation', requested)
            expected = ([*requested[:3], '--function-events', str(destination), *requested[3:]]
                        if position is not None else requested)
            self.assertEqual(invoked, expected)
            # A different receiver is passive context, not another run.
            resumed = p/(mode+'-resumed-events.jsonl')
            with journal_events(resumed), patch.object(measure.subprocess, 'run',
                    side_effect=AssertionError('unexpected workload replay')):
                actual_step(run_raw, 'live', requested, resume=True, heavy=False,
                            invocation=[*requested[:3], '--function-events', str(resumed), *requested[3:]])
            self.assertEqual((run_raw/'live-status.json').read_bytes(), status)
            self.assertTrue(all(event['kind']=='stage' for event in
                map(json.loads, resumed.read_text().splitlines())))

    def test_unknown_placement_and_receipt_only_function_publication(self):
        rows = list(measure.definition_rows([dict(id='0',function='f')],
                    dict(f=dict(compiled=True)), [], {}, booted=True))
        self.assertEqual(rows[0]['tier'], 'unknown')
        summary = {r['metric']:r['value'] for r in measure.summary_rows(rows,'passed')}
        for name in ('running_ebpf_from_boot','verified','native'):
            self.assertEqual(summary[name], '')
        from tools.eval import function_table as functions
        self.assertEqual(functions.receipt_text('first error\nE    \nlast line  '), 'first error\nE\nlast line')
        from tools.eval import function_receipts
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'docs').mkdir()
            (root/'docs/testing.md').write_text(
                '| Function | Marked KVM test | Scope |\n'
                '| Compile per rung (A) | `tools/aot/test_rung.py::test_rung_source_compiles_and_loads` | corpus |\n'
                '| AOT boot per rung (B) | `tools/aot/test_rung.py::test_rung_aot_boot_matches_native` | boot |\n'
                '| Performance baseline | `tools/aot/test_rung.py::test_native_aot_performance_baseline` | timings |\n'
                '| Verification | `runtime/tests/test_default_scope_compiler_kvm.py::test_default_scope_compiler` | finite protocol |\n'
                '| Runtime path | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[runtime-view]` | live |\n')
            output = root/'docs/function-status.md'
            functions.refresh(root, output)
            self.assertIn('Rung 1 A | no receipt', output.read_text())
            self.assertIn('Runtime path | no receipt', output.read_text())
            raw = root/'results/rung4-isolation/full-source'
            raw.mkdir(parents=True)
            (raw/'A-command.json').write_text(json.dumps(['python', '-c',
                'from tools.aot.test_rung import test_rung_source_compiles_and_loads; '
                'test_rung_source_compiles_and_loads(work, arguments, 4)']))
            (raw/'A-status.json').write_text(json.dumps(dict(returncode=0, seconds=4)))
            (raw/'unrelated-status.json').write_text(json.dumps(dict(returncode=0)))
            functions.refresh(root, output)
            self.assertIn('Rung 4 A | passed | unrecorded', output.read_text())
            self.assertIn('Runtime path | no receipt', output.read_text())
            config = SimpleNamespace(getoption=lambda *args, **kwargs: str(raw))
            item = SimpleNamespace(config=config, nodeid='tools/aot/test_rung.py::test_rung_source_compiles_and_loads[4]')
            state = dict(producer='pytest:function_check', nodeid=item.nodeid,
                         timestamp='2026-11-05T00:00:00+00:00',
                         repository=dict(commit='tested', drafts='pending.py'),
                         observations=[dict(kind='stage', input_use='retained')],
                         phases=[dict(when='setup', outcome='passed', failure=''),
                                 dict(when='call', outcome='failed', failure='first real failure'),
                                 dict(when='teardown', outcome='failed', failure='later failure')])
            with patch.object(function_receipts, 'ROOT', root), patch.object(function_receipts, 'git_state', return_value=dict(commit='tested')):
                function_receipts.finish(item, state, 0)
            functions.refresh(root, output)
            text = output.read_text()
            self.assertIn('Rung 4 A | failed', text)
            self.assertIn('first real failure', text)
            self.assertNotIn('later failure', text)
            self.assertIn('tested + drafts (receipt)', text)
            self.assertIn('retained', text)
            state['phases'] = [dict(when='setup', outcome='skipped', failure='')]
            state['timestamp'] = '2026-11-06T00:00:00+00:00'
            with patch.object(function_receipts, 'ROOT', root), patch.object(function_receipts, 'git_state', return_value={}):
                function_receipts.finish(item, state, 0)
            functions.refresh(root, output)
            self.assertIn('Rung 4 A | skipped', output.read_text())
            # Repeated refreshes do not manufacture a new update or verdict.
            before = output.read_bytes()
            functions.refresh(root, output)
            self.assertEqual(output.read_bytes(), before)
            junit = root/'results/other-run/junit.xml'
            junit.parent.mkdir(parents=True)
            junit.write_text('<testsuites><testsuite timestamp="2026-11-07T00:00:00+00:00">'
                '<testcase classname="runtime.tests.test_aot_live_kvm" '
                'name="test_source_live_replace[runtime-view]" time="3">'
                '<failure message="actual publication error" />'
                '</testcase></testsuite></testsuites>')
            functions.refresh(root, output)
            self.assertIn('Runtime path | failed', output.read_text())
            self.assertIn('actual publication error', output.read_text())
            # Measurement summaries, rather than component/export row counts,
            # supply the share, including a measured zero.
            measured = root/'experiments/measure/rungs/01-minimal/today'
            measured.mkdir(parents=True)
            (measured/'result.json').write_text(json.dumps(dict(status='passed',
                stage='verification', definition_image='native', raw=str(raw), timestamp='2026-11-04T00:00:00+00:00')))
            (measured/'config.json').write_text(json.dumps(dict(measurement_rung='01-minimal')))
            (measured.parent/'today.csv').write_text('record,metric,value,cause\nsummary,definitions,2,\nsummary,verified,0,\n')
            functions.refresh(root, output)
            self.assertIn('Rung 1 verified share | 0/2; rules unrecorded', output.read_text())
            self.assertNotIn('verified share | passed', output.read_text())
            # An attempt whose own runs.csv row publishes no verified count
            # contributes none: its export labels are not verdicts. A second
            # attempt that does publish one supplies the share.
            labelled = root/'experiments/measure/rungs/01-minimal/labelled'
            labelled.mkdir(parents=True)
            (labelled/'result.json').write_text(json.dumps(dict(status='passed',
                stage='verification', definition_image='native', raw=str(raw),
                timestamp='2026-11-05T00:00:00+00:00')))
            (labelled/'config.json').write_text(json.dumps(dict(measurement_rung='01-minimal')))
            (labelled/'stages').mkdir()
            (labelled/'stages/verification.csv').write_text(
                'record,metric,value,cause\nsummary,definitions,5,\nsummary,verified,5,\n')
            (measured.parent/'runs.csv').write_text(
                'run,status,definitions,compiled,running_ebpf_from_boot,verified,live_replaceable,native\n'
                'today,passed,2,2,2,0,,0\nlabelled,passed,5,5,5,5,,0\n')
            functions.refresh(root, output)
            self.assertIn('Rung 1 verified share | 5/5; rules unrecorded', output.read_text())
            shutil.rmtree(labelled)
            functions.refresh(root, output)
            journal = root/'child-events.jsonl'
            token = functions.ACTIVE.set(None)
            try:
                with patch.dict('os.environ', EBPFOS_FUNCTION_EVENTS=str(journal)):
                    functions.observe('guest', image='actual-retained-image', raw=str(raw), label='guest', input_use='retained')
                    from tools.eval import cli
                    from tools.kvm_guest import run_guests
                    explicit = root/'explicit-events.jsonl'
                    with patch.object(measure, 'main', side_effect=lambda args:
                                      functions.observe('stage', stage='explicit-cli')):
                        cli.main(['--function-events', str(explicit), 'measure'])
                    assert str(functions.event_journal()) == str(journal)
                    with functions.journal_events(explicit):
                        run_guests(['a', 'b'], lambda arm: functions.observe(
                            'guest', label=arm, image='host-mock-no-guest'), jobs=2,
                            receipt=root/'threaded-context.json.gz')
                    events = [json.loads(line) for line in explicit.read_text().splitlines()]
                    self.assertEqual(sorted(event['kind'] for event in events), ['guest', 'guest', 'stage'])
                    self.assertEqual(sorted(event['label'] for event in events if event['kind'] == 'guest'), ['a', 'b'])
                    script = Path(cli.__file__).with_name('whole_image')/'image_workloads.py'
                    self.assertEqual(cli.command(script)[2:], ['image-workloads'])
                    self.assertEqual(cli.command(script, function_events=explicit)[2:],
                                     ['--function-events', str(explicit), 'image-workloads'])
            finally:
                functions.ACTIVE.reset(token)
            self.assertEqual(json.loads(journal.read_text())['image'], 'actual-retained-image')
            state['event_journal'] = str(journal)
            with patch.object(function_receipts, 'ROOT', root), patch.object(function_receipts, 'git_state', return_value={}):
                function_receipts.finish(item, state, 0)
            self.assertEqual(state['images'][0]['image'], 'actual-retained-image')
            state['phases'] = [dict(when=phase, outcome='passed', failure='') for phase in ('setup', 'call')]
            with patch.object(function_receipts, 'ROOT', root), patch.object(function_receipts, 'git_state', return_value={}):
                function_receipts.finish(item, state, 0)
            self.assertEqual(state['outcome'], 'interrupted')
            # A cancelled newer input cohort cannot overwrite an explicitly
            # selected accepted cohort, or turn an old signal into a verdict.
            selection = root/'experiments/measure/function-table/config.json'
            selection.parent.mkdir(parents=True)
            accepted = dict(nodeid=item.nodeid, canonical=True, cohort='accepted cohort',
                            status=str((raw/'A-status.json').relative_to(root)))
            context = root/'cohort-context.json'
            context.write_text(json.dumps(dict(versions={'native': 'paired B guest version'})))
            accepted['context'] = context.name
            cancelled = dict(nodeid='corrected-replay', label='Corrected replay',
                             cohort='different inputs', scope='no terminal A receipt',
                             lifecycle=dict(state='cancelled', authority='coordinator', receipt=str(selection)))
            replay = raw.parent/'replay'
            replay.mkdir()
            (replay/'A-command.json').write_bytes((raw/'A-command.json').read_bytes())
            (replay/'A-status.json').write_text(json.dumps(dict(returncode=1, seconds=9)))
            cancelled['raw'] = str(replay.relative_to(root))
            finite_xml = root/'results/other-run/finite.xml'
            finite_xml.write_text('<testsuites><testsuite timestamp="2026-11-08T00:00:00+00:00">'
                '<testcase classname="runtime.tests.finite" name="test_source" time="2" />'
                '</testsuite></testsuites>')
            finite = dict(nodeid='runtime:finite', label='Runtime finite control',
                          scope='finite only; complete runtime unqualified',
                          junit=str(finite_xml.relative_to(root)),
                          executed_nodeid='runtime/tests/finite.py::test_source')
            selected = dict(receipts=[accepted, cancelled, finite])
            selection.write_text(json.dumps(selected))
            functions.refresh(root, output)
            text = output.read_text()
            self.assertIn('Rung 4 A | passed | accepted cohort', text)
            self.assertNotIn('paired B guest version', text)
            self.assertIn('Corrected replay | cancelled', text)
            self.assertNotIn('/ None |', text)
            self.assertIn('Runtime finite control | passed', text)
            self.assertIn('complete runtime unqualified', text)
            self.assertIn('Runtime path | failed', text)
            attempt = next(row for row in functions.read_receipts(root)
                           if row['receipt'] == str(replay/'A-status.json'))
            self.assertEqual(attempt['returncode'], 1)
            self.assertEqual(attempt['outcome'], 'failed')
            self.assertEqual(attempt['cohort_lifecycle']['state'], 'cancelled')
            cancelled.pop('lifecycle')
            selection.write_text(json.dumps(selected))
            functions.refresh(root, output)
            self.assertIn('Corrected replay | no receipt', output.read_text())
            # Archived evidence is imported once as JSON data, never mistaken
            # for an absent execution or extracted into a build directory.
            import io
            import tarfile
            archive = root/'results/accepted.tar.gz'
            def archive_status(returncode):
                data = json.dumps(dict(returncode=returncode, seconds=7)).encode()
                with tarfile.open(archive, 'w:gz') as stream:
                    member = tarfile.TarInfo('accepted/A-status.json')
                    member.size = len(data)
                    stream.addfile(member, io.BytesIO(data))
            archive_status(0)
            accepted['status'] = 'results/accepted.tar.gz::accepted/A-status.json'
            selection.write_text(json.dumps(selected))
            functions.refresh(root, output)
            self.assertIn('Rung 4 A | archived receipt', output.read_text())
            functions.refresh(root, output, importing=True)
            self.assertIn('Rung 4 A | passed | accepted cohort', output.read_text())
            functions.refresh(root, output)
            self.assertIn('Rung 4 A | passed | accepted cohort', output.read_text())
            archive_status(9)
            functions.refresh(root, output, importing=True)
            self.assertIn('Rung 4 A | failed | accepted cohort', output.read_text())
            # Historical timings remain discoverable without inventing a
            # function-check pass or a tested commit from a publication hash.
            timings = root/'experiments/perf/history/results.csv'
            timings.parent.mkdir(parents=True)
            timings.write_text('image,seconds,rc\nnative,1,0\naot,2,0\n')
            selected['performance_evidence'] = [str(timings.relative_to(root)), 'missing.csv']
            selected['rules_boundary'] = dict(commit='d5ace3408f', utc='2026-11-05T01:25:18+00:00')
            selection.write_text(json.dumps(selected))
            functions.refresh(root, output)
            self.assertIn('Performance baseline | timings recorded; function-check receipt missing', output.read_text())
            self.assertIn('tested commits, run elapsed time and input freshness unrecorded', output.read_text())
            self.assertIn('Rung 1 verified share | 0/2; old rules, not comparable', output.read_text())
            self.assertEqual(functions.measurement_rules(root, dict(timestamp='2026-11-04T00:00:00+00:00')),
                             'old rules, not comparable')
            self.assertEqual(functions.measurement_rules(root, dict(timestamp='2026-11-07T00:00:00+00:00')),
                             'rules unrecorded')
            with patch.object(functions.subprocess, 'run',
                              side_effect=AssertionError('runner ancestry is not image provenance')):
                self.assertEqual(functions.measurement_rules(root, dict(
                    repository=dict(commit='current-runner'),
                    timestamp='2026-11-19T00:00:00+00:00')), 'rules unrecorded')
            self.assertIn('receipt checkout; image producer unestablished', output.read_text())
            self.assertIn('Repository commit / role', output.read_text())
            with patch.object(functions, 'ROOT', root):
                self.assertEqual(functions.main(['--output', str(output),
                    '--extract', str(root/'roles.csv')]), 0)
            with (root/'roles.csv').open() as stream:
                extracted = next(row for row in csv.DictReader(stream)
                                 if row['nodeid'] == 'measure:verified:1')
            self.assertEqual(extracted['repository_role'],
                             'receipt checkout; image producer unestablished')
            # Companion metadata contributes only explicit values. A repair
            # commit in prose is never substituted for the tested identity.
            context.write_text(json.dumps(dict(repository=dict(commit='actual-tested', drafts='pending.py'),
                at='2026-11-04T20:00:00+00:00', kernel_source_note='Retained source; includes repair deadbeef',
                versions={'native': 'paired B guest version'})))
            image_command = raw/'guest-command.json.gz'
            import gzip
            image_command.write_bytes(gzip.compress(json.dumps(dict(argv=['qemu', '-kernel', 'actual-image'])).encode()))
            accepted.update(input_receipt=context.name, input_field='kernel_source_note',
                            image_receipts=[str(image_command.relative_to(root))])
            selection.write_text(json.dumps(selected))
            functions.refresh(root, output)
            text = output.read_text()
            self.assertIn('actual-tested + drafts (receipt)', text)
            self.assertIn('Retained source; includes repair deadbeef', text)
            self.assertIn('unrecorded / actual-image', text)
            self.assertNotIn('paired B guest version', text)
            self.assertIn('2026-11-04T20:00:00+00:00', text)
            # A fixture pass names its property and pending design checks;
            # reporting context supplements, rather than replaces, raw scope.
            verification = 'runtime/tests/test_default_scope_compiler_kvm.py::test_default_scope_compiler'
            selected['row_scopes'] = {verification: 'Finite E-tag protocol control. Design checks are pending; not a safety claim.'}
            selection.write_text(json.dumps(selected))
            text = functions.render(root, output, [dict(nodeid=verification, outcome='passed',
                                    scope='tagged/native return-value agreement', receipt='raw.json')])
            self.assertIn('Verification | passed | tagged/native return-value agreement; Finite E-tag protocol control.', text)
            self.assertIn('Design checks are pending; not a safety claim.', text)
            # Use-case summaries read a fixed publication commit, preserve
            # paired spreads, and exclude unmatched preflight observations.
            case = dict(label='E4 policy', commit='published-record', directory='experiments/usecase',
                        configuration='retained support-native configuration',
                        limits='Handwritten policy; not a whole-AOT result', records=[
                            dict(file='summary.csv', where=dict(metric='elapsed'), labels=['metric'],
                                 columns=dict(median='median', min='min', max='max', n='n')),
                            dict(file='pairs.csv', label='selected/original',
                                 paired=dict(index='repetition', arm='selected', value='time', original='0', selected='1'))])
            selected['use_cases'] = [case]
            selection.write_text(json.dumps(selected))
            published = {'experiments/usecase/summary.csv': 'metric,median,min,max,n\nelapsed,0.4,0.2,0.6,2\n',
                         'experiments/usecase/pairs.csv': 'repetition,selected,time\n-1,0,0\n0,0,10\n0,1,5\n1,0,10\n1,1,15\n'}
            with patch.object(functions, 'committed_text', side_effect=lambda _, commit, path: published[path]) as read:
                text = functions.render(root, output, [])
            self.assertIn('elapsed: 0.400000 [0.200000, 0.600000]; n=2', text)
            self.assertIn('selected/original: 1.000000 [0.500000, 1.500000]; faster 1/2', text)
            self.assertIn('Handwritten policy; not a whole-AOT result', text)
            self.assertTrue(all(call.args[1] == 'published-record' for call in read.call_args_list))
            with patch.object(functions.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout='published bytes')) as run:
                self.assertEqual(functions.committed_text(root, 'fixed', 'record.csv'), 'published bytes')
            self.assertEqual(run.call_args.args[0], ['git', 'show', 'fixed:record.csv'])
            # Partial evidence qualifies its raw outcome; it cannot silently
            # become acceptance of a rung whose independent A is absent.
            boot3 = 'tools/aot/test_rung.py::test_rung_aot_boot_matches_native[3]'
            extent = dict(check='functional recheck', limit='full rung acceptance pending')
            selected['receipts'].append(dict(nodeid=boot3, result_scope=extent,
                                            status=str((raw/'A-status.json').relative_to(root))))
            selected['row_result_scopes'] = {verification: dict(check='finite protocol control', limit='design checks pending')}
            source3 = 'tools/aot/test_rung.py::test_rung_source_compiles_and_loads[3]'
            selected['missing_receipt_scopes'] = {source3: 'Adopted rung2 A; no independent rung3 receipt'}
            selected.pop('use_cases')
            selection.write_text(json.dumps(selected))
            functions.refresh(root, output)
            text = output.read_text()
            self.assertIn('Rung 3 B | functional recheck passed; full rung acceptance pending', text)
            self.assertIn('Rung 3 A | no receipt | Adopted rung2 A; no independent rung3 receipt', text)
            receipt = next(row for row in functions.read_receipts(root) if row['nodeid'] == boot3)
            self.assertEqual(receipt['outcome'], 'passed')
            self.assertEqual(receipt['returncode'], 0)
            text = functions.render(root, output, [dict(receipt, outcome='failed', first_failure='real failure'),
                                    dict(nodeid=verification, outcome='passed', receipt='raw.json')])
            self.assertIn('functional recheck failed; full rung acceptance pending', text)
            self.assertIn('real failure', text)
            self.assertIn('Verification | finite protocol control passed; design checks pending', text)
            text = functions.render(root, output, [dict(nodeid=source3, outcome='passed', receipt='new-A.json')])
            self.assertIn('Rung 3 A | passed', text)
            self.assertNotIn('Adopted rung2 A; no independent rung3 receipt', text)
            with patch.object(function_receipts, 'ROOT', root), patch.object(
                    function_receipts, 'git_state', return_value={}), patch.object(
                    function_receipts, 'finish'), patch.object(
                    function_receipts, 'refresh_after_receipt') as refreshed:
                item = SimpleNamespace(nodeid='scope::test_once', get_closest_marker=lambda name: True)
                presence = [sys.executable, '-c',
                            'import os; raise SystemExit("EBPFOS_FUNCTION_EVENTS" in os.environ)']
                inherited = subprocess.run(presence, capture_output=True).returncode
                previous = functions.event_journal()
                protocol = function_receipts.pytest_runtest_protocol(item, None)
                next(protocol)
                self.assertEqual(str(functions.event_journal()), item._function_receipt['event_journal'])
                self.assertEqual(subprocess.run(presence, capture_output=True).returncode, inherited)
                with self.assertRaises(StopIteration):
                    next(protocol)
                self.assertEqual(functions.event_journal(), previous)
                refreshed.assert_not_called()
                for number in range(3):
                    worker = SimpleNamespace(config=SimpleNamespace(workerinput={'workerid': str(number)}))
                    finish = function_receipts.pytest_sessionfinish(worker, 0)
                    next(finish)
                    with self.assertRaises(StopIteration):
                        next(finish)
                refreshed.assert_not_called()
                controller = SimpleNamespace(config=SimpleNamespace())
                finish = function_receipts.pytest_sessionfinish(controller, 0)
                next(finish)
                refreshed.assert_not_called()
                with self.assertRaises(StopIteration):
                    next(finish)
                refreshed.assert_called_once_with()
            with patch.object(measure, 'measurement_main', return_value=0), patch.object(
                    functions, 'git_state', return_value={}), patch.object(
                    functions, 'refresh_after_receipt') as refreshed, patch.dict(
                    'os.environ', {'EBPFOS_FUNCTION_EVENTS': ''}):
                owner = functions.ACTIVE.set({})
                try:
                    self.assertEqual(measure.main([]), 0)
                    refreshed.assert_not_called()
                finally:
                    functions.ACTIVE.reset(owner)
                self.assertEqual(measure.main([]), 0)
                refreshed.assert_called_once_with(measure.ROOT)
                with functions.journal_events(root/'explicit-main.jsonl'):
                    self.assertEqual(measure.main([]), 0)
                refreshed.assert_called_once_with(measure.ROOT)
                # Establishing measurement's own observation state must keep
                # the owner's explicit journal even without the legacy ABI.
                inherited = root/'owner-events.jsonl'
                owner = functions.ACTIVE.set(dict(event_journal=str(inherited), observations=[]))
                try:
                    def nested(args):
                        self.assertEqual(str(functions.event_journal()), str(inherited))
                        return 0
                    with patch.object(measure, 'measurement_main', side_effect=nested):
                        self.assertEqual(measure.main([]), 0)
                finally:
                    functions.ACTIVE.reset(owner)
                refreshed.assert_called_once_with(measure.ROOT)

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
                    dict(g='jit_errno_95'), booted=True, live={'f':dict(value=1,cause='')}))
        self.assertEqual([r['cause'] for r in rows], ['compiler:codegen', 'jit_errno_95'])
        self.assertEqual([r['live_replaceable'] for r in rows], [1, ''])
        self.assertEqual(rows[1]['live_cause'], 'missing_same_image_transaction_receipt')
        self.assertEqual([r['running_ebpf'] for r in rows], [0, 0])
        summary = measure.summary_rows(rows, 'passed')
        self.assertEqual([r['metric'] for r in summary], ['definitions', 'compiled',
            'running_ebpf_from_boot', 'verified', 'live_replaceable', 'native'])
        self.assertEqual(summary[-1]['value'], 2)
        grouped = measure.failure_classes([*rows, dict(rows[0], id='extra', function='another'),
            dict(function='unrecorded', tier='unknown', compiler_cause='missing_current_compile_receipt')])
        self.assertEqual(grouped[0]['failure_class'], 'compiler:codegen')
        self.assertEqual(grouped[0]['definitions'], 2)
        self.assertEqual(next(row['evidence'] for row in grouped if row['failure_class'] == 'missing_current_compile_receipt'), 'unrecorded')
        self.assertEqual(next(row['definitions'] for row in grouped if row['failure_class'] == 'jit_errno_95'), 1)
        self.assertEqual(measure.failure_classes([dict(function='f', tier='unknown', cause='image_not_measured')]), [])
        from tools.eval import function_table
        token = function_table.ACTIVE.set(dict(repository={}, observations=[dict(kind='stage', input_use='fresh')]))
        try:
            identity = function_table.measurement_identity()
            self.assertEqual(identity['stage_use'], 'fresh')
            self.assertNotIn('input_use', identity)
            # A receipt names the checkout it was written in; only its own command
            # or job record could show the run happened there. The table default
            # says exactly that, so the identity must not assert "runner" itself.
            self.assertNotIn('repository_role', identity)
        finally:
            function_table.ACTIVE.reset(token)
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'source-state.json').write_text(json.dumps(dict(repository=dict(commit='unrelated'))))
            with patch.object(function_table.subprocess, 'run', side_effect=[
                    type('Result', (), dict(returncode=0, stdout=value))()
                    for value in ('runner\n', 'draft.py\n')]):
                self.assertEqual(function_table.git_state(p/'checkout'),
                                 dict(commit='runner', drafts='draft.py'))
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



    def test_measurement_reads_built_images_and_calls_only_kvm_tools(self):
        self._retained_baseline_reports()
        # The L8 commands pass their prepared-input choices in the existing
        # pytest config, including collection of the whole-read controls.
        from types import SimpleNamespace
        from unittest.mock import Mock
        from tools.eval import ptview
        from runtime.tests import test_ptview_kvm
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for whole, pti, cpu in ((False, None, 'host,pcid=off,la57=off'),
                                    (True, 'on', 'host,pcid=on,invpcid=on'),
                                    (True, 'off', 'host')):
                with patch.object(ptview.subprocess, 'run', return_value=SimpleNamespace(returncode=7)) as run:
                    self.assertEqual(ptview.run_checks(root/'inputs', root/'raw',
                        kernel_image=root/'existing-image', whole=whole, pti=pti, cpu=cpu), 7)
                config = root/'raw/guest-config.json'
                options = ptview.guest_options(config)
                self.assertEqual((options.inputs, options.whole, options.pti, options.cpu),
                                 ((root/'inputs').resolve(), whole, pti, cpu))
                self.assertIn('--kernel-image=' + str(root/'existing-image'), run.call_args.args[0])
                self.assertIn('--guest-config=' + str(config), run.call_args.args[0])
                self.assertNotIn('env', run.call_args.kwargs)
                metafunc = SimpleNamespace(fixturenames=['mode'],
                    config=SimpleNamespace(getoption=lambda name: config), parametrize=Mock())
                test_ptview_kvm.pytest_generate_tests(metafunc)
                self.assertEqual(metafunc.parametrize.call_args.args,
                    ('mode', ['native', 'views'] + (['whole-native', 'whole-views'] if whole else [])))
            self.assertIsNone(ptview.guest_options(None).inputs)
            self.assertEqual(ptview.guest_options(None).cpu, 'host,pcid=off,la57=off')
            # The shared runtime tree reaches the guest through an explicit
            # pytest option, without inheriting the shell's tree selection.
            from runtime.tests import test_kernel_rule_kvm
            settings = {'--runtime-tree': root/'tree', '--guest-results': root/'process'}
            request = SimpleNamespace(config=SimpleNamespace(getoption=settings.get))
            def process_guest(*args, **kwargs):
                raw = settings['--guest-results']/'process-rule'
                raw.mkdir(parents=True)
                (raw/'check.rc.gz').write_bytes(gzip.compress(b'0\n'))
                (raw/'check.stdout.gz').write_bytes(gzip.compress(
                    b'peer isolation, thread inheritance and withdrawal passed'))
            with patch('tools.toolchain.path', return_value=root/'check'), \
                    patch.object(test_kernel_rule_kvm, 'guest', side_effect=process_guest) as run:
                test_kernel_rule_kvm.test_process_scope_program(request, root/'scratch')
            self.assertEqual(run.call_args.args[2], root/'tree/inputs/native.bzImage')
            from tools.kvm_guest import case_arguments
            from runtime.tests import test_image_source_kvm
            config = root/'explicit.json'
            config.write_text(json.dumps({
                'runtime/tests': ['--inputs', str(root/'fallback')],
                'runtime/tests/test_image_source_kvm.py': ['--inputs', str(root/'source'),
                    '--module', str(root/'fixture.ko'), '--callback', '--target', 'source_target',
                    '--expect-trusted-callx', '0']}))
            request = SimpleNamespace(config=SimpleNamespace(getoption=lambda name: config))
            source = test_image_source_kvm.options(request)
            self.assertEqual((source.inputs, source.module, source.callback, source.target,
                              source.expect_trusted_callx),
                             (root/'source', root/'fixture.ko', True, 'source_target', '0'))
            self.assertEqual(case_arguments(config, test_image_source_kvm.__file__),
                             case_arguments(config, 'runtime/tests/test_image_source_kvm.py'))
            self.assertEqual(case_arguments(config, 'runtime/tests/test_image_link_kvm.py'),
                             ['--inputs', str(root/'fallback')])
            self.assertIsNone(case_arguments(config, 'tools/aot/test_rung.py'))
            request.config.getoption = lambda name: None
            source = test_image_source_kvm.options(request)
            self.assertEqual((source.inputs, source.module, source.callback, source.target,
                              source.expect_trusted_callx), (None, None, False, None, '1'))
            from runtime.tests import test_image_canary_kvm
            config.write_text(json.dumps({'runtime/tests/test_image_canary_kvm.py':
                ['--inputs', str(root/'canary'), '--btf', str(root/'aot.vmlinux'),
                 '--linker', str(root/'image-link'), '--request-inputs', str(root/'requests'),
                 '--file-inputs', str(root/'files'), '--request-baseline',
                 '--global-bundle', str(root/'global')]}))
            request.config.getoption = lambda name: config
            canary = test_image_canary_kvm.options(request)
            self.assertEqual((canary.inputs, canary.btf, canary.linker, canary.request_inputs,
                              canary.file_inputs, canary.request_baseline, canary.global_bundle),
                             (root/'canary', root/'aot.vmlinux', root/'image-link', root/'requests',
                              root/'files', True, root/'global'))
            request.config.getoption = lambda name: None
            canary = test_image_canary_kvm.options(request)
            self.assertEqual((canary.inputs, canary.btf, canary.linker, canary.request_inputs,
                              canary.file_inputs, canary.request_baseline, canary.global_bundle),
                             (None, None, None, None, None, False, None))
            from runtime.tests import test_generated_operations_kvm
            config.write_text(json.dumps({
                'runtime/tests': ['--inputs', str(root/'directory')],
                'runtime/tests/test_generated_operations_kvm.py': ['--inputs', str(root/'common')],
                'runtime/tests/test_generated_operations_kvm.py::test_generated_operations[objects]':
                    ['--inputs', str(root/'objects'), '--kernel-build', str(root/'build'),
                     '--pahole', str(root/'pahole')]}))
            request.config.getoption = lambda name: config
            request.node = SimpleNamespace(nodeid=
                'runtime/tests/test_generated_operations_kvm.py::test_generated_operations[objects]')
            generated = test_generated_operations_kvm.options(request)
            self.assertEqual((generated.inputs, generated.kernel_build, generated.pahole),
                             (root/'objects', root/'build', root/'pahole'))
            request.node.nodeid = 'runtime/tests/test_generated_operations_kvm.py::test_generated_operations[table]'
            self.assertEqual(test_generated_operations_kvm.options(request).inputs, root/'common')
            self.assertEqual(case_arguments(config, 'runtime/tests/test_image_link_kvm.py::test_image_link'),
                             ['--inputs', str(root/'directory')])
            from tools.kvm_guest import case_option
            config.write_text(json.dumps({request.node.nodeid:
                ['--btf', str(root/'image.btf'), '--codegen', str(root/'codegen'), '--optional-owner']}))
            self.assertEqual(case_option(request, '--btf', type=Path), root/'image.btf')
            self.assertEqual(case_option(request, '--codegen', type=Path), root/'codegen')
            self.assertTrue(case_option(request, '--optional-owner', flag=True))
            self.assertIsNone(case_option(request, '--inputs', type=Path))
            self.assertEqual(case_option(request, '--modes', default='oracle,objects'), 'oracle,objects')
            request.config.getoption = lambda name: None
            self.assertFalse(case_option(request, '--optional-owner', flag=True))
            from runtime.tests import test_static_roots_kvm
            inputs = root/'static-populations'
            inputs.mkdir()
            (inputs/'roots.json').write_text(json.dumps(
                dict(populations=[dict(symbol='v_users_values')], obligations=[])))
            config.write_text(json.dumps({'runtime/tests/test_static_roots_kvm.py':
                                          ['--inputs', str(inputs)]}))
            request.config.getoption = lambda name: config
            request.node.nodeid = 'runtime/tests/test_static_roots_kvm.py::test_static_population_epoch[native]'
            def forwarded_inputs(request, work, mode):
                self.assertEqual(case_option(request, '--inputs', type=Path), inputs)
                self.assertEqual(mode, 'native')
            with patch.object(test_static_roots_kvm, 'run_epoch', side_effect=forwarded_inputs) as run:
                test_static_roots_kvm.test_static_population_epoch(request, root/'scratch', 'native')
            run.assert_called_once()
            from runtime.tests import test_required_declaration_kvm, test_required_explicit_kvm
            with patch.object(test_required_declaration_kvm.controls, 'test_required_call') as run:
                test_required_declaration_kvm.test_required_declaration(request, root/'scratch')
                test_required_explicit_kvm.test_required_explicit(request, root/'scratch')
            self.assertEqual([call.kwargs for call in run.call_args_list],
                             [dict(extracted=True), dict(explicit=True)])
            from tools.kvm_guest import write_case_arguments
            from runtime.tests import test_section_metadata_kvm as sections
            config = write_case_arguments(root/'section-inputs/guest-config.json',
                'runtime/tests/test_section_metadata_kvm.py',
                ['--symbol-export-driver', str(root/'exporter'),
                 '--census-compiler', str(root/'census-unit'),
                 '--pool-codegen', str(root/'codegen')])
            request.config.getoption = lambda name: config
            request.node.nodeid = ('runtime/tests/test_section_metadata_kvm.py::'
                                   'test_source_constant_pools_reach_the_image_link')
            # Stop at preparation: verify the actual entry's tool handoff
            # without starting a compiler, creating an object or booting.
            with patch.object(sections, 'prepare_source_constant_pool', side_effect=InterruptedError) as prepare:
                with self.assertRaises(InterruptedError):
                    sections.test_source_constant_pools_reach_the_image_link(request, root/'scratch')
            self.assertEqual(prepare.call_args.kwargs,
                dict(control=True, compiler=str(root/'census-unit'), codegen=str(root/'codegen')))
            request.config.getoption = lambda name: None
            import pytest
            with patch.object(sections, 'prepare_source_constant_pool') as prepare:
                with self.assertRaises(pytest.skip.Exception):
                    sections.test_source_constant_pools_reach_the_image_link(request, root/'scratch')
            prepare.assert_not_called()
            # UAPI clients use the headers beside this selected SDK library;
            # a lookup must not stage another header tree.
            from tests import toolchain as fixture_tools
            library = root/'sdk/libbpf/libbpf.a'
            with patch.object(fixture_tools.toolchain, 'path', return_value=library) as locate, \
                    patch('shutil.copytree', side_effect=AssertionError('unexpected header staging')):
                self.assertEqual(fixture_tools.libbpf.__wrapped__(), library)
            locate.assert_called_once_with('libbpf')
            from runtime.link import component_version
            with patch.object(component_version.toolchain, 'path', return_value=root/'sdk/libcomponent.so') as locate, \
                    patch.object(component_version, 'build_library', side_effect=AssertionError('unexpected private library install')):
                self.assertEqual(component_version._default_library.__wrapped__(), root/'sdk/libcomponent.so')
            locate.assert_called_once_with('libcomponent.so')
            # A retained launcher must configure the migrated receiver rather
            # than leave its old environment-only input selection behind.
            from importlib import import_module
            storage = import_module('tools.eval.module_storage')
            inputs = root/'storage'
            inputs.mkdir()
            with patch.object(storage.subprocess, 'call', return_value=7) as launch:
                self.assertEqual(storage.check(inputs, root/'native'), 7)
            argv = launch.call_args.args[0]
            config = Path(next(arg.split('=', 1)[1] for arg in argv if arg.startswith('--guest-config=')))
            request.config.getoption = lambda name: config
            request.node.nodeid = argv[-1]
            selected = test_generated_operations_kvm.options(request)
            self.assertEqual(selected.inputs, inputs)
            self.assertEqual(selected.pahole, storage.ROOT/'scripts/pahole-globals.sh')
            self.assertEqual(json.loads((inputs/'selected-values.json').read_text()), [337, 49])
            self.assertNotIn('env', launch.call_args.kwargs)
            from tools.aot import test_bind_koperations as bindings
            config = write_case_arguments(root/'binding/guest-config.json',
                'tools/aot/test_bind_koperations.py',
                ['--codegen', str(root/'codegen'), '--export-driver', str(root/'exporter'),
                 '--target-btf', str(root/'target.btf'), '--count-control', 'barrier',
                 '--prepare-only', '--pahole', str(root/'pahole')])
            settings = {'--guest-config': config, '--guest-results': root/'binding-output',
                        '--kernel-image': root/'existing-image'}
            request = SimpleNamespace(config=SimpleNamespace(getoption=settings.get),
                node=SimpleNamespace(nodeid='tools/aot/test_bind_koperations.py::test_rebound_operation_exports_and_executes'))
            with patch.object(bindings, 'emit_calls', side_effect=InterruptedError) as emit, \
                    patch('tools.kvm_guest.guest', side_effect=AssertionError('unexpected guest')):
                with self.assertRaises(InterruptedError):
                    bindings.test_rebound_operation_exports_and_executes(request, root/'calls')
            self.assertEqual(emit.call_args.args,
                             (root/'calls', 'guest-root-barrier', root/'target.btf'))
            self.assertTrue(case_option(request, '--prepare-only', flag=True))
            from runtime.tests import test_trusted_load_kvm as trusted
            config = write_case_arguments(root/'trusted/guest-config.json',
                'runtime/tests/test_trusted_load_kvm.py', ['--inputs', str(root/'trusted-inputs')])
            settings['--guest-config'] = config
            request.node.nodeid = 'runtime/tests/test_trusted_load_kvm.py::test_trusted_load[recursion]'
            for recursion_only in (False, True):
                with patch.object(trusted, 'guest', side_effect=InterruptedError) as launch:
                    with self.assertRaises(InterruptedError):
                        trusted.test_trusted_load(request, root/'trusted-work', recursion_only)
                self.assertEqual(launch.call_args.args[3]['trusted-load'], root/'trusted-inputs/trusted-load')
                self.assertEqual('--recursion-only' in launch.call_args.args[4], recursion_only)
            settings['--guest-config'] = None
            with patch.object(trusted, 'guest') as launch:
                with self.assertRaises(pytest.skip.Exception):
                    trusted.test_trusted_load(request, root/'trusted-work', False)
            launch.assert_not_called()
            from tools.componentizer.whole_kernel import test_native_word_memory, test_native_value_encoder
            for module, node, option, run_case in [
                (test_native_word_memory, 'test_native_frame_unaligned_words[False-byval]', '--codegen',
                 lambda: test_native_word_memory.test_native_frame_unaligned_words(request, root/'word', 'byval', False)),
                (test_native_value_encoder, 'test_native_value_prototypes', '--pahole',
                 lambda: test_native_value_encoder.test_native_value_prototypes(request, root/'encoder'))]:
                folder = root/('word' if option == '--codegen' else 'encoder')
                folder.mkdir()
                filename = Path(module.__file__).relative_to(measure.ROOT).as_posix()
                config = write_case_arguments(folder/'guest-config.json', filename,
                                              [option, str(root/'selected-tool')])
                settings['--guest-config'] = config
                request.node.nodeid = filename+'::'+node
                def stop_at_selected_tool(argv, **kwargs):
                    if str(argv[0]) == str(root/'selected-tool'):
                        raise InterruptedError
                    self.assertEqual(argv[0], 'clang-18')
                with patch.object(module.subprocess, 'run', side_effect=stop_at_selected_tool):
                    with self.assertRaises(InterruptedError):
                        run_case()
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'census/rows').mkdir(parents=True)
            (p/'census/rows/0.json.gz').write_bytes(gzip.compress(json.dumps(
                dict(function='f', compiled=False, compiler_stage='codegen')).encode()))
            config = dict(definitions=str(p/'definitions.tsv'), census=str(p/'census'),
                          export=dict(files='files.json'), link=dict(manifest='manifest.json'),
                          native_vmlinux='native',boot=dict(aot_vmlinux='aot',export_transport='serial'))
            with patch.object(measure, 'image_definitions',return_value=[dict(id='0',function='f')]), \
                    patch.object(measure, 'image_tiers',return_value=[dict(function='f',tier='trusted')]) as tiers, \
                    patch.object(measure, 'compare_stderr'), \
                    patch.object(measure, 'run_step') as run:
                self.assertEqual(measure.measure(config, p/'daily.csv', p/'raw'), 0)
            self.assertEqual([c.args[2][2] for c in run.call_args_list if c.args[2][1]=='-m'],
                             ['tools.eval'])
            boot_argv = next(c.args[2] for c in run.call_args_list if c.args[1] == 'boot')
            self.assertEqual(boot_argv[:4], [sys.executable, '-m', 'tools.eval', 'image-workloads'])
            boot_call = next(c for c in run.call_args_list if c.args[1] == 'boot')
            self.assertNotIn('env', boot_call.kwargs)
            self.assertEqual(json.loads((p/'raw/boot.json').read_text())['export_transport'], 'serial')
            from tools.eval.whole_image import image_workloads
            boot = dict(native_image='native', aot_image='aot', mode='fixture',
                        export_transport='serial', function_events=str(p/'events.jsonl'),
                        workloads=[dict(name='fixture', argv=['true'])])
            with patch.object(image_workloads, 'guest', side_effect=InterruptedError) as launch:
                with self.assertRaises(InterruptedError):
                    image_workloads.run(boot, p/'transport-raw', p/'transport-work')
            self.assertEqual(launch.call_args.kwargs['export_transport'], 'serial')
            self.assertEqual(launch.call_args.kwargs['function_events'], str(p/'events.jsonl'))
            from tools.eval.function_table import journal_events
            with journal_events(p/'new-receipt.jsonl'), \
                    patch.object(measure, 'image_definitions', return_value=[dict(id='0',function='f')]), \
                    patch.object(measure, 'image_tiers', return_value=[dict(function='f',tier='trusted')]), \
                    patch.object(measure, 'compare_stderr'), patch.object(measure, 'run_step') as explicit_run:
                self.assertEqual(measure.measure(config, p/'explicit.csv', p/'raw'), 0)
            explicit_boot = next(c.args[2] for c in explicit_run.call_args_list if c.args[1] == 'boot')
            self.assertEqual(explicit_boot, boot_argv)
            self.assertEqual(json.loads((p/'raw/boot.json').read_text())['function_events'], str(p/'new-receipt.jsonl'))
            row = next(r for r in csv.DictReader((p/'daily.csv').open()) if r['record']=='function')
            self.assertEqual(row['tier'], 'trusted')
            # The body met the trusted load, not the verifier: the cell is 0 and
            # the run publishes no verified total (adb50cbd57, 3c41e3499a).
            self.assertEqual(row['verified'], '0')
            self.assertEqual(row['compiled'], '1')
            self.assertEqual(row['compiler_cause'], '')
            published = next(iter(csv.DictReader((p/'runs.csv').open())))
            self.assertEqual(published['verified'], '')
            self.assertEqual(published['definitions'], '1')
            self.assertEqual(published['running_ebpf_from_boot'], '1')
            tiers.assert_called_once_with('aot', None, None)
        self._shared_scope_io_contracts()

    def test_supplied_rung_image_is_measured_without_rebuilding_its_mechanism(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)
            (p/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (p/'compilation.json').write_text(json.dumps([dict(function='f',stage='compiled')]))
            config=dict(definitions=str(p/'definitions.tsv'),census=str(p),
                        native_vmlinux='native',boot=dict(aot_vmlinux='supplied-aot'))
            with patch.object(measure,'image_definitions',return_value=[dict(id='0',function='f')]), \
                    patch.object(measure,'image_tiers',return_value=[dict(function='f',tier='trusted')]), \
                    patch.object(measure,'compare_stderr'),patch.object(measure,'run_step') as run:
                self.assertEqual(measure.measure(config,p/'today.csv',p/'raw'),0)
            self.assertEqual([call.args[1] for call in run.call_args_list],
                             ['native-definitions','final-definitions','boot'])
            # A stale recipe/flag cannot relabel the tree's current configuration.
            tree = p/'tree'
            (tree/'inputs').mkdir(parents=True)
            (tree/'inputs/measurement.json').write_text(json.dumps(dict(measurement_rung='04-isolation')))
            report = p/'today'
            saved = json.loads((report/'config.json').read_text())
            (report/'config.json').write_text(json.dumps(dict(saved, tree=str(tree),
                                                             measurement_rung='01-minimal')))
            # A corrected attempt's stage copies carry its label too:
            # 5809ecf0c5 left eight stage configs saying 01-minimal inside four
            # 04-isolation attempts, so a reader could take a stage for the
            # wrong rung.
            (report/'stages/verification').mkdir(parents=True, exist_ok=True)
            (report/'stages/verification/config.json').write_text(
                json.dumps(dict(saved, measurement_rung='01-minimal')))
            (report/'stages/verification/result.json').write_text(json.dumps(dict(status='passed')))
            for flags in ([], ['--rung', '01-minimal']):
                with patch.object(measure, 'measure', return_value=0) as execution:
                    self.assertEqual(measure.measurement_main([
                        '--config', str(report/'config.json'), '--out', str(p/'selected'), *flags]), 0)
                self.assertEqual(execution.call_args.args[0]['measurement_rung'], '04-isolation')
                self.assertEqual(execution.call_args.args[1].parent.name, '04-isolation')

            # Historical publication preserves every row and receipt and never
            # runs a stage or reads the newer image at the same path.
            before = (report/'result.json').read_bytes()
            original = list(csv.DictReader((p/'today.csv').open()))
            corrected = p/'corrected'
            with patch.object(measure, 'measure', side_effect=AssertionError('must not remeasure')):
                for _ in range(2):
                    self.assertEqual(measure.measurement_main([
                        '--republish', str(report), '--out', str(corrected),
                        '--rung', '04-isolation']), 0)
            published = corrected/'rungs/04-isolation/today'
            self.assertEqual((published/'result.json').read_bytes(), before)
            self.assertEqual(list(csv.DictReader(published.with_suffix('.csv').open())), original)
            self.assertEqual(json.loads((published/'config.json').read_text())['measurement_rung'], '04-isolation')
            self.assertEqual(json.loads((report/'config.json').read_text())['measurement_rung'], '01-minimal')
            self.assertEqual(
                json.loads((published/'stages/verification/config.json').read_text())['measurement_rung'],
                '04-isolation')
            self.assertEqual(
                json.loads((report/'stages/verification/config.json').read_text())['measurement_rung'],
                '01-minimal')
            self.assertEqual(len(list(csv.DictReader((published.parent/'runs.csv').open()))), 1)
            self.assertFalse((corrected/'rungs/01-minimal').exists())
            # A different current tree must not silently relabel old rows.
            with patch.object(measure, 'configured_measurement_rung',
                              side_effect=AssertionError('republish must not read the current tree')):
                kept = p/'retained-label'
                self.assertEqual(measure.measurement_main([
                    '--republish', str(report), '--out', str(kept)]), 0)
            kept_report = kept/'rungs/01-minimal/today'
            self.assertEqual((kept_report/'result.json').read_bytes(), before)
            self.assertEqual(list(csv.DictReader(kept_report.with_suffix('.csv').open())), original)

    def test_resume_carries_a_stage_the_saved_attempt_lacked(self):
        """A resume finishes the retained stages and adds the supplied one.

        The isolation boot was published before its live transaction existed,
        so its saved config has no `live` key and `--live-raw` never reached
        measure(): the live number could not be published from the raw that
        held the transaction (2026-11-18).
        """
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            out = p/'measure/rungs/04-isolation'
            report = out/'2026-11-18-05'
            raw = p/'raw'
            report.mkdir(parents=True); raw.mkdir()
            saved = dict(staged=True, definitions='d.tsv', census=str(p), native_vmlinux='native',
                         boot=dict(aot_vmlinux='aot'),
                         # What a boot writes: the export manifest, which labels every
                         # admitted body `trusted`. A resume that keeps it publishes a
                         # blank `verified` even when a census answered the same image.
                         verdicts=str(p/'export-manifest.json'))
            (report/'config.json').write_text(json.dumps(saved))
            (report/'result.json').write_text(json.dumps(dict(
                status='passed', stage='image-tiers', error='', raw=str(raw),
                completed_items=[], timestamp='2026-11-18T17:16:28+00:00')))
            # No tree recipe here, so the configuration comes from the label;
            # with a tree the tree's own record decides it.
            recipe = dict(saved, measurement_rung='04-isolation', tree=str(p/'tree'),
                          live=dict(command=['true'], arms=dict(aot='aot'), outputs=[dict(file='during.txt')]),
                          verification_census=str(p/'census'))
            (p/'tree/inputs').mkdir(parents=True)
            (p/'recipe.json').write_text(json.dumps(recipe))
            with patch.object(measure, 'measure', return_value=0) as execution:
                self.assertEqual(measure.measurement_main([
                    '--config', str(p/'recipe.json'), '--out', str(p/'measure'), '--raw', str(raw),
                    '--verdicts', str(p/'census'), '--live-raw', str(raw), '--resume']), 0)
            supplied = execution.call_args.args[0]
            # The saved config had no `live`, so a resume without this merge
            # publishes a boot report and leaves the live number unknown.
            self.assertEqual(supplied['live'], recipe['live'])
            # A verdict record named for this publication wins over the one the
            # boot saved. Keeping the saved export manifest is what published a
            # blank `verified` while the image's own census answered 22,061 of
            # 31,750 (04-isolation 11-18, 02-network 11-19).
            self.assertEqual(supplied['verdicts'], str((p/'census').resolve()))
            self.assertNotEqual(supplied['verdicts'], saved['verdicts'])
            # The rung's census is measured after its boot, so the boot's saved
            # config has no `verification_census`; the merge is what lets the
            # resuming publish fill number 4's build-time half instead of
            # leaving it blank (02-network, 11-19).
            self.assertEqual(supplied['verification_census'], str(p/'census'))
            self.assertTrue(execution.call_args.kwargs['resume'])
            self.assertEqual(execution.call_args.kwargs['live_raw'], raw,
                             'the live folder reaches measure() on a resume too')

    def test_a_resume_publishes_under_the_attempt_it_continues(self):
        """The tree may have switched rung since an attempt was published.

        On 2026-11-19 the tree held 02-network while 01-minimal's boot was
        still being published: the tree's record sent the resume into
        02-network's folder, rewrote its 2026-11-15 report from a 2026-11-15
        raw and left 01-minimal's live number unpublished. An explicit --rung
        names the attempt a resume continues; a fresh run keeps taking the
        tree's record, so an unlabelled command cannot mislabel numbers.
        """
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            out = p/'measure/rungs/01-minimal'
            report = out/'2026-11-19'
            raw = p/'raw'
            report.mkdir(parents=True); raw.mkdir()
            (p/'tree/inputs').mkdir(parents=True)
            (p/'tree/inputs/measurement.json').write_text(json.dumps(dict(measurement_rung='02-network')))
            (report/'config.json').write_text(json.dumps(dict(
                staged=True, measurement_rung='01-minimal', tree=str(p/'tree'),
                definitions='d.tsv', census=str(p), native_vmlinux='native')))
            (report/'result.json').write_text(json.dumps(dict(
                status='passed', stage='inputs', error='', raw=str(raw),
                completed_items=[], timestamp='2026-11-19T07:27:54+00:00')))
            with patch.object(measure, 'measure', return_value=0) as execution:
                self.assertEqual(measure.measurement_main([
                    '--config', str(report/'config.json'), '--out', str(p/'measure'),
                    '--rung', '01-minimal', '--resume']), 0)
            self.assertEqual(execution.call_args.args[0]['measurement_rung'], '01-minimal')
            self.assertEqual(execution.call_args.args[1].parent.name, '01-minimal')

            # File observations remain raw data, not resume preconditions.
            attempt = p/'observed'
            attempt.mkdir()
            (attempt/'definitions.tsv').write_text('id\tfunction\n0\tf\n')
            (attempt/'compilation.json').write_text(json.dumps([
                dict(function='f', stage='compiled')]))
            for name in ('native.vmlinux', 'aot.vmlinux', 'native.bzImage', 'aot.bzImage'):
                (attempt/name).write_bytes(b'original')
            config = dict(definitions=str(attempt/'definitions.tsv'), census=str(attempt),
                measurement_rung='04-isolation', native_vmlinux=str(attempt/'native.vmlinux'),
                boot=dict(aot_vmlinux=str(attempt/'aot.vmlinux'),
                    native_image=str(attempt/'native.bzImage'),
                    aot_images=dict(aot=str(attempt/'aot.bzImage'))))
            output, raw = attempt/'2026-11-19.csv', attempt/'raw'
            source_state = attempt/'source-state.json'
            source_state.write_text(json.dumps(dict(repository=dict(commit='configured'),
                                                    kernel=dict(commit='configured-kernel'))))
            config['source_state'] = str(source_state)
            with patch.object(measure, 'run_step') as stage, \
                    patch.object(measure, 'image_definitions',
                                 return_value=[dict(id='0', function='f')]) as definitions, \
                    patch.object(measure, 'image_tiers',
                                 return_value=[dict(function='f', tier='trusted')]), \
                    patch.object(measure, 'compare_stderr'):
                self.assertEqual(measure.measure(config, output, raw), 0)
                inputs = raw/'image-inputs.json'
                observed = inputs.read_bytes()
                self.assertEqual(len(json.loads(observed)), 4)
                saved_source = json.loads((raw/'config.json').read_text())['source_state_observation']
                self.assertEqual(saved_source['record']['repository']['commit'], 'configured')
                source_state.write_text(json.dumps(dict(repository=dict(commit='later-tree'))))
                self.assertEqual(measure.measure(config, output, raw, resume=True), 0)
                self.assertEqual(json.loads((output.with_suffix('')/'result.json').read_text())[
                    'source_state_observation'], saved_source)
                stage.reset_mock()
                definitions.reset_mock()
                report = output.with_suffix('')
                receipt = (report/'result.json').read_bytes()
                rows = output.read_bytes()
                before = (attempt/'native.bzImage').stat()
                # Same filename and size, different make timestamp.
                (attempt/'native.bzImage').write_bytes(b'replaced')
                os.utime(attempt/'native.bzImage',
                         ns=(before.st_atime_ns, before.st_mtime_ns+1_000_000))
                self.assertEqual(measure.measure(config, output, raw, resume=True), 0)
                stage.assert_called()
                definitions.assert_called()
                self.assertEqual(inputs.read_bytes(), observed)

                inputs.rename(raw/'retained-image-inputs.json')
                self.assertEqual(measure.measure(config, output, raw, resume=True), 0)
                stage.assert_called()
                self.assertFalse(inputs.exists(), 'do not backfill old boots from current images')
                receipt = (report/'result.json').read_bytes()
                rows = output.read_bytes()
                with patch.object(measure, 'image_inputs',
                                  side_effect=AssertionError('republish must not read images')):
                    self.assertEqual(measure.measurement_main([
                        '--republish', str(report), '--out', str(attempt/'published')]), 0)
                published = attempt/'published/rungs/04-isolation/2026-11-19'
                self.assertEqual(published.with_suffix('.csv').read_bytes(), rows)
                self.assertEqual((published/'result.json').read_bytes(), receipt)

        self._resume_accepts_a_raw_whose_images_still_match()
        self._retained_record_uses_its_saved_image_observation()

    def _retained_record_uses_its_saved_image_observation(self):
        """Current file mtimes do not establish a retained attempt's inputs."""
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            raw = p/'raw'
            raw.mkdir()
            read_image, later_image = p/'read.bzImage', p/'later.bzImage'
            read_image.write_bytes(b'old')
            later_image.write_bytes(b'new')
            start = 1_000_000_000
            for name in (read_image, later_image):
                os.utime(name, ns=(start*10**9, start*10**9))
            config = dict(native_vmlinux=str(read_image),
                          boot=dict(native_image=str(later_image),
                                    aot_image=str(read_image)))
            saved = raw/'image-inputs.json'
            saved.write_text(json.dumps(measure.image_inputs(config)))
            later_image.write_bytes(b'replacement with more bytes')
            os.utime(later_image, ns=((start+60)*10**9,)*2)
            read_image.rename(p/'moved.bzImage')
            with patch.object(measure, 'image_inputs', side_effect=AssertionError('current image read')):
                identity = measure.image_identity(raw)
            state = {Path(fact['path']).name: fact['state'] for fact in identity}
            self.assertEqual(set(state.values()),
                             {'recorded at attempt start; execution unestablished'})
            self.assertEqual({Path(fact['path']).name: fact['bytes'] for fact in identity},
                             {'read.bzImage': 3, 'later.bzImage': 3})
            self.assertEqual({fact['mtime_ns'] for fact in identity}, {start*10**9})
            saved.rename(raw/'old-image-inputs.json')
            self.assertEqual(measure.image_identity(raw), [])

    def _resume_accepts_a_raw_whose_images_still_match(self):
        """The gate lets a genuine continuation through, unchanged."""
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            raw, out = p/'raw', p/'out'
            raw.mkdir()
            (p/'native.vmlinux').write_bytes(b'k')
            (p/'d.tsv').write_text('function,native_section,offset,size,replacement\n')
            config = dict(staged=True, measurement_rung='01-minimal',
                          definitions=str(p/'d.tsv'), census=str(p),
                          native_vmlinux=str(p/'native.vmlinux'))
            (p/'source-state.json').write_text(json.dumps(dict(repository=dict(commit='today'))))
            config['source_state'] = str(p/'source-state.json')
            (raw/'image-inputs.json').write_text(json.dumps(measure.image_inputs(config)))
            report = p/'measure/rungs/01-minimal/2026-11-19.csv'
            # The gate is what this asserts: with a matching record the attempt
            # gets past it and publishes a report. The stages then run against
            # a one-byte "ELF" and fail, and `image_inputs` is recorded only by
            # publish_measurement -- a refused resume leaves the old report and
            # writes no such receipt.
            measure.measure(config, report, raw, resume=True)
            published = json.loads((report.with_suffix('')/'result.json').read_text())
            self.assertEqual(published['image_inputs'], str(raw/'image-inputs.json'))
            self.assertIsNone(published['source_state_observation'])

    def test_placement_comes_from_the_elf_and_verdicts_from_their_own_record(self):
        """The image carries placement; the tier is a label, never a byte."""
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            text = 'function,native_section,offset,size,replacement\n' \
                   'f,.text.f,0,8,jit\n' \
                   'alias,.text.f,0,8,jit\n' \
                   'g,.text.g,8,8,jit\n' \
                   'h,.text.h,16,8,native\n'
            (p/'image.c').write_text(
                'const char __ebpfos_aot_tiers_start[] = '+json.dumps(text)+';\n'
                '__asm__(".globl __ebpfos_aot_tiers_end\\n.set __ebpfos_aot_tiers_end, '
                '__ebpfos_aot_tiers_start + '+str(len(text))+'");\n'
                'void f(void) {}\n')
            subprocess.run(['clang-18', '-nostdlib', '-no-pie', '-Wl,-e,f',
                            str(p/'image.c'), '-o', str(p/'image')], check=True)
            # `alias` has no entry of its own: it shares `.text.f` with `f`, so
            # it takes f's verdict. `h` was admitted by nothing.
            (p/'verdicts.json').write_text(json.dumps([
                dict(function='f', section='.text.f', tier='verified'),
                dict(function='g', section='.text.g', tier='trusted')]))
            rows = measure.image_tiers(p/'image', p/'verdicts.json')
            self.assertEqual({r['function']: r['tier'] for r in rows},
                             {'f': 'verified', 'alias': 'verified',
                              'g': 'trusted', 'h': 'native'})
            # The same image, the same placement, a different verdict record:
            # only the labels change, which is what "relinks nothing" means.
            (p/'other.json').write_text(json.dumps([
                dict(function='f', section='.text.f', tier='trusted'),
                dict(function='g', section='.text.g', tier='verified')]))
            other = measure.image_tiers(p/'image', p/'other.json')
            self.assertEqual([r['offset'] for r in other], [r['offset'] for r in rows])
            self.assertEqual({r['function']: r['tier'] for r in other},
                             {'f': 'trusted', 'alias': 'trusted',
                              'g': 'verified', 'h': 'native'})
            # With no verdict record an image linked before 2026-11-16 still
            # reads: its own column was the verdict. A placement-only image
            # has nothing admitted for it, so every row is native.
            self.assertEqual([r['tier'] for r in measure.image_tiers(p/'image')],
                             ['native']*4)

    def test_a_census_is_a_verdict_record_and_the_manifest_answers_its_gaps(self):
        """A census answers `verified`; what its loader lost keeps the export's label.

        The export manifest labels every admitted body `trusted`, so a run built
        from it alone reports no verified number at all (2026-11-19: 22,061
        verified definitions of the isolation image). A census's `incomplete`
        status is not a refusal either: its loader lost that definition, and
        calling it native would delete a body the image runs.
        """
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            text = ('function,native_section,offset,size,replacement\n'
                    'a,.text.a,0,8,jit\nb,.text.b,8,8,jit\nc,.text.c,16,8,jit\nd,.text.d,24,8,jit\n')
            (p/'image.c').write_text(
                'const char __ebpfos_aot_tiers_start[] = '+json.dumps(text)+';\n'
                '__asm__(".globl __ebpfos_aot_tiers_end\\n.set __ebpfos_aot_tiers_end, '
                '__ebpfos_aot_tiers_start + '+str(len(text))+'");\n'
                'void a(void) {}\n')
            subprocess.run(['clang-18', '-nostdlib', '-no-pie', '-Wl,-e,a',
                            str(p/'image.c'), '-o', str(p/'image')], check=True)
            census = p/'census'
            census.mkdir()
            (census/'entries.csv').write_text(
                'object,program,function,status\n'
                'object-0_0.o,a,a,verified\n'
                'object-0_1.o,b,b,rejected\n'
                'object-0_2.o,c,c,incomplete\n')
            (p/'manifest.json').write_text(json.dumps([
                dict(function=name, section='.text.'+name, tier='trusted')
                for name in 'abcd']))
            tiers = {row['function']: row['tier']
                     for row in measure.image_tiers(p/'image', census, p/'manifest.json')}
            # `d` is in no census row: the export admitted it, so it is trusted.
            # `c` was tried and lost, not refused: also the export's label.
            self.assertEqual(tiers, {'a': 'verified', 'b': 'trusted', 'c': 'trusted', 'd': 'trusted'})

    def test_stderr_difference_is_recorded_without_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            for arm, data in [('native', b''), ('aot', b'unexpected error\n')]:
                place = p/('00-'+arm)
                place.mkdir()
                (place/'busybox.stderr.gz').write_bytes(gzip.compress(data))
            measure.compare_stderr(dict(cycles=1, workloads=[dict(name='busybox')]), p)
            rows = list(csv.DictReader((p/'stderr-comparison.csv').open()))
            self.assertEqual(rows[0]['matched'], '0')

    def test_a_timing_is_published_beside_the_comparison_it_ran_with(self):
        """A timed workload carries its `matched` cell, and the mismatch refuses nothing.

        Removing the output-mismatch refusal left the numbers without the fact
        that decides what they mean: a timing whose two arms printed different
        output is not a paired number. The comparison is published next to it
        and the paper selects `matched=1`.
        """
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            (raw/'boot').mkdir()
            (raw/'boot/timings.csv').write_text(
                'cycle,arm,workload,nanoseconds,ns_per_operation\n'
                '0,native,busybox,100,10\n0,aot,busybox,120,12\n0,aot,virtio,90,9\n')
            (raw/'boot/comparison.csv').write_text(
                'cycle,workload,matched\n0,busybox,True\n0,virtio,False\n')
            (raw/'boot/stderr-comparison.csv').write_text(
                'cycle,workload,matched\n0,busybox,1\n0,virtio,0\n')
            rows = measure.comparison_rows(raw)
            self.assertEqual([(r['workload'], r['matched'], r['stderr']) for r in rows],
                             [('busybox', 'True', '1'), ('busybox', 'True', '1'),
                              ('virtio', 'False', '0')])
            self.assertEqual([r['nanoseconds'] for r in rows], ['100', '120', '90'])
            # No comparison record at all stays blank, never a fabricated match.
            self.assertEqual(measure.comparison_rows(raw/'missing'), [])

    def test_the_attempts_kernel_pin_is_read_from_its_own_record(self):
        """Each row names the kernel it was configured on.

        The pin is the configuration-time record's own field, read beside the
        six numbers so the row can be placed against the kernel it came from;
        an attempt with no record says so rather than inheriting today's pin
.
        """
        config = dict(source_state_observation=dict(record=dict(kernel=dict(commit='7538567c23'))))
        self.assertEqual(measure.kernel_pin(config), '7538567c23')
        self.assertEqual(measure.kernel_pin({}), '')
        self.assertEqual(measure.kernel_pin(dict(source_state_observation=dict(record=None))), '')

    def test_each_publish_records_what_the_image_paths_hold(self):
        """A later pass appends its own observation instead of refusing.

        The attempt-start record describes the start; a resumed publish reads
        whatever is on disk then, and with no comparison a swapped image is
        invisible. Both observations are kept, side by side, in publish order
.
        """
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            image, kernel = p/'aot.vmlinux', p/'native.vmlinux'
            image.write_bytes(b'first')
            kernel.write_bytes(b'kernel')
            config = dict(native_vmlinux=str(kernel), boot=dict(aot_vmlinux=str(image)))
            measure.record_image_observations(config, p, 'inputs')
            image.write_bytes(b'second image, longer')
            os.utime(image, ns=(2_000_000_000*10**9,)*2)
            measure.record_image_observations(config, p, 'live')
            rows = list(csv.DictReader((p/'image-observations.csv').open()))
            by_stage = {row['stage']: {Path(r['path']).name: r['bytes'] for r in rows if r['stage'] == row['stage']}
                        for row in rows}
            self.assertEqual(by_stage['inputs'][image.name], '5')
            self.assertEqual(by_stage['live'][image.name], '20')
            self.assertEqual(by_stage['live'][kernel.name], '6')
            self.assertNotIn('refused', (p/'image-observations.csv').read_text())

    def test_joined_transaction_takes_run_files_from_any_leaf_and_keeps_each_leafs_answer(self):
        # A leaf folder, not a plan label, holds the guest files once a batch is
        # split by halving; taking the label from the plan alone raised
        # StopIteration after 11-15's 6,403 leaves and no joined receipt was
        # ever written, so live_replaceable stayed empty.
        from tools.eval.live_transaction import join_arms
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            def guest(arm, label, receipt=None, run_files=True):
                place = raw/arm/label
                (place/'run').mkdir(parents=True)
                (place/'run-command.json.gz').write_bytes(gzip.compress(b'{}'))
                if run_files:
                    for name in ('launch.rc.gz', 'during.txt.gz'):
                        (place/'run'/name).write_bytes(gzip.compress(b'output\n'))
                if receipt is not None:
                    (place/'run/transaction.json.gz').write_bytes(gzip.compress(json.dumps(receipt).encode()))
            guest('native', 'batch-000-c00')
            # Two leaves of one split batch: the first wrote no receipt (its
            # loader was killed), the second answered for its own definitions.
            guest('runtime', 'batch-000-c00-a', run_files=False)
            guest('runtime', 'batch-000-c00-b', receipt=dict(
                returncode=0, linked_entries=1, restored_entries=1, pipeline_bugs=0,
                publication_error=0, restoration_error=0, functions=[dict(function='b')],
                publication_attempted=True, function_counts=dict(verified=1, trusted=0, native=0)))
            guest('aot', 'batch-000-c00', receipt=dict(
                returncode=0, linked_entries=1, restored_entries=1, pipeline_bugs=0,
                publication_error=0, restoration_error=0, functions=[dict(function='c')],
                publication_attempted=True, function_counts=dict(verified=0, trusted=2, native=0)))
            join_arms(raw, [('batch-000-c00', [], {})])
            for arm in ('runtime', 'aot'):
                joined = json.loads(gzip.decompress((raw/arm/'run/transaction.json.gz').read_bytes()))
                self.assertEqual([row['function'] for row in joined['functions']],
                                 ['b'] if arm == 'runtime' else ['c'])
                # One arm, one publication attempt: the piece that answered
                # says the arm published, and its per-tier counts stand for
                # the arm rather than for whichever leaf came first.
                self.assertEqual(joined['publication_attempted'], True)
                self.assertEqual(joined['function_counts'],
                                 dict(verified=1, trusted=0, native=0) if arm == 'runtime'
                                 else dict(verified=0, trusted=2, native=0))
                self.assertEqual((raw/arm/'run/during.txt.gz').is_file(), True)
            self.assertEqual((raw/'runtime/run/launch.rc.gz').is_file(), True)


    def test_a_killed_piece_naming_every_target_is_isolated_not_accepted(self):
        # image_link writes one row per planned entry and labels an entry it
        # never loaded `pipeline_bug`, so a piece its guest OOM-killed still
        # names every target. Accepted on that alone, six of fourteen pieces of
        # batch-000 sat at `linked 0` with no `-rest`/`-killer` retry, and the
        # live column stayed empty (raw/case1/20261117/proof-split14).
        from tools.eval.live_transaction import answered, healthy
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)/'aot/batch-000-c00'
            (folder/'run').mkdir(parents=True)
            # Plan fields: object, program, target, tier, frames. The target
            # names the definition the receipt must answer for.
            lines = ['object-0_1.o\tf\tf\tverified\t-',
                     'object-0_2.o\tg\tg\tverified\t-']
            # A killed loader: every planned target named, publication never
            # attempted, both entries labelled pipeline_bug.
            (folder/'run/transaction.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                returncode=0, linked_entries=0, restored_entries=0, pipeline_bugs=2,
                publication_attempted=False, publication_error=0, restoration_error=0,
                function_counts=dict(verified=0, trusted=0, native=0),
                functions=[dict(function='f', tier='pipeline_bug'),
                           dict(function='g', tier='pipeline_bug')])).encode()))
            self.assertEqual(healthy(folder, lines), True)
            self.assertEqual(answered(folder, lines), False)
            # The same receipt with publication attempted is the evidence for
            # both targets, so it must not be isolated a second time.
            (folder/'run/transaction.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                returncode=0, linked_entries=2, restored_entries=2, pipeline_bugs=0,
                publication_attempted=True, publication_error=0, restoration_error=0,
                function_counts=dict(verified=0, trusted=2, native=0),
                functions=[dict(function='f', tier='trusted'),
                           dict(function='g', tier='trusted')])).encode()))
            self.assertEqual((healthy(folder, lines), answered(folder, lines)), (True, True))

    def test_a_live_arm_with_no_receipt_keeps_its_missing_transaction(self):
        from tools.eval.live_transaction import join_arms
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            for arm in ('native', 'runtime', 'aot'):
                place = raw/arm/'batch-000-c00'
                (place/'run').mkdir(parents=True)
                (place/'run-command.json.gz').write_bytes(gzip.compress(b'{}'))
                for name in ('launch.rc.gz', 'during.txt.gz'):
                    (place/'run'/name).write_bytes(gzip.compress(b'output\n'))
            join_arms(raw, [('batch-000-c00', [], {})])
            self.assertFalse((raw/'runtime/run/transaction.json.gz').exists())
            self.assertFalse((raw/'aot/run/transaction.json.gz').exists())

    def test_a_piece_that_lost_a_target_is_the_only_one_halved(self):
        # A receipt is written once, at the end of a load; an OOM kill leaves
        # none, so the whole piece's answers are gone and only then is halving
        # worth a guest. A receipt that names every target is the evidence for
        # all of them even when an object inside it was refused.
        from tools.eval.live_transaction import answered
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)/'piece'
            (folder/'run').mkdir(parents=True)
            lines = ['object.o\ta\ta\tauto\tframes.tsv', 'object.o\tb\tb\tauto\tframes.tsv']
            self.assertFalse(answered(folder, lines))  # no receipt: evidence lost
            (folder/'run/transaction.json.gz').write_bytes(gzip.compress(json.dumps(
                dict(returncode=-22, functions=[dict(function='a'), dict(function='b')])).encode()))
            self.assertFalse(answered(folder, lines))  # named, but publication never ran
            (folder/'run/transaction.json.gz').write_bytes(gzip.compress(json.dumps(
                dict(returncode=-22, publication_attempted=True,
                     functions=[dict(function='a'), dict(function='b')])).encode()))
            self.assertTrue(answered(folder, lines))  # finished: both named
            (folder/'run/transaction.json.gz').write_bytes(gzip.compress(json.dumps(
                dict(returncode=-22, publication_attempted=True, functions=[dict(function='a')])).encode()))
            self.assertFalse(answered(folder, lines))  # b unanswered
        from tools.eval.live_transaction import resumable_pieces, archive_interrupted
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory)
            # A completed export and a failed parent with retained children
            # must never rerun. A stopped child has no final export marker.
            complete = raw/'aot/batch-000-c00-rest/run'
            complete.mkdir(parents=True)
            marker = gzip.compress(b'0\n')
            (complete/'launch.rc.gz').write_bytes(marker)
            stopped = raw/'aot/batch-000-c00-part01'
            stopped.mkdir()
            (stopped/'serial.gz').write_bytes(b'partial observation')
            work = raw/'aot/work-batch-000-c00-part01'
            work.mkdir()
            (work/'image.tsv').write_text('original plan\n')
            pieces = resumable_pieces(raw)
            self.assertIn(('aot','batch-000-c00-rest'),pieces)
            # The parent itself is retained only if its raw folder exists.
            (raw/'aot/batch-000-c00').mkdir()
            self.assertIn(('aot','batch-000-c00'),resumable_pieces(raw))
            self.assertNotIn(('aot','batch-000-c00-part01'),pieces)
            saved = archive_interrupted(raw,'aot','batch-000-c00-part01')
            self.assertFalse(stopped.exists())
            self.assertEqual((saved/'guest/serial.gz').read_bytes(),b'partial observation')
            self.assertEqual((saved/'work/image.tsv').read_text(),'original plan\n')
            self.assertEqual((complete/'launch.rc.gz').read_bytes(),marker)

    def test_the_object_the_killed_loader_named_is_retried_alone(self):
        # The loader prints `loading <object>` before each object and writes its
        # receipt once, at the end; a guest killed mid-load leaves that line as
        # the only record of where it died.
        from tools.eval.live_transaction import loading_object
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)/'piece'
            (folder/'run').mkdir(parents=True)
            self.assertIsNone(loading_object(folder))  # nothing to read
            (folder/'run/link.out.gz').write_bytes(gzip.compress(
                b'loading\tobject-0_1.o\nloaded\ta\tverified\t1\t2\n'
                b'loading\tobject-0_7140.o\n'))
            self.assertEqual(loading_object(folder), 'object-0_7140.o')
            (folder/'run/link.out.gz').write_bytes(gzip.compress(b'no objects\n'))
            self.assertIsNone(loading_object(folder))

    def test_a_killed_piece_is_cut_to_the_objects_the_guest_carried(self):
        """The isolation level shrinks by the guest's capacity, not by one.

        A 6 GiB guest carried a median of 20 objects and as many as 51 in the
        2026-11-18 run. Removing only the object the loader died on turned a
        133-object piece into 132 whole plus the killer alone, so the piece
        needed one level per object: 25 of 322 pieces published in five hours.
        """
        from tools.eval.live_transaction import carried, isolate_parts
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)/'piece'
            (folder/'run').mkdir(parents=True)
            self.assertEqual(carried(folder), 0)  # no output: no evidence
            (folder/'run/link.out.gz').write_bytes(gzip.compress(
                b'loading\tobject-0_1.o\nloaded\ta\tverified\t1\t2\n'
                b'loading\tobject-0_2.o\nloaded\tb\tverified\t3\t4\n'
                b'loading\tobject-0_3.o\n'))
            self.assertEqual(carried(folder), 2)
        lines = ['object-0_%d.o\tf%d\tf%d\tverified\t-' % (i, i, i) for i in range(133)]
        parts = isolate_parts(lines, 38)
        # ceil(133/38) = 4 parts, cut evenly: the same number of levels, and
        # no tiny last part left to carry the heavy object alone.
        self.assertEqual([len(part) for part in parts], [34, 34, 34, 31])
        self.assertEqual(sum(parts, []), lines)  # every entry once, in order
        # A part that fits the count stays whole. An unknown count (0) is one
        # object, which still shrinks; a count of the whole piece fits it.
        self.assertEqual(isolate_parts(lines, 200), [lines])
        self.assertEqual(len(isolate_parts(lines, 0)), 133)
        self.assertEqual(isolate_parts(lines, 133), [lines])




if __name__ == '__main__':
    unittest.main()
