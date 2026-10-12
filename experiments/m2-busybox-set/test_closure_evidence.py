#!/usr/bin/env python3
"""Reject observed accounting hazards: probes, missing edges and partial logs."""
import unittest
from closure_evidence import join, source_btf_matches
from closure_analysis import analyze

SOURCE='caller\tcallee\tkind\nroot\t\tdefinition\nroot\tleaf\tdirect\nleaf\t\tdefinition\n'
FINAL='caller\tcallee\tkind\nentry\t\tdefinition\nentry\troot\tdirect\nroot\t\tdefinition\nroot\tleaf\tdirect\nleaf\t\tdefinition\n'
LOG='V_CPUS=4\nCASE 0 0 3\nCASE 0 1 4\nV_CLOSURE_RC=0\n'
SUMMARY={'functions':['root'],'compiled':1,'admitted':1,'running':1,
         'external_source_dependencies':0,'differences':0,'cases':2}


class Evidence(unittest.TestCase):
    def test_complete_program_admission_counts_source_not_fixture(self):
        result=join(SOURCE,FINAL,{'entry':['entry','root','leaf']},LOG,LOG,SUMMARY)
        self.assertEqual(result[0]['admitted_source_functions'],['leaf','root'])
        nodes=[{'function':n,'callees':['leaf'] if n=='root' else [],'idioms':[],
                'declaration':False,'indirect_sites':0} for n in ['root','leaf','caller']]
        nodes[-1]['callees']=['root']
        measured=analyze({'call_graph':nodes,'functions':nodes,'image_functions':['root','leaf','caller']},
                         ['root','leaf','caller'],{},result)
        self.assertEqual(measured['confirmed_closure_complete'],2)
        self.assertEqual(measured['configured_first_structural_barrier'],
                         {'closed_direct_graph_admitted':2,'closed_direct_graph_unverified':1})
        self.assertIsNone(measured['cohort_closures'][2]['closure_compiled_admitted'])
        self.assertEqual(measured['cohort_closures'][2]['missing_function_proofs'],['caller'])

    def test_helper_bodies_are_checked_even_when_summary_names_only_roots(self):
        summary={**SUMMARY,'functions':['root'],'compiled':1,'admitted':1,'running':1}
        result=join(SOURCE,FINAL,{'entry':['entry','root','leaf']},LOG,LOG,summary)
        self.assertEqual(result[0]['admitted_source_functions'],['leaf','root'])

    def test_generated_helper_receipt_is_separate_from_source_and_probe(self):
        final=FINAL.replace('root\tleaf\tdirect\n',
            'root\tgenerated\tdirect\ngenerated\t\tdefinition\ngenerated\tleaf\tdirect\n')
        result=join(SOURCE,final,{'entry':['entry','root','generated','leaf']},LOG,LOG,SUMMARY)
        self.assertEqual(result[0]['compiled_source_functions'],['leaf','root'])
        self.assertEqual(result[0]['admitted_source_functions'],['leaf','root'])
        self.assertEqual(result[0]['compiled_auxiliary_functions'],['generated'])
        self.assertEqual(result[0]['admitted_auxiliary_functions'],['generated'])
        nodes=[{'function':name,'callees':callees,'declaration':False,'indirect_sites':0,
                'compiler_generated':name=='generated'} for name,callees in
               [('root',['generated']),('generated',['leaf']),('leaf',[])]]
        measured=analyze({'call_graph':nodes,'functions':nodes,'image_functions':['root','leaf']},
                         ['root','leaf'],{},result)
        self.assertEqual(measured['confirmed_closure_complete'],2)

    def test_inlined_source_requires_surviving_instructions_in_verified_owner(self):
        summary={**SUMMARY,'functions':['root'],'compiled':1,'admitted':1,'running':1}
        final=FINAL.replace('root\tleaf\tdirect\n','').replace('leaf\t\tdefinition\n','')
        inline=[{'containing_function':'root','inlined_source':'leaf','instructions':'3'}]
        result=join(SOURCE,final,{'entry':['entry','root']},LOG,LOG,summary,inline)
        self.assertEqual(result[0]['inlined_source_functions'],['leaf'])
        for bad in [[],[{**inline[0],'instructions':'0'}],
                    [{**inline[0],'containing_function':'unreachable'}]]:
            with self.assertRaisesRegex(ValueError,'absent'):
                join(SOURCE,final,{'entry':['entry','root']},LOG,LOG,summary,bad)

    def test_inline_attestation_does_not_qualify_a_probe_only_root(self):
        inline=[{'containing_function':'entry','inlined_source':'root','instructions':'2'},
                {'containing_function':'entry','inlined_source':'leaf','instructions':'2'}]
        with self.assertRaisesRegex(ValueError,'root absent'):
            join(SOURCE,'caller\tcallee\tkind\nentry\t\tdefinition\n',
                 {'entry':['entry']},LOG,LOG,SUMMARY,inline)

    def test_replayed_inlined_roots_require_complete_source_and_verified_owner(self):
        final='caller\tcallee\tkind\nentry\t\tdefinition\n'
        inline=[{'containing_function':'entry','inlined_source':name,'instructions':'2'}
                for name in ['root','leaf']]
        result=join(SOURCE,final,{'entry':['entry']},LOG,LOG,SUMMARY,inline,
                    replayed_source=['root','leaf'])
        self.assertEqual(result[0]['admitted_source_functions'],['leaf','root'])
        self.assertEqual(result[0]['inlined_source_functions'],['leaf','root'])
        for replay in [['root'],['root','leaf','other']]:
            with self.assertRaisesRegex(ValueError,'replay'):
                join(SOURCE,final,{'entry':['entry']},LOG,LOG,SUMMARY,inline,
                     replayed_source=replay)
        for rows in [inline[:1],[{**inline[0],'instructions':'0'},inline[1]],
                     [{**r,'containing_function':'unreachable'} for r in inline]]:
            with self.assertRaisesRegex(ValueError,'absent'):
                join(SOURCE,final,{'entry':['entry']},LOG,LOG,SUMMARY,rows,
                     replayed_source=['root','leaf'])

    def test_source_body_presence_is_required_not_probe_load(self):
        with self.assertRaisesRegex(ValueError,'absent'):
            join(SOURCE,FINAL,{'entry':['entry']},LOG,LOG,SUMMARY)

    def test_source_body_must_be_reachable_from_entry(self):
        with self.assertRaisesRegex(ValueError,'absent'):
            join(SOURCE,FINAL.replace('entry\troot\tdirect\n',''),
                 {'entry':['entry','root','leaf']},LOG,LOG,SUMMARY)

    def test_missing_or_indirect_source_dependency_rejects(self):
        for bad in [SOURCE.replace('leaf\t\tdefinition\n',''),SOURCE+'root\t\tindirect\n']:
            with self.assertRaises(ValueError):
                join(bad,FINAL,{'entry':['entry','root','leaf']},LOG,LOG,SUMMARY)

    def test_incomplete_different_or_duplicate_paired_cases_reject(self):
        for bad in [LOG.replace('CASE 0 1 4\n',''),LOG.replace('CASE 0 1 4','CASE 0 1 5'),
                    LOG+'CASE 0 1 4\n',LOG.replace('V_CLOSURE_RC=0','V_CLOSURE_RC=1')]:
            with self.assertRaises(ValueError):
                join(SOURCE,FINAL,{'entry':['entry','root','leaf']},LOG,bad,SUMMARY)

    def test_all_result_fields_match_with_producer_completion_markers(self):
        log='U_WRITE_CPUS=4\nCASE 0 0 -1 0 18446744073709551615\nCASE 0 1 3 0 17\nU_WRITE_RC=0\n'
        markers=('U_WRITE_CPUS=4','U_WRITE_RC=0')
        join(SOURCE,FINAL,{'entry':['entry','root','leaf']},log,log,SUMMARY,markers=markers)
        with self.assertRaisesRegex(ValueError,'different'):
            join(SOURCE,FINAL,{'entry':['entry','root','leaf']},log,
                 log.replace('3 0 17','3 1 17'),SUMMARY,markers=markers)

    def test_matching_logs_must_exercise_every_selected_root(self):
        summary={**SUMMARY,'functions':['root','leaf'],'compiled':2,'admitted':2,'running':2}
        with self.assertRaisesRegex(ValueError,'omit a measured root'):
            join(SOURCE,FINAL,{'entry':['entry','root','leaf']},LOG,LOG,summary)

    def test_selected_callee_is_verified_with_explicit_tested_roots(self):
        summary={**SUMMARY,'functions':['root','leaf'],'tested_functions':['root'],
                 'compiled':2,'admitted':2,'running':2}
        result=join(SOURCE,FINAL,{'entry':['entry','root','leaf']},LOG,LOG,summary)
        self.assertEqual(result[0]['admitted_source_functions'],['leaf','root'])
        self.assertEqual(result[0]['tested_source_functions'],['root'])
        for tested in [[],['unknown'],['root','root'],['root','leaf'],['leaf']]:
            with self.assertRaises(ValueError):
                join(SOURCE,FINAL,{'entry':['entry','root','leaf']},LOG,LOG,
                     {**summary,'tested_functions':tested})
        with self.assertRaises(ValueError):
            join(SOURCE,FINAL,{'entry':['entry','root']},LOG,LOG,summary)

    def test_raw_btf_identity_cannot_fall_back_to_matching_elf(self):
        manifest={'btf':'saved.btf','btf_sha256':'raw','vmlinux':'elf','vmlinux_sha256':'elfhash'}
        self.assertTrue(source_btf_matches({'saved.btf':'raw','elf':'replaced'},manifest))
        self.assertTrue(source_btf_matches({'elf':'elfhash'},manifest))
        self.assertFalse(source_btf_matches({'elf':'replaced'},manifest))
        with self.assertRaisesRegex(ValueError,'raw BTF'):
            source_btf_matches({'saved.btf':'wrong','elf':'elfhash'},manifest)

    def test_fixture_modes_do_not_masquerade_as_source_function_indices(self):
        summary={**SUMMARY,'functions':['root','leaf'],'compiled':2,'admitted':2,'running':2,
                 'fixture_case_groups':['lifecycle']}
        result=join(SOURCE,FINAL,{'entry':['entry','root','leaf']},LOG,LOG,summary)[0]
        self.assertEqual(result['admitted_source_functions'],['leaf','root'])
        self.assertEqual(result['paired_cases_per_fixture_group'],{'lifecycle':2})
        self.assertNotIn('paired_cases_per_function_index',result)
        for groups in [[],['mode','mode'],['mode',None],['mode','missing'],'mode']:
            with self.assertRaises(ValueError):
                join(SOURCE,FINAL,{'entry':['entry','root','leaf']},LOG,LOG,
                     {**summary,'fixture_case_groups':groups})
        with self.assertRaisesRegex(ValueError,'absent'):
            join(SOURCE,FINAL,{'entry':['entry','root']},LOG,LOG,summary)

    def test_full_poststate_keeps_high_bits_and_requires_every_case(self):
        log=LOG+'STATE 0 0 8000000000000001 ffffffffffffffff\nSTATE 0 1 0000000000000003 0000000000000000\n'
        summary={**SUMMARY,'state_rows':2,'state_words_per_row':2,'state_differences':0}
        result=join(SOURCE,FINAL,{'entry':['entry','root','leaf']},log,log,summary)
        self.assertEqual(result[0]['state_rows'],2)
        for bad in [log.replace('8000000000000001','0000000000000001'),
                    log.replace('STATE 0 1 0000000000000003 0000000000000000\n',''),
                    log+'STATE 0 0 8000000000000001 ffffffffffffffff\n',
                    log.replace('0000000000000003 0000000000000000','0000000000000003')]:
            with self.assertRaises(ValueError):
                join(SOURCE,FINAL,{'entry':['entry','root','leaf']},log,bad,summary)


if __name__=='__main__': unittest.main()
