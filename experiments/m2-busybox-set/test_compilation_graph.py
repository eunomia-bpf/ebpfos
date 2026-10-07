import copy
import unittest
from compilation_graph import combine
from closure_analysis import admitted_closures, configured_barriers, analyze


def node(name, callees=(), declaration=False, **extra):
    return {'function':name,'callees':list(callees),'declaration':declaration,
            'indirect_sites':0,'assembly_sites':0,'intrinsics':[],**extra}


class GraphJoin(unittest.TestCase):
    def setUp(self):
        self.original={'schema':2,'image_functions':['caller','trampoline','assembly'],
            'call_graph':[node('caller',['trampoline']),node('trampoline',declaration=True)],
            'functions':[{'function':'caller','idioms':[]} ]}
        self.bound={'image_functions':[], 'call_graph':[
            node('caller',['binding']),node('trampoline',declaration=True),
            node('binding',['assembly'],binding=True,indirect_sites=1)]}
        self.lifted={'call_graph':[node('assembly')],
                     'functions':[{'function':'assembly','idioms':[]}]}
        self.emitted=[{'caller':'caller','kind':'definition','callee':''},
                      {'caller':'caller','kind':'direct','callee':'trampoline'},
                      {'caller':'assembly','kind':'definition','callee':''}]

    def test_leaf_admission_cannot_close_unknown_binding_caller(self):
        result=combine(self.original,self.bound,self.lifted,self.emitted)
        graph={r['function']:r for r in result['call_graph']}
        proof={'compiled_source_functions':['assembly'],'admitted_source_functions':['assembly'],
               'external_native_dependencies':[],'unresolved_indirect_calls':0}
        qualified=admitted_closures(graph,[proof])
        self.assertEqual(qualified,{'assembly'})
        self.assertEqual(configured_barriers(graph,result['image_functions'],qualified)['caller'],
                         'closure_reaches_unresolved_indirect_call')
        measured=analyze(result,[],{},[proof])
        self.assertEqual(measured['denominator'],3)
        self.assertEqual(measured['linked_ir_definitions'],2)
        self.assertEqual(measured['confirmed_closure_complete'],1)

    def test_dropped_original_assembly_graph_dependency_refused(self):
        rows=[r for r in self.emitted if r['kind']!='direct']
        with self.assertRaisesRegex(ValueError,'changed an original body'):
            combine(self.original,self.bound,self.lifted,rows)

    def test_candidate_target_missing_body_survives_open_binding_join(self):
        # Typed source fields restored missing dependencies in 4,945 real
        # roots. An unresolved binding cannot hide its known candidate edges.
        bound=copy.deepcopy(self.bound)
        bound['call_graph'][-1]['callees'].append('missing_target')
        bound['call_graph'].append(node('missing_target',declaration=True))
        result=combine(self.original,bound,self.lifted,self.emitted)
        graph={r['function']:r for r in result['call_graph']}
        self.assertIn('missing_target',graph['binding']['callees'])
        barriers=configured_barriers(graph,result['image_functions'],set())
        self.assertEqual(barriers['caller'],'closure_reaches_unavailable_body')

    def test_missing_lifted_idiom_row_refused(self):
        lifted=copy.deepcopy(self.lifted);lifted['functions']=[]
        with self.assertRaisesRegex(ValueError,'selected idiom census'):
            combine(self.original,self.bound,lifted,self.emitted)

    def test_nonempty_image_inventory_disagreement_refused(self):
        bound=copy.deepcopy(self.bound);bound['image_functions']=['caller']
        with self.assertRaisesRegex(ValueError,'image denominator'):
            combine(self.original,bound,self.lifted,self.emitted)

    def test_dispatch_helper_is_a_dependency_but_not_an_original_source_body(self):
        bound=copy.deepcopy(self.bound)
        bound['call_graph'][-1]['callees']=['generated_dispatch']
        bound['call_graph'].append(node('generated_dispatch',['assembly','missing_target']))
        result=combine(self.original,bound,self.lifted,self.emitted)
        graph={r['function']:r for r in result['call_graph']}
        self.assertTrue(graph['generated_dispatch']['compiler_generated'])
        self.assertEqual(graph['generated_dispatch']['callees'],['assembly','missing_target'])
        measured=analyze(result,[],{},[])
        self.assertEqual(measured['linked_ir_definitions'],2)
        self.assertEqual(measured['compilation_graph']['compiler_helper_nodes'],1)
        self.assertEqual(measured['configured_first_structural_barrier'],
            {'closure_reaches_unavailable_body':1,'no_root_ir_body':1,
             'closed_direct_graph_unverified':1})


if __name__=='__main__':unittest.main()
