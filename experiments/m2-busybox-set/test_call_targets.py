#!/usr/bin/env python3
"""Accounting controls: complete alternatives, newly exposed blockers, no admission."""
import unittest
from call_targets import target_graph, summary
from milestone import measure


def node(name, callees=(), indirect=0, declaration=False):
    return {'function':name, 'callees':list(callees), 'indirect_sites':indirect,
            'assembly_sites':0, 'declaration':declaration, 'idioms':[]}


def site(targets=(), resolved=True):
    return {'instruction':1, 'targets':list(targets), 'resolved':resolved,
            'forms':['select'], 'unknown_reasons':[] if resolved else ['unknown_operand']}


class CallTargets(unittest.TestCase):
    def setup_inputs(self, declaration=False):
        nodes = [node('root', indirect=1), node('a'), node('b', declaration=declaration)]
        census = {'call_graph':nodes, 'functions':nodes, 'image_functions':['root','a']}
        targets = {'functions':[{'function':n['function'], 'sites':[site(['a','b'])]
                    if n['function']=='root' else []} for n in nodes]}
        structure = {'interfaces':[{'global':'ops','entries':['root']}], 'functions':[]}
        return census, targets, structure

    def test_every_alternative_becomes_a_dependency_without_admission(self):
        census, targets, structure = self.setup_inputs()
        result = measure({'name':'example','tables':['ops'],'public_files':[]},
                         census, structure, {}, targets=targets)
        self.assertEqual(result['known_callback_envelope_functions'],1)
        self.assertEqual(result['known_target_expansion']['members'],['a','b','root'])
        self.assertEqual(result['known_target_expansion']['indirect_functions'],[])
        self.assertIsNone(result['complete_closure_size'])
        self.assertEqual(result['closure_complete_admitted'],[])
        self.assertEqual(summary(census,targets)['newly_structurally_closed'],['root'])
        self.assertEqual(census['call_graph'][0]['indirect_sites'],1, 'original graph changed')

    def test_exposed_missing_body_keeps_root_open(self):
        census, targets, structure = self.setup_inputs(declaration=True)
        self.assertEqual(summary(census,targets)['newly_structurally_closed'],[])
        result = measure({'name':'example','tables':['ops'],'public_files':[]},
                         census, structure, {}, targets=targets)
        self.assertEqual(result['known_target_expansion']['unavailable'],['b'])

    def test_partial_targets_cannot_close_site(self):
        census, targets, _ = self.setup_inputs()
        targets['functions'][0]['sites'] = [site(resolved=False)]
        self.assertEqual(target_graph(census,targets)['root']['indirect_sites'],1)
        targets['functions'][0]['sites'][0]['targets']=['a']
        with self.assertRaisesRegex(ValueError,'partial target'):
            target_graph(census,targets)

    def test_mismatched_original_site_inventory_refused(self):
        census, targets, _ = self.setup_inputs()
        targets['functions'][0]['sites']=[]
        with self.assertRaisesRegex(ValueError,'inventory changed'):
            target_graph(census,targets)


if __name__=='__main__':
    unittest.main()
