#!/usr/bin/env python3
"""Assembly dependency accounting: additional blockers must never supply admission."""
import unittest
from assembly_calls import assembly_graph, named_dependencies
from milestone import measure


def node(name,callees=(),assembly=0):
    return {'function':name,'callees':list(callees),'declaration':False,
            'assembly_sites':assembly,'indirect_sites':0,'idioms':[]}


def transfer(symbol,local=False,temporary=False):
    return {'symbol':symbol,'local_label':local,'temporary_symbol':temporary,'kind':'call'}


class AssemblyCalls(unittest.TestCase):
    def inputs(self):
        nodes=[node('root',assembly=1),node('hidden',['missing'])]
        census={'call_graph':nodes,'functions':nodes}
        measured={'inline_sites':[{'function':'root','instruction':1,'calls':[transfer('hidden')],
            'branches':[],'mc_parse_failed':True,'unexpanded_template':True}]}
        structure={'interfaces':[{'global':'ops','entries':['root']}],'functions':[]}
        return census,measured,structure

    def test_partial_assembly_adds_obligation_and_keeps_assembly_open(self):
        census,measured,structure=self.inputs()
        graph={n['function']:n for n in census['call_graph']}
        expanded=assembly_graph(graph,measured)
        self.assertEqual(expanded['root']['callees'],['hidden'])
        self.assertEqual(expanded['root']['assembly_sites'],1)
        self.assertEqual(graph['root']['callees'],[])
        row=measure({'name':'test','tables':['ops'],'public_files':[]},
                    census,structure,{},assembly=measured)
        self.assertEqual(row['known_callback_envelope_functions'],1)
        extra=row['assembly_dependency_expansion']
        self.assertEqual(extra['members'],['hidden','missing','root'])
        self.assertEqual(extra['unavailable'],['missing'])
        self.assertEqual(extra['assembly_functions'],['root'])
        self.assertIsNone(row['complete_closure_size'])
        self.assertEqual(row['closure_complete_admitted'],[])

    def test_local_temporary_and_unnamed_operands_cannot_add_callee(self):
        site={'calls':[transfer('',False),transfer('local',True),transfer('.Ltmp',temporary=True)],
              'branches':[transfer('external')]}
        self.assertEqual(named_dependencies(site),['external'])

    def test_missing_original_site_inventory_refused(self):
        census,measured,_=self.inputs()
        measured['inline_sites']=[]
        with self.assertRaisesRegex(ValueError,'omitted original sites'):
            assembly_graph({n['function']:n for n in census['call_graph']},measured)


if __name__=='__main__': unittest.main()
