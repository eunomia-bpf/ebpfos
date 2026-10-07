#!/usr/bin/env python3
"""Closure coverage accounting and conservative unresolved dependencies."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from closure_analysis import admitted_closures, analyze, closure, conditional_greedy, dependency_order, configured_small_closures

spec = importlib.util.spec_from_file_location('idiom_census', Path(__file__).with_name('idiom-census.py'))
census = importlib.util.module_from_spec(spec)
spec.loader.exec_module(census)


def node(name, callees=(), ids=(), declaration=False, indirect=0):
    return {'function': name, 'callees': list(callees), 'idioms': list(ids),
            'declaration': declaration, 'indirect_sites': indirect}


def measured(nodes, roots, outcomes=None):
    return analyze({'call_graph': nodes, 'functions': nodes,
                    'image_functions': list(roots)}, list(roots), outcomes or {})


class ConfiguredDeficits(unittest.TestCase):
    def test_codegen_failure_does_not_invent_mc_machine_dependencies(self):
        row={'compiler_substage':'bpf_codegen','detail':'aggregate returns are not supported'}
        self.assertEqual(census.compiler_obligations(row),row['detail'])
        row={'compiler_substage':'mc_lowering','unsupported_site_clusters':{'current_cpu_storage':4},
             'native_machine_dependencies':['preempt_schedule_thunk']}
        self.assertIn('current_cpu_storage: 4',census.compiler_obligations(row))
        self.assertIn('preempt_schedule_thunk',census.compiler_obligations(row))

    def test_untraced_callers_and_callee_idioms_are_included(self):
        nodes=[node('caller',['leaf']),node('leaf',ids=['kernel_field_write'])]
        graph={n['function']:n for n in nodes}
        rows=configured_small_closures(graph,graph,['caller','leaf'],{'leaf'})
        self.assertEqual(rows,[{'function':'caller','size':2,'members':['caller','leaf'],
            'missing_function_proofs':['caller'],'requirements':['kernel_field_write']}])

    def test_open_or_three_missing_bodies_do_not_become_small_closures(self):
        nodes=[node('a',['b']),node('b',['c']),node('c'),node('external',['missing']),
               node('indirect',indirect=1)]
        graph={n['function']:n for n in nodes}
        rows=configured_small_closures(graph,graph,list(graph),set())
        self.assertEqual({r['function'] for r in rows},{'b','c'})


class Coverage(unittest.TestCase):
    def test_diagnostic_execution_cannot_change_source_admission_or_idiom_coverage(self):
        nodes=[node('root',ids=['kernel_field_write'])]
        diagnostic={'function':'root','paired_cases':256,'differences':0,
                    'reason':'inlined root has no qualified body attestation',
                    'source_evidence':'recorded.tar.gz',
                    'compiled_source_functions':['root'],'admitted_source_functions':['root'],
                    'external_native_dependencies':[],'unresolved_indirect_calls':0}
        with tempfile.TemporaryDirectory() as raw:
            summary,markdown=census.report(
                {'functions':nodes,'call_graph':nodes,'image_functions':['root']},
                {'cohort':'test'},['root'],[],{},Path(raw),diagnostics=[diagnostic])
        self.assertEqual(summary['confirmed_closure_complete'],0)
        self.assertEqual(summary['closure_tests_completed'],0)
        self.assertEqual(summary['configured_first_structural_barrier'],{'closed_direct_graph_unverified':1})
        self.assertEqual(summary['conditional_coverage']['initial_idiom_free_closures'],[])
        self.assertEqual(summary['uncredited_diagnostic_closures'],1)
        self.assertIn('256 / 0',markdown)

    def test_rejected_context_does_not_erase_an_accepted_context_or_qualify_its_caller(self):
        nodes=[node('root',['leaf']),node('leaf'),node('caller',['root'])]
        result={'compiled_source_functions':['root','leaf'],
                'admitted_source_functions':['root','leaf'],
                'external_native_dependencies':[],'unresolved_indirect_calls':0}
        controls=[{'function':name,'first_failure_stage':'load',
                   'diagnosis':'alignment','scope':'smaller private fixture',
                   'detail':'misaligned stack access','source_evidence':'recorded.tar.gz'}
                  for name in ['root','caller']]
        with tempfile.TemporaryDirectory() as raw:
            summary,markdown=census.report(
                {'functions':nodes,'call_graph':nodes,'image_functions':['root','leaf','caller']},
                {'cohort':'test'},['root','leaf','caller'],[],{},Path(raw),[result],controls=controls)
        self.assertEqual(summary['confirmed_closure_complete'],2)
        self.assertEqual(summary['configured_first_structural_barrier'],
                         {'closed_direct_graph_admitted':2,'closed_direct_graph_unverified':1})
        self.assertEqual(summary['fixture_first_stages'],{'load':2})
        self.assertIn('load/alignment in smaller private fixture',markdown)

    def test_complete_admission_requires_every_source_body_and_no_native_dependencies(self):
        graph = {r['function']: r for r in [node('root', ['leaf']), node('leaf')]}
        result = {'compiled_source_functions': ['root', 'leaf'],
                  'admitted_source_functions': ['root', 'leaf'],
                  'external_native_dependencies': [], 'unresolved_indirect_calls': 0}
        self.assertEqual(admitted_closures(graph, [result]), {'root', 'leaf'})
        result['admitted_source_functions'] = ['root']
        self.assertEqual(admitted_closures(graph, [result]), set())
        result['admitted_source_functions'] = ['root', 'leaf']
        result['external_native_dependencies'] = ['native_argument_helper']
        self.assertEqual(admitted_closures(graph, [result]), set())

    def test_separate_independent_loads_do_not_prove_linked_closure(self):
        graph = {r['function']: r for r in [node('root', ['leaf']), node('leaf')]}
        results = [{'compiled_source_functions': [n], 'admitted_source_functions': [n],
                    'external_native_dependencies': [], 'unresolved_indirect_calls': 0}
                   for n in ['root', 'leaf']]
        self.assertEqual(admitted_closures(graph, results), {'leaf'})

    def test_callee_idiom_blocks_idiom_free_caller(self):
        result = measured([node('caller', ['leaf']), node('leaf', ids=['write'])], ['caller', 'leaf'])
        self.assertEqual(result['cohort_closures'][0]['requirements'], ['write'])
        steps = conditional_greedy(result['cohort_closures'])
        self.assertEqual(steps['initial_idiom_free_closures'], [])
        self.assertEqual(steps['steps'][0]['more_functions'], 2)
        self.assertEqual(result['confirmed_closure_complete'], 0)

    def test_external_and_unknown_indirect_cannot_be_empty_complete(self):
        result = measured([node('external', ['decl']), node('decl', declaration=True),
                           node('indirect', indirect=1)], ['external', 'indirect'])
        self.assertEqual(conditional_greedy(result['cohort_closures'])['eligible'], 0)
        self.assertFalse(any(r['observed_idioms_covered'] for r in result['cohort_closures']))

    def test_diamond_counts_distinct_callers_not_paths(self):
        nodes = [node('root', ['left', 'right']), node('left', ['leaf']),
                 node('right', ['leaf']), node('leaf')]
        outcomes = {'root': {'first_failure_stage': 'load', 'first_failure': 'write'}}
        result = measured(nodes, ['root'], outcomes)
        self.assertEqual(result['leaf_candidates'][0]['rejected_callers_reached'], 1)
        self.assertEqual(result['leaf_candidates'][0]['confirmed_callers_unblocked'], 0)
        self.assertEqual(result['cohort_closures'][0]['leaf_first'], [['leaf'], ['left', 'right'], ['root']])

    def test_cycle_terminates_and_is_never_a_leaf(self):
        graph = {r['function']: r for r in [node('a', ['b']), node('b', ['a', 'leaf']), node('leaf')]}
        self.assertEqual(closure(graph, 'a'), {'a', 'b', 'leaf'})
        self.assertEqual(dependency_order(graph, set(graph)), ([['leaf']], ['a', 'b']))

    def test_effect_descriptions_are_not_design_targets(self):
        result = measured([node('caller', ['leaf'], ['native_effect:may_write']),
                           node('leaf', ids=['write'])], ['caller'])
        self.assertEqual(result['cohort_closures'][0]['requirements'], ['write'])

    def test_old_independent_admission_never_certifies_a_closure(self):
        outcomes = {'root': {'first_failure_stage': '', 'first_failure': ''}}
        result = measured([node('root')], ['root'], outcomes)
        self.assertEqual(result['confirmed_closure_complete'], 0)
        self.assertTrue(result['cohort_closures'][0]['observed_idioms_covered'])
        self.assertIsNone(result['cohort_closures'][0]['closure_compiled_admitted'])

    def test_whole_image_coverage_propagates_external_edges_and_callee_idioms(self):
        result = measured([node('caller', ['leaf']), node('leaf', ids=['write']),
                           node('bad', ['external']), node('external', declaration=True)],
                          ['caller', 'leaf', 'bad'])
        self.assertEqual(result['configured_first_structural_barrier'],
                         {'closed_direct_graph_unverified': 2, 'closure_reaches_unavailable_body': 1})
        coverage = result['configured_conditional_coverage']
        self.assertEqual(coverage['eligible'], 2)
        self.assertEqual(coverage['initial_idiom_free_closures'], [])
        self.assertEqual(coverage['steps'][0]['more_functions'], 2)

    def test_permission_requires_exact_callee_and_scalar_stays_ambiguous(self):
        outcome = {'first_failure_stage': 'load', 'first_failure': 'native_kfunc_permission',
                   'detail': 'calling kernel function mutex_lock is not allowed'}
        record = {'idioms': ['lock_acquire'], 'native_calls': []}
        self.assertEqual(census.crosscheck(record, outcome)['status'], 'disagreement')
        record['native_calls'] = [{'callee': 'mutex_lock', 'effects': ['lock_acquire']}]
        self.assertEqual(census.crosscheck(record, outcome)['status'], 'agreement')
        outcome.update(first_failure='scalar_dereference', detail='invalid scalar access')
        self.assertEqual(census.crosscheck(record, outcome)['status'], 'unclassified')


if __name__ == '__main__':
    unittest.main()
