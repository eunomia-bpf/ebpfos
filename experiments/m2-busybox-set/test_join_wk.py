#!/usr/bin/env python3
"""Report-accounting controls, not kernel fixtures or execution evidence."""
import unittest
import gzip
import io
import json
import tarfile
import tempfile
from pathlib import Path
from unittest.mock import patch
from join_wk import admitted_functions, closure_complete, measure, read_run, status, iter_run_members


def row(name, admitted=True):
    return dict(function=name, compiled=True, admitted=admitted,
                global_root_verified=admitted, rc=0 if admitted else -1,
                verification='admitted' if admitted else 'verifier_failure', compiler_stage='compiled')


def node(name, callees='', indirect=0):
    return dict(function=name, callees=callees, indirect=indirect)


class JoinTests(unittest.TestCase):
    def test_compressed_batch_matches_directory_without_extraction(self):
        caller = dict(row('caller'), rc=-13, own_body_verdict='admitted', closure_complete=False)
        members = {'summary.json.gz': json.dumps(dict(denominator=1, measured=1, diagnostic=False)),
                   'per-function.jsonl.gz': json.dumps(caller)+'\n',
                   'functions.tsv.gz': 'function\tcallees\tindirect\ncaller\tmissing\t0\n',
                   'identity.json.gz': json.dumps({'llvm': 'recorded compiler'})}
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)/'wk-compressed'; run.mkdir()
            packed = run.with_name(run.name+'.tar.gz')
            for name, text in members.items(): (run/name).write_bytes(gzip.compress(text.encode()))
            expected = read_run(run)
            with tarfile.open(packed, 'w:gz') as archive: archive.add(run, arcname=run.name)
            for path in run.iterdir(): path.unlink()
            run.rmdir()
            for source in (run, packed):
                self.assertEqual(read_run(source), expected)
                identities = {name: json.loads(gzip.decompress(stream.read())) for name, stream in
                              iter_run_members(source, ('identity.json.gz',))}
                self.assertEqual(identities['identity.json.gz'], {'llvm': 'recorded compiler'})
            self.assertFalse(run.exists())

    def test_archived_baseline_preserves_named_success_after_failed_load(self):
        caller=dict(row('caller'),rc=-13,own_body_verdict='admitted',closure_complete=False)
        hidden=dict(row('hidden',False),rc=0,own_body_verdict='not_checked',closure_complete=False)
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder); history=root/'results/wk-history'; history.mkdir(parents=True)
            members={'summary.json.gz':json.dumps(dict(denominator=2,measured=2,diagnostic=False)),
                     'per-function.jsonl.gz':'\n'.join(map(json.dumps,[caller,hidden]))+'\n',
                     'functions.tsv.gz':'function\tcallees\tindirect\ncaller\thidden\t0\nhidden\t\t0\n'}
            with tarfile.open(history/'wk-retained.tar.gz','w:gz') as archive:
                for name, text in members.items():
                    compressed=gzip.compress(text.encode()); info=tarfile.TarInfo(name)
                    info.size=len(compressed); archive.addfile(info,io.BytesIO(compressed))
            with patch('join_wk.ROOT',root):
                rows,graph,summary,aux=read_run(root/'results/wk-retained',comparison_only=True)
            self.assertEqual(admitted_functions(rows),{'caller'})
            self.assertEqual({r['function'] for r in graph},{'caller','hidden'})
            self.assertEqual(summary['measured'],2)
            self.assertEqual(aux,[])
            self.assertFalse(any(r['closure_complete'] for r in rows))
            self.assertFalse((root/'results/wk-retained').exists())

    def test_new_l1_guest_does_not_claim_canonical_image_or_prior_gain(self):
        result=measure([dict(row('leaf'),own_body_verdict='admitted')],[node('leaf')],
                       dict(denominator=1,measured=1,diagnostic=False,closure_complete=1,
                            measurement='per-subprogram'),set())
        result['guest']=dict(image_sha256='61da9cee9f084d2e',
                             btf_sha256='9431341359ad2d76',kernel_build='/actual-l1-build')
        report=status(result,Path('/recorded'))
        self.assertIn('61da9cee9f08',report)
        self.assertIn('9431341359ad',report)
        self.assertIn('/actual-l1-build',report)
        self.assertNotIn('Linux `2d3e88d9f`',report)
        self.assertIn('needs two comparable full batches',report)

    def test_discarding_stock_logs_preserves_unmeasured_limit(self):
        for level in (1,2):
            result=measure([dict(row('leaf'),own_body_verdict='admitted')],[node('leaf')],
                           dict(denominator=1,measured=1,diagnostic=False,closure_complete=1,
                                measurement='per-subprogram',
                                measurement_protocol=dict(verifier_log_level=level)),set())
            report=status(result,Path('/recorded'))
            self.assertEqual('missing named checks remain unmeasured' in report,level==1)
            self.assertEqual(result['admitted'],1)

    def test_measurement_repair_names_the_current_batch_change(self):
        repair='Distinct BTF function names resolve the observed source-name collision'
        result=measure([dict(row('leaf'),own_body_verdict='admitted')],[node('leaf')],
                       dict(denominator=1,measured=1,diagnostic=False,closure_complete=1,
                            measurement='per-subprogram',measurement_repair=repair),set())
        report=status(result,Path('/recorded'))
        self.assertIn(repair,report)
        self.assertNotIn('changed verification order',report)

    def test_named_body_success_survives_a_later_callee_failure(self):
        caller=dict(row('caller'),rc=-13,own_body_verdict='admitted')
        callee=dict(row('callee',False),own_body_verdict='rejected')
        result=measure([caller,callee],[node('caller','callee'),node('callee')],
                       dict(denominator=2,measured=2,diagnostic=False,
                            closure_complete=0,measurement='per-subprogram',
                            attribution_delta=dict(admitted=1,closure_complete=0)),set())
        self.assertEqual(result['admitted'],1)
        self.assertEqual(result['closure_complete'],0)
        self.assertIn('Stock own-body admitted',status(result,Path('/recorded')))
        self.assertIn('No compiler gain.',status(result,Path('/recorded')))

    def test_a_stopped_body_is_not_named_body_admission(self):
        stopped=dict(row('caller'),rc=-13,own_body_verdict='not_checked')
        with self.assertRaisesRegex(ValueError,'named global-root verification'):
            closure_complete([stopped],{'caller':node('caller')})

    def test_private_mutable_baseline_limitation_survives_join(self):
        for external in [False,True]:
            rows=[dict(row('leaf'),shared_state_external=external)]
            result=measure(rows,[node('leaf')],
                           dict(denominator=1,measured=1,diagnostic=False,closure_complete=1),set())
            self.assertEqual(result['admitted'],1)
            self.assertEqual(result['shared_state_external'],external)
            self.assertEqual('Baseline limitation:' in status(result,Path('/recorded')),not external)

    def test_pending_stock_collection_cannot_be_published(self):
        result=measure([row('leaf')],[node('leaf')],
                       dict(denominator=1,measured=1,diagnostic=False,closure_complete=None,collection_complete=False),set())
        self.assertFalse(result['full_batch'])
        self.assertIsNone(result['wk_closure_count_agrees'])
        with self.assertRaises(ValueError):status(result,Path('/pending'))

    def test_recovered_table_does_not_invent_wk_agreement(self):
        result=measure([row('leaf')],[node('leaf')],
                       dict(denominator=1,measured=1,diagnostic=False,closure_complete=None,collection_complete=True),set())
        self.assertTrue(result['full_batch'])
        self.assertEqual(result['closure_complete'],1)
        self.assertIsNone(result['wk_closure_count_agrees'])

    def test_program_load_without_named_root_verification_is_not_admission(self):
        hidden=row('hidden',False)
        hidden.update(rc=0,global_functions=2,verification='not_global')
        self.assertEqual(closure_complete([hidden],{'hidden':node('hidden')}),set())
        hidden['admitted']=True
        with self.assertRaisesRegex(ValueError,'named global-root verification'):
            closure_complete([hidden],{'hidden':node('hidden')})

    def test_legacy_admission_without_named_root_evidence_cannot_be_published(self):
        legacy=row('leaf'); del legacy['global_root_verified']
        with self.assertRaisesRegex(ValueError,'named global-root verification'):
            measure([legacy],[node('leaf')],dict(denominator=1,measured=1,diagnostic=False,closure_complete=1),set())

    def test_admitted_cycle_and_bad_callee_propagation(self):
        inventory = [node('caller','a'),node('a','b'),node('b','a')]
        graph = {r['function']:r for r in inventory}
        self.assertEqual(closure_complete([row(n) for n in graph], graph),set(graph))
        self.assertEqual(closure_complete([row('caller'),row('a'),row('b',False)], graph),set())

    def test_external_native_dependency_blocks_loaded_caller(self):
        graph = {'caller':node('caller','leaf'),'leaf':node('leaf','native_only')}
        self.assertEqual(closure_complete([row(n) for n in graph],graph),set())

    def test_unresolved_targets_propagate(self):
        graph = {'caller':node('caller','leaf'),'leaf':node('leaf',indirect=1)}
        self.assertEqual(closure_complete([row(n) for n in graph],graph),set())

    def test_unmeasured_helper_is_not_admission(self):
        graph = {'caller':node('caller','helper'),'helper':node('helper')}
        self.assertEqual(closure_complete([row('caller')],graph),set())

    def test_admitted_auxiliary_closes_caller_without_inflating_source_count(self):
        result=measure([row('caller')],[node('caller','helper'),node('helper')],
                       dict(denominator=1,measured=1,diagnostic=False,closure_complete=1),
                       {'caller','helper'},[row('helper')],{'caller'})
        self.assertTrue(result['full_batch'])
        self.assertEqual((result['measured'],result['compiled'],result['admitted'],result['closure_complete']),(1,1,1,1))
        self.assertEqual(result['core']['closure_complete'],2)
        self.assertEqual(result['auxiliary']['closure_complete'],1)
        self.assertEqual(result['configured_image']['closure_complete'],1)
        self.assertEqual(result['unmeasured_graph_nodes'],0)
        self.assertTrue(result['wk_closure_count_agrees'])

    def test_auxiliary_assembly_image_body_counts_only_in_configured_share(self):
        result=measure([row('caller')],[node('caller','assembly'),node('assembly')],
                       dict(denominator=1,measured=1,diagnostic=False,closure_complete=1),
                       set(),[row('assembly')],{'caller','assembly','missing'})
        self.assertEqual(result['closure_complete'],1)
        self.assertEqual(result['configured_image'],dict(total=3,measured=2,admitted=2,closure_complete=2))

    def test_rejected_auxiliary_still_blocks_caller(self):
        result=measure([row('caller')],[node('caller','helper'),node('helper')],
                       dict(denominator=1,measured=1,diagnostic=False,closure_complete=0),
                       set(),[row('helper',False)])
        self.assertEqual(result['closure_complete'],0)

    def test_duplicate_auxiliary_cannot_be_credited(self):
        with self.assertRaises(ValueError):
            measure([row('leaf')],[node('leaf')],
                    dict(denominator=1,measured=1,diagnostic=False,closure_complete=1),
                    set(),[row('leaf')])

    def test_partial_and_diagnostic_cannot_be_published(self):
        for denominator, diagnostic in [(2,False),(1,True)]:
            result=measure([row('leaf')],[node('leaf')],dict(denominator=denominator,measured=1,diagnostic=diagnostic,closure_complete=1),{'leaf'})
            self.assertFalse(result['full_batch'])
            with self.assertRaises(ValueError):status(result,Path('/diagnostic'))

    def test_duplicate_outcomes_do_not_inflate_headline(self):
        with self.assertRaises(ValueError):
            measure([row('leaf'),row('leaf')],[node('leaf')],dict(denominator=2,measured=2,diagnostic=False,closure_complete=1),{'leaf'})


if __name__=='__main__':unittest.main()
