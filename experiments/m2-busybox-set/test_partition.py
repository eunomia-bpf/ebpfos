#!/usr/bin/env python3
"""Host checks of C++ analysis partition accounting."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
BINARY=ROOT/'.build/m2-idiom-census/partition'
spec=importlib.util.spec_from_file_location('check',Path(__file__).with_name('partition-check.py'))
check=importlib.util.module_from_spec(spec); spec.loader.exec_module(check)


def body(name,unit,fields=(),globals=()):
    return {'function':name,'unit_file':unit,'declaration':False,'written_fields':list(fields),
            'written_globals':list(globals),'ir_instructions':4,'unresolved_write_sites':0}


def run(functions,edges):
    with tempfile.TemporaryDirectory() as directory:
        path=Path(directory)
        (path/'input.json').write_text(json.dumps({'functions':functions,'interfaces':[]}))
        (path/'edges.tsv').write_text(edges)
        subprocess.run([str(BINARY),str(path/'input.json'),str(path/'edges.tsv'),str(path/'out.json')],check=True)
        return json.loads((path/'out.json').read_text())


class Partition(unittest.TestCase):
    def test_memory_copy_seeds_join_holder_index_without_runtime_credit(self):
        slots=[{'global':'ops','known_targets':['leaf'],'compiler_metadata':False}]
        copied={'function':'copy_holder','kind':'memmove','constant_length':True,
            'source':{'global':'ops'},'destination':{'argument':0},
            'source_declared_callback':False,'destination_declared_callback':False,
            'complete_runtime_targets':False,'initializer_intersections':[
                {'known_initializer_targets':['leaf'],'fully_copied':False,
                 'destination':{'constant_offset':2,'declared_function_pointer':False}}]}
        unknown={'function':'other','kind':'memcpy','constant_length':False,
            'source':{'reason':'no_unique_residence_base'},
            'destination':{'reason':'no_unique_residence_base'},
            'source_declared_callback':False,'destination_declared_callback':False,
            'complete_runtime_targets':False,'initializer_intersections':[]}
        result=check.code_references({'code_references':{'scope':'declarations only',
            'initializer_slots':slots,'instruction_sites':[],'memory_transfers':[copied,unknown]}},
            [{'id':'copy_group','functions':['copy_holder']}])
        self.assertEqual(result['dynamic_or_oversized_transfer_sites'],1)
        self.assertEqual(result['initializer_copy_intersections'],1)
        self.assertEqual(result['partial_initializer_copy_intersections'],1)
        self.assertEqual(result['transfer_unknown_source_bases'],1)
        leaf,=result['targets']
        self.assertEqual(leaf['copied_initializer_sites'],[0])
        self.assertEqual(leaf['instruction_sites'],[])
        self.assertEqual(leaf['holder_functions'],['copy_holder'])
        self.assertEqual(leaf['holder_groups'],['copy_group'])
        self.assertFalse(result['memory_transfers'][0]['complete_runtime_targets'])

    def test_code_reference_report_separates_metadata_and_unknown_callback_targets(self):
        def slot(name,metadata=False):
            return {'global':name,'known_targets':['leaf'],'compiler_metadata':metadata}
        def site(name,kind,targets,complete=True,typed=False,location=None):
            row={'function':name,'kind':kind,'known_targets':targets,'complete_targets':complete,
                 'declared_function_pointer':typed,'encoded':False}
            if location is not None:row['location']=location
            return row
        census={'code_references':{'scope':'partial inventory',
            'initializer_slots':[slot('ops'),slot('llvm.used',True)],
            'instruction_sites':[site('writer','store',['leaf'],location={'argument':0,
                'declared_function_pointer':True,'btf_identity':'10:0'}),
                site('unknown','store',[],False,True,{'reason':'no_unique_residence_base'}),
                site('writer','call_argument',['leaf','other'],False)]}}
        components=[{'id':'first','functions':['writer','leaf']},{'id':'second','functions':['unknown']}]
        result=check.code_references(census,components)
        self.assertEqual(result['compiler_metadata_slots'],1)
        self.assertEqual(result['initializer_globals'],1)
        self.assertEqual(result['unknown_declared_callback_sites'],1)
        self.assertEqual(result['partial_known_target_sites'],1)
        self.assertEqual(result['store_unknown_residences'],1)
        self.assertEqual(result['store_btf_fields'],1)
        rows={r['target']:r for r in result['targets']}
        self.assertEqual(rows['leaf']['initializer_slots'],[0])
        self.assertEqual(rows['leaf']['instruction_sites'],[0,2])
        self.assertEqual(rows['leaf']['holder_functions'],['writer'])
        self.assertEqual(rows['other']['target_group'],None)
        self.assertEqual(result['instruction_kinds'],{'call_argument':1,'store':2})

    def test_saved_btf_is_used_even_when_vmlinux_was_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory);manifest={}
            for key in ('ir','btf'):
                item=path/key;item.write_bytes(key.encode())
                manifest[key]=str(item);manifest[key+'_sha256']=check.digest(item)
            manifest['vmlinux']=str(path/'missing-replaced-vmlinux')
            self.assertEqual(check.access_inputs(manifest),{key:path/key for key in ('ir','btf')})
            for key in ('ir','btf'):
                with self.subTest(key=key):
                    item=path/key;before=item.read_bytes();item.write_bytes(b'changed')
                    with self.assertRaisesRegex(SystemExit,'canonical '+key+' changed'):
                        check.access_inputs(manifest)
                    item.write_bytes(before)

    def test_read_only_layout_users_are_not_lost_from_writer_groups(self):
        layout={'btf_record':10,'name':'struct alpha'}
        field={'identity':'10:1','name':'alpha.a','btf_record':10,'member_index':1}
        census={'functions':[{'function':'writer','fields':[field],'write_layouts':[layout]},
                             {'function':'reader','fields':[],'read_fields':[field],'read_layouts':[layout]}],
                'read_sites':2,'mapped_read_sites':1,'stack_read_sites':0,'unresolved_read_sites':1}
        groups=[{'id':'x','functions':['writer']},{'id':'y','functions':['reader']}]
        result=check.layout_users(census,groups)
        row=result['layouts'][0]
        self.assertEqual(row['readers'],['reader'])
        self.assertEqual(row['writers'],['writer'])
        self.assertEqual(row['reader_components'],['y'])
        self.assertEqual(row['writer_components'],['x'])
        self.assertEqual(result['fields'][0]['reader_components'],['y'])
        self.assertEqual(result['unresolved_read_sites'],1)

    def test_btf_identity_separates_folded_types_and_keeps_cowrites(self):
        a={'identity':'10:1','name':'alpha.a','btf_record':10,'member_index':1}
        b={'identity':'20:1','name':'beta.b','btf_record':20,'member_index':1}
        census={'functions':[{'function':'a','fields':[a]}, {'function':'aa','fields':[a]},
                             {'function':'b','fields':[a,b]}],
                'write_sites':4,'mapped_sites':4,'stack_sites':0,'unresolved_sites':0,'scope':'fixture'}
        groups=[{'id':'x','functions':['a','aa']},{'id':'y','functions':['b']}]
        result=check.field_writers(census,groups)
        self.assertEqual(result['declared_fields'],2)
        self.assertEqual(len(result['shared_fields']),1)
        self.assertEqual(result['shared_fields'][0]['functions'],['a','aa','b'])
        self.assertEqual(result['co_write_edges'],[{'first':'x','second':'y','shared_declarations':1}])

    def test_address_only_users_add_obligations_without_becoming_readers_or_writers(self):
        layout={'btf_record':10,'name':'struct alpha'}
        census={'functions':[{'function':'writer','fields':[],'write_layouts':[layout],'address_layouts':[layout]},
                             {'function':'address','fields':[],'address_layouts':[layout]}],
                'read_sites':0,'mapped_read_sites':0,'stack_read_sites':0,'unresolved_read_sites':0,
                'address_sites':3,'mapped_address_sites':2,'stack_address_sites':0,'unresolved_address_sites':1}
        result=check.layout_users(census,[{'id':'x','functions':['writer']},{'id':'y','functions':['address']}])
        row=result['layouts'][0]
        self.assertEqual(row['address_only_users'],['address'])
        self.assertEqual(row['address_components'],['x','y'])
        self.assertEqual(row['readers'],[])
        self.assertEqual(row['writers'],['writer'])
        self.assertEqual(result['address_only_function_layout_pairs'],1)
        self.assertEqual(result['address_only_function_count'],1)
        self.assertEqual(result['unresolved_address_sites'],1)

    def test_fields_from_ungrouped_functions_are_not_assigned(self):
        census={'functions':[{'function':'missing','fields':[{'identity':'1:0'}]}],
                'write_sites':1,'mapped_sites':1,'stack_sites':0,'unresolved_sites':0,'scope':'fixture'}
        result=check.field_writers(census,[])
        self.assertEqual(result['shared_fields'],[])
        self.assertEqual(result['unmapped_functions'],['missing'])

    def test_embedding_update_includes_sibling_only_users_and_transitive_containers(self):
        declarations={'records':[{'btf_record':n,'name':name} for n,name in
                                 [(1,'struct leaf'),(2,'union carrier'),(3,'struct outer'),(4,'struct pointer_only')]],
                      'edges':[{'contained':1,'container':2},{'contained':2,'container':3}],
                      'unresolved_members':[],'scope':'fixture'}
        users={'layouts':[{'btf_record':n,'readers':names,'writers':[],'addresses':[]} for n,names in
                          [(1,['leaf']), (2,['sibling']), (3,['outer']), (4,['pointer'])]]}
        groups=[{'id':n,'functions':[n]} for n in ['leaf','sibling','outer','pointer']]
        result=check.embedding_updates(declarations,users,groups)
        rows={r['btf_record']:r for r in result['records']}
        self.assertEqual(rows[1]['containing_layouts'],[2,3])
        self.assertEqual(rows[1]['required_known_users'],['leaf','outer','sibling'])
        self.assertEqual(rows[1]['additional_known_users'],['outer','sibling'])
        self.assertEqual(rows[4]['required_known_users'],['pointer'])
        self.assertEqual(result['additional_function_layout_pairs'],3)
        self.assertEqual(result['additional_function_count'],2)

    def test_unaccessed_embedded_record_and_duplicate_names_keep_identities(self):
        declarations={'records':[{'btf_record':n,'name':'struct same'} for n in (1,2,3)],
                      'edges':[{'contained':1,'container':2}],
                      'unresolved_members':[],'scope':'fixture'}
        users={'layouts':[{'btf_record':2,'readers':['outer'],'writers':[],'addresses':[]},
                          {'btf_record':3,'readers':['unrelated'],'writers':[],'addresses':[]}]}
        result=check.embedding_updates(declarations,users,[{'id':'x','functions':['outer','unrelated']}])
        rows={r['btf_record']:r for r in result['records']}
        self.assertEqual(rows[1]['direct_known_users'],[])
        self.assertEqual(rows[1]['required_known_users'],['outer'])
        self.assertEqual(rows[3]['required_known_users'],['unrelated'])

    def test_repeated_embedding_edges_and_cycles_do_not_multiply_users(self):
        declarations={'records':[{'btf_record':n,'name':str(n)} for n in (1,2)],
                      'edges':[{'contained':1,'container':2}]*2+[{'contained':2,'container':1}],
                      'unresolved_members':[{'container':2,'member_index':4}],'scope':'fixture'}
        users={'layouts':[{'btf_record':2,'readers':['reader'],'writers':[],'addresses':['reader']}]}
        result=check.embedding_updates(declarations,users,[{'id':'x','functions':['reader']}])
        self.assertEqual(result['records'][0]['required_known_users'],['reader'])
        self.assertEqual(result['additional_function_layout_pairs'],1)
        self.assertEqual(result['unresolved_members'],declarations['unresolved_members'])

    def test_mutually_hot_groups_merge_without_dropping_members(self):
        result=run([body('a','x.c'),body('b','y.c')],'a\tb\t9\n')
        self.assertEqual(len(result['initial']['components']),2)
        self.assertEqual(len(result['refined']['components']),1)
        self.assertEqual(result['refined']['components'][0]['functions'],['a','b'])
        self.assertEqual(result['refined']['components'][0]['ir_instructions'],8)
        self.assertEqual(result['refined']['cross_calls'],0)

    def test_internal_calls_prevent_false_hot_majority(self):
        result=run([body('a','x.c'),body('aa','x.c'),body('b','y.c')],
                   'a\taa\t100\na\tb\t9\n')
        self.assertEqual(len(result['refined']['components']),2)
        self.assertEqual(result['refined']['cross_calls'],9)
        self.assertEqual(result['refined']['mapped_calls'],109)

    def test_shared_paths_global_objects_and_unknown_calls_separate(self):
        result=run([body('a','x.c',['folded[0,1]'],['global']),
                    body('b','y.c',['folded[0,1]'],['global'])],'a\tmissing\t7\n')
        self.assertEqual(result['unmapped_calls'],7)
        self.assertEqual(result['refined']['mapped_calls'],0)
        self.assertEqual(len(result['refined']['shared_ir_paths']),1)
        self.assertEqual(len(result['refined']['shared_global_objects']),1)

    def test_trace_parse_preserves_counts_and_reports_omissions(self):
        counts,bad=check.edges('# tracer: function\n t-1 [002] ..... 1.0: f <ffffffff00000000> <-g <ffffffff00000010>\nmalformed\n')
        self.assertEqual(counts,{('g','f'):1})
        self.assertEqual(bad,['malformed'])


if __name__=='__main__': unittest.main()
