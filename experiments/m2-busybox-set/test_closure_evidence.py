#!/usr/bin/env python3
"""Reject observed accounting hazards: probes, missing edges and partial logs."""
import unittest
from closure_evidence import join
from closure_analysis import analyze

SOURCE='caller\tcallee\tkind\nroot\t\tdefinition\nroot\tleaf\tdirect\nleaf\t\tdefinition\n'
FINAL='caller\tcallee\tkind\nentry\t\tdefinition\nentry\troot\tdirect\nroot\t\tdefinition\nroot\tleaf\tdirect\nleaf\t\tdefinition\n'
LOG='V_CPUS=4\nCASE 0 0 3\nCASE 0 1 4\nV_CLOSURE_RC=0\n'
SUMMARY={'functions':['root','leaf'],'compiled':2,'admitted':2,'running':2,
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


if __name__=='__main__': unittest.main()
