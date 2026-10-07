"""Source BTF prevents folded LLVM types from conflating field declarations."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'tools/componentizer/idioms'
TOOL=ROOT/'.build/m2-idiom-census/field-census'


class Fields(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(); cls.work=Path(cls.temp.name)
        cls.ir=HERE/'field-census-fixture.ll'; cls.before=cls.ir.read_bytes()
        subprocess.run(['clang-18','-target','bpf','-O1','-g','-c',HERE/'field-census-fixture.c',
                        '-o',cls.work/'source.o'],check=True)
        subprocess.run([TOOL,cls.ir,cls.work/'source.o',cls.work/'fields.json'],check=True)
        cls.data=json.loads((cls.work/'fields.json').read_text())
        cls.functions={r['function']:r for r in cls.data['functions']}

    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()

    def test_folded_ir_types_get_distinct_btf_members(self):
        a=self.functions['alpha_writer']['fields'][0]
        b=self.functions['beta_writer']['fields'][0]
        self.assertEqual(a['name'],'struct alpha.alpha')
        self.assertEqual(b['name'],'struct beta.beta')
        self.assertNotEqual(a['identity'],b['identity'])

    def test_nested_and_global_views_identify_same_declared_member(self):
        a=self.functions['alpha_writer']['fields'][0]
        for name in ['nested_writer','global_writer','atomic_writer']:
            self.assertEqual(self.functions[name]['fields'],[a])

    def test_ambiguous_source_forms_remain_unresolved(self):
        for name in ['dynamic_writer','spanning_writer','union_writer','bit_writer','mismatch_writer']:
            r=self.functions[name]
            self.assertEqual(r['fields'],[])
            self.assertEqual(sum(r['unresolved'].values()),1)

    def test_stack_and_site_accounting_are_explicit(self):
        self.assertEqual(self.functions['stack_only']['stack_sites'],1)
        self.assertEqual(self.functions['stack_only']['stack_read_sites'],1)
        self.assertEqual(self.data['write_sites'],self.data['mapped_sites']+
                         self.data['stack_sites']+self.data['unresolved_sites'])
        self.assertEqual(self.data['read_sites'],self.data['mapped_read_sites']+
                         self.data['stack_read_sites']+self.data['unresolved_read_sites'])

    def test_reader_types_and_nested_containing_layouts_are_preserved(self):
        a=self.functions['alpha_writer']['fields'][0]
        self.assertEqual(self.functions['beta_reader']['read_fields'],self.functions['beta_writer']['fields'])
        for name in ['alpha_reader','nested_reader','global_reader','atomic_writer']:
            self.assertEqual(self.functions[name]['read_fields'],[a])
        self.assertEqual({x['name'] for x in self.functions['nested_reader']['read_layouts']},
                         {'struct outer','struct alpha'})
        self.assertEqual(self.functions['alpha_reader']['fields'],[])

    def test_memory_transfer_distinguishes_source_reads_and_destination_writes(self):
        copy=self.functions['field_copy']
        self.assertEqual(copy['fields'],self.functions['alpha_writer']['fields'])
        self.assertEqual(copy['read_fields'],self.functions['beta_writer']['fields'])

    def test_pointer_fields_keep_residence_and_target_layout_users(self):
        linked=self.functions['linked_reader']
        self.assertEqual(linked['read_sites'],2)
        self.assertEqual(linked['mapped_read_sites'],2)
        self.assertEqual(linked['unresolved_reads'],{})
        self.assertEqual({x['name'] for x in linked['read_layouts']},{'struct link','struct alpha'})
        writer=self.functions['linked_writer']
        self.assertEqual(writer['fields'],self.functions['alpha_writer']['fields'])
        self.assertEqual({x['name'] for x in writer['write_layouts']},{'struct alpha'})
        self.assertEqual({x['name'] for x in writer['read_layouts']},{'struct link'})

    def test_unions_and_integer_pointer_conversions_do_not_infer_target_types(self):
        integer=self.functions['integer_pointer_reader']
        self.assertEqual(integer['mapped_read_sites'],1)
        self.assertEqual(sum(integer['unresolved_reads'].values()),1)
        self.assertEqual({x['name'] for x in integer['read_layouts']},{'struct integer_link'})
        union=self.functions['union_pointer_reader']
        self.assertEqual(union['mapped_read_sites'],0)
        self.assertEqual(sum(union['unresolved_reads'].values()),2)

    def test_dynamic_offsets_and_bitfields_remain_unknown(self):
        for name in ['dynamic_reader','bit_reader']:
            self.assertEqual(self.functions[name]['read_fields'],[])
            self.assertEqual(sum(self.functions[name]['unresolved_reads'].values()),1)

    def test_unanimous_merge_layouts_keep_readers_and_writers(self):
        self.assertEqual(self.functions['select_reader']['read_fields'],
                         self.functions['alpha_writer']['fields'])
        self.assertEqual(self.functions['phi_writer']['fields'],
                         self.functions['alpha_writer']['fields'])
        linked=self.functions['merged_link_reader']
        self.assertEqual(linked['mapped_read_sites'],2)
        self.assertEqual({x['name'] for x in linked['read_layouts']},{'struct link','struct alpha'})

    def test_merges_do_not_guess_conflicting_cyclic_or_interior_layouts(self):
        for name in ['folded_merge_reader','offset_merge_reader','cyclic_merge_reader',
                     'null_merge_reader','mixed_local_reader']:
            row=self.functions[name]
            self.assertEqual(row['read_fields'],[],name)
            self.assertEqual(sum(row['unresolved_reads'].values()),1,name)

    def test_original_ir_unchanged(self): self.assertEqual(self.before,self.ir.read_bytes())

    def test_direct_returns_use_source_btf_not_folded_ir_spelling(self):
        self.assertEqual(self.functions['alpha_result_reader']['read_fields'],
                         self.functions['alpha_writer']['fields'])
        self.assertEqual(self.functions['alias_result_reader']['read_fields'],
                         self.functions['alpha_writer']['fields'])
        self.assertEqual(self.functions['beta_result_writer']['fields'],
                         self.functions['beta_writer']['fields'])
        linked=self.functions['linked_result_reader']
        self.assertEqual(linked['mapped_read_sites'],2)
        self.assertEqual({r['name'] for r in linked['read_layouts']},{'struct link','struct alpha'})

    def test_unknown_or_erased_return_declarations_remain_unresolved(self):
        for name in ['void_result_reader','integer_result_reader','erased_result_reader',
                     'unknown_result_reader','indirect_result_reader','mismatched_call_reader']:
            row=self.functions[name]
            self.assertEqual(row['read_fields'],[],name)
            self.assertEqual(sum(row['unresolved_reads'].values()),1,name)

    def test_address_only_functions_keep_nominal_and_containing_layout_obligations(self):
        for name in ['alpha_address','beta_address','nested_address','pass_address']:
            row=self.functions[name]
            self.assertEqual(row['read_fields'],[])
            self.assertEqual(row['fields'],[])
            self.assertEqual(row['address_sites'],2)
            self.assertEqual(row['mapped_address_sites'],2)
        self.assertEqual({r['name'] for r in self.functions['alpha_address']['address_layouts']},{'struct alpha'})
        self.assertEqual({r['name'] for r in self.functions['beta_address']['address_layouts']},{'struct beta'})
        self.assertEqual({r['name'] for r in self.functions['nested_address']['address_layouts']},
                         {'struct outer','struct alpha'})
        self.assertEqual(self.functions['pass_address']['address_locations'][1]['kind'],'call_argument')
        self.assertEqual({r['name'] for r in self.functions['store_address']['address_layouts']},{'struct alpha'})

    def test_address_declarations_never_supply_bounds_or_integer_pointer_types(self):
        row=self.functions['negative_address']
        self.assertEqual({r['name'] for r in row['address_layouts']},{'struct alpha'})
        self.assertEqual([r['constant_offset'] for r in row['address_locations']],[-1,-1])
        row=self.functions['integer_address']
        self.assertEqual(row['address_layouts'],[])
        self.assertEqual(sum(row['unresolved_addresses'].values()),2)
        self.assertEqual(self.data['address_sites'],self.data['mapped_address_sites']+
                         self.data['stack_address_sites']+self.data['unresolved_address_sites'])

    def test_containment_follows_typedefs_arrays_unions_and_flexible_elements(self):
        graph=self.data['layout_dependencies']
        records={r['name']:r['btf_record'] for r in graph['records']}
        alpha=records['struct alpha']
        by_name={r['member_name']:r for r in graph['edges']
                 if r['container']==records['struct embedded_arrays']}
        self.assertEqual(by_name['items']['contained'],alpha)
        self.assertEqual(by_name['items']['array_dimensions'],[2,3])
        self.assertNotIn('pointers',by_name)
        flexible=next(r for r in graph['edges'] if r['container']==records['struct flexible_array'])
        self.assertEqual(flexible['contained'],alpha)
        self.assertEqual(flexible['array_dimensions'],[0])
        pairs={(r['container'],r['contained']) for r in graph['edges']}
        self.assertIn((records['union embedded_union'],alpha),pairs)
        self.assertIn((records['struct enclosing_union'],records['union embedded_union']),pairs)
        self.assertEqual(graph['unresolved_members'],[])

    def test_pointer_and_pointer_to_array_members_are_not_embedding(self):
        graph=self.data['layout_dependencies']
        records={r['name']:r['btf_record'] for r in graph['records']}
        for name in ['struct pointer_carrier','struct link','union union_link']:
            self.assertFalse(any(r['container']==records[name] for r in graph['edges']),name)

    def code_site(self,name,kind='store'):
        return next(r for r in self.data['code_references']['instruction_sites']
                    if r['function']==name and r['kind']==kind)

    def test_code_initializer_residences_include_arrays_and_metadata(self):
        rows=self.data['code_references']['initializer_slots']
        global_slot=next(r for r in rows if r['global']=='callback_global')
        self.assertEqual(global_slot['byte_offset'],0)
        self.assertEqual(global_slot['known_targets'],['callback_first'])
        self.assertEqual(global_slot['location']['btf_field'],'struct callback_owner.callback')
        self.assertTrue(global_slot['location']['declared_function_pointer'])
        array=sorted((r for r in rows if r['global']=='callback_array'),key=lambda r:r['byte_offset'])
        self.assertEqual([r['byte_offset'] for r in array],[0,8])
        self.assertEqual([r['known_targets'] for r in array],[['callback_first'],['callback_second']])
        self.assertTrue(next(r for r in rows if r['global']=='llvm.used')['compiler_metadata'])
        self.assertTrue(next(r for r in rows if r['global']=='named_metadata')['compiler_metadata'])
        self.assertFalse(any(r['global']=='table_address' for r in rows))

    def test_code_store_alias_and_all_select_targets_are_retained(self):
        row=self.code_site('callback_store')
        self.assertEqual(row['known_targets'],['callback_first'])
        self.assertEqual(row['location']['argument'],0)
        self.assertEqual(row['location']['btf_field'],'struct callback_owner.callback')
        self.assertTrue(row['complete_targets'])
        row=self.code_site('callback_select')
        self.assertEqual(row['known_targets'],['callback_first','callback_second'])
        self.assertTrue(row['complete_targets'])
        self.assertEqual(self.code_site('callback_atomic','atomic_store')['known_targets'],['callback_second'])

    def test_unknown_mixed_and_cyclic_targets_are_never_complete(self):
        row=self.code_site('callback_unknown')
        self.assertEqual(row['known_targets'],[])
        self.assertTrue(row['declared_function_pointer'])
        self.assertFalse(row['complete_targets'])
        for name in ['callback_mixed','callback_cycle']:
            row=self.code_site(name)
            self.assertEqual(row['known_targets'],['callback_first'])
            self.assertFalse(row['complete_targets'])

    def test_callback_clear_return_pass_and_integer_encoding_are_distinct(self):
        clear=self.code_site('callback_clear')
        self.assertEqual(clear['known_targets'],[])
        self.assertTrue(clear['may_be_null'])
        self.assertTrue(clear['complete_targets'])
        returned=self.code_site('callback_return','return')
        self.assertEqual(returned['known_targets'],['callback_first'])
        passed=self.code_site('callback_pass','call_argument')
        self.assertEqual(passed['callee'],'callback_register')
        self.assertEqual(passed['argument_index'],0)
        self.assertEqual(passed['known_targets'],['callback_first'])
        for kind in ['store','ptrtoint']:
            row=self.code_site('callback_integer',kind)
            self.assertEqual(row['known_targets'],['callback_first'])
            self.assertTrue(row['encoded'])
            self.assertFalse(row['complete_targets'])

    def transfer_site(self,name):
        return next(r for r in self.data['code_references']['memory_transfers'] if r['function']==name)

    def test_copy_intersects_initializer_declarations_without_runtime_target_credit(self):
        row=self.transfer_site('callback_copy')
        self.assertEqual(row['bytes'],16)
        self.assertFalse(row['complete_runtime_targets'])
        slot,=row['initializer_intersections']
        self.assertEqual(slot['known_initializer_targets'],['callback_first'])
        self.assertEqual(slot['source_slot_bytes'],8)
        self.assertEqual(slot['copied_bytes'],8)
        self.assertTrue(slot['fully_copied'])
        self.assertEqual(slot['destination']['btf_field'],'struct callback_owner.callback')
        self.assertEqual(slot['destination']['constant_offset'],0)
        self.assertFalse(slot['complete_runtime_targets'])
        slice_slot,=self.transfer_site('callback_copy_slice')['initializer_intersections']
        self.assertEqual(slice_slot['source_slot_offset'],8)
        self.assertEqual(slice_slot['known_initializer_targets'],['callback_second'])
        self.assertEqual(slice_slot['relative_destination_offset'],0)

    def test_partial_copy_dynamic_length_and_metadata_are_explicit(self):
        slot,=self.transfer_site('callback_copy_partial')['initializer_intersections']
        self.assertFalse(slot['fully_copied'])
        self.assertEqual(slot['copied_bytes'],4)
        self.assertEqual(slot['destination']['constant_offset'],2)
        self.assertFalse(slot['complete_runtime_targets'])
        dynamic=self.transfer_site('callback_copy_dynamic')
        self.assertFalse(dynamic['constant_length'])
        self.assertEqual(dynamic['range_reason'],'dynamic_length')
        for name in ['callback_copy_dynamic','callback_copy_zero','callback_copy_metadata']:
            self.assertEqual(self.transfer_site(name)['initializer_intersections'],[])

    def test_unknown_callback_copy_and_volatile_memmove_remain_incomplete(self):
        unknown=self.transfer_site('callback_copy_unknown')
        self.assertTrue(unknown['source_declared_callback'])
        self.assertTrue(unknown['destination_declared_callback'])
        self.assertEqual(unknown['initializer_intersections'],[])
        self.assertFalse(unknown['complete_runtime_targets'])
        move=self.transfer_site('callback_copy_move')
        self.assertEqual(move['kind'],'memmove')
        self.assertTrue(move['volatile'])
        self.assertFalse(move['complete_runtime_targets'])


if __name__=='__main__': unittest.main()
