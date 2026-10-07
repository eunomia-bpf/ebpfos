#!/usr/bin/env python3
"""Report accounting tests; no kernel execution claims."""
import unittest
from milestone import entries, envelope, measure, entry_frontiers


def function(name, callees=(), declaration=False, indirect=0, asm=0):
    return {'function': name, 'callees': list(callees), 'declaration': declaration,
            'indirect_sites': indirect, 'assembly_sites': asm, 'idioms': []}


class Milestone(unittest.TestCase):
    def test_disabled_feature_is_not_empty_complete_closure(self):
        r = measure({'name':'disabled','tables':['absent'],'public_files':[]},
                    {'call_graph':[], 'functions':[]}, {'interfaces':[], 'functions':[]}, {})
        self.assertFalse(r['configured'])
        self.assertIsNone(r['complete_closure_size'])

    def test_console_uses_declared_write_member_not_function_name(self):
        structure = {'interfaces':[{'global':'console','entries':['unrelated_name','setup'],
                      'members':[{'field':'write','entries':['unrelated_name']}]}], 'functions':[]}
        roots, _, missing = entries({'tables':[], 'console_tables':['console'], 'public_files':[]}, structure)
        self.assertEqual(roots,['unrelated_name'])
        self.assertEqual(missing,[])

    def test_callback_envelope_and_unresolved_targets_are_separate(self):
        nodes = [function('root',['direct']),function('direct'),function('callback',indirect=1)]
        census = {'call_graph':nodes,'functions':nodes}
        structure = {'interfaces':[{'global':'ops','entries':['root']},
                                   {'global':'callbacks','entries':['callback']}],
                     'functions':[{'function':'root','referenced_globals':['callbacks'],'file':'x.c','local':True,'declaration':False}]}
        r = measure({'name':'example','tables':['ops'],'public_files':[]},census,structure,{})
        self.assertEqual(r['known_direct_functions'],2)
        self.assertEqual(r['known_callback_envelope_functions'],3)
        self.assertEqual(r['indirect_functions'],['callback'])
        self.assertIsNone(r['complete_closure_size'])
        self.assertEqual(r['closure_complete_admitted'],[])

    def test_lifecycle_seeds_private_bodies_and_declared_interfaces(self):
        s={'functions':[{'function':'private','file':'fs/example/x.c','local':True,'declaration':False},
                        {'function':'outside','file':'mm/y.c','local':False,'declaration':False}],
           'interfaces':[{'global':'ops','file':'fs/example/ops.c','entries':['callback']}]}
        roots, tables, _=entries({'tables':[], 'public_files':[], 'feature_files':['fs/example/']},s)
        self.assertEqual(roots,['callback','private'])
        self.assertEqual(tables,[{'table':'ops','entries':['callback']}])

    def test_unavailable_or_assembly_dependency_prevents_exact_claim(self):
        for node in [function('dependency',declaration=True),function('dependency',asm=1)]:
            nodes=[function('root',['dependency']),node]
            r=measure({'name':'test','tables':['ops'],'public_files':[]},
                      {'call_graph':nodes,'functions':nodes},
                      {'interfaces':[{'global':'ops','entries':['root']}],'functions':[]},{})
            self.assertIsNone(r['complete_closure_size'])

    def test_missing_interface_does_not_establish_complete_entry_set(self):
        nodes=[function('root')]
        r=measure({'name':'partial','tables':['present','absent'],'public_files':[]},
                  {'call_graph':nodes,'functions':nodes},
                  {'interfaces':[{'global':'present','entries':['root']}],'functions':[]},{})
        self.assertTrue(r['configured'])
        self.assertEqual(r['missing_tables'],['absent'])
        self.assertIsNone(r['complete_closure_size'])

    def test_shared_hub_counts_roots_once_across_cycles_and_callback_edges(self):
        nodes=[function('a',['loop']),function('b',['loop','loop']),
               function('loop',['b','hub']),function('hub',indirect=1)]
        graph={n['function']:n for n in nodes}
        structure={'interfaces':[{'global':'ops','entries':['hub']}],
                   'functions':[{'function':'a','referenced_globals':['ops']}]}
        rows,hubs=entry_frontiers(graph,structure,['a','b'],{},set())
        self.assertEqual(len(hubs),1)
        self.assertEqual(hubs[0]['entries_blocked'],['a','b'])
        self.assertEqual(hubs[0]['witness'],['a','hub'])
        self.assertEqual(hubs[0]['witness_edges'],[{'caller':'a','callee':'hub',
                                                   'kind':'callback_envelope','tables':['ops']}])
        self.assertEqual(hubs[0]['classes'],['unresolved_indirect'])
        self.assertEqual([r['known_callback_envelope_functions'] for r in rows],[4,3])
        self.assertFalse(any(r['structurally_closed'] for r in rows))

    def test_missing_callee_barrier_is_inherited_by_otherwise_simple_entry(self):
        graph={n['function']:n for n in [function('root',['missing']),
                                         function('missing',declaration=True)]}
        rows,hubs=entry_frontiers(graph,{'interfaces':[],'functions':[]},['root'],{},set())
        self.assertEqual(rows[0]['own_idiom_candidates'],[])
        self.assertEqual(rows[0]['unavailable'],['missing'])
        self.assertFalse(rows[0]['structurally_closed'])
        self.assertEqual(hubs[0]['witness'],['root','missing'])


if __name__=='__main__': unittest.main()
