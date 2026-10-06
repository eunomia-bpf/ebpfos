#!/usr/bin/env python3
"""Host checks for census measurements and its read-only property; no KVM claims."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    fixture = Path(__file__).with_name('fixture.ll')
    expected = {
        'allocate_to_field': {'allocation', 'allocation_escape', 'kernel_field_write'},
        'stack_only': set(),
        'lock_irq_pair': {'lock_acquire', 'lock_release', 'lock_interrupt_state'},
        'tag_and_container': {'tagged_pointer_candidate', 'container_of_candidate'},
        'integer_flags': set(),
        'list_walk': {'list_or_tree', 'pointer_traversal_candidate', 'loop_no_static_bound'},
        'bounded_loop': set(),
        'rcu_load': {'rcu', 'rcu_pointer_load_candidate'},
        'volatile_without_rcu': set(),
        'percpu_and_reference': {'per_cpu', 'reference_count', 'kernel_field_write'},
        'copy_and_free': {'user_copy', 'free'},
        'unrelated_nested_member': set(),
        'actual_nested_list': {'list_or_tree'},
        'actual_nested_reference': {'reference_count'},
        'deferred_free_is_not_read_side': {'rcu'},
        'bh_trylock': {'lock_acquire', 'lock_release', 'lock_bottom_half'},
        'rw_irq_pair': {'lock_acquire', 'lock_release', 'lock_interrupt_state'},
        'semaphore_pair': {'lock_acquire', 'lock_release'},
        'stored_tag_test_then_subtract': {'tagged_pointer_candidate'},
        'stored_tag_mask': {'tagged_pointer_candidate'},
        'flags_choose_address': set(),
        'flags_share_address_constant': set(),
        'flags_mask_gep_index': set(),
        'asm_field_output': {'kernel_field_write'},
        'asm_field_input_only': set(),
        'asm_stack_output': set(),
        'asm_global_output': {'kernel_global_write'},
        'ordinary_global_output': {'kernel_global_write'},
        'asm_register_output_and_memory_clobber': set(),
        'file_references': {'reference_count'},
        'page_references': {'reference_count'},
        'namespace_active_references': {'reference_count'},
        'ordinary_atomic_counter': set(),
        'inline_reference_provider': {'reference_count'},
        'inline_rcu_provider': {'rcu', 'rcu_pointer_load_candidate'},
        'native_inline_imports': set(),
        'transitive_provider': set(),
        'native_transitive_import': set(),
        'pointer_condition_selects_flags': set(),
        'selects_pointer_values': {'tagged_pointer_candidate'},
        'allocation_condition_selects_existing': {'allocation', 'kernel_field_write'},
        'allocation_index_selects_existing': {'allocation', 'kernel_field_write'},
        'allocation_value_select_to_field': {'allocation', 'allocation_escape', 'kernel_field_write'},
    }
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        (work / 'cohort').write_text('\n'.join(expected) + '\n')
        (work / 'native').write_text('kmalloc\t1\nkfree\t2\n_copy_from_user\t3\n'
                                    'inline_reference_provider\t4\ninline_rcu_provider\t5\n'
                                    'transitive_provider\t6\n')
        env = {**os.environ, 'EBPFOS_IDIOM_COHORT': str(work / 'cohort'),
               'EBPFOS_IDIOM_NATIVE_SYMBOLS': str(work / 'native'),
               'EBPFOS_IDIOM_OUT': str(work / 'census.json')}
        subprocess.run(['opt-18', '-S', '-passes=verify', fixture, '-o', work / 'before.ll'], check=True)
        subprocess.run(['opt-18', '-S', '-load-pass-plugin=' + str(args.plugin.resolve()),
                        '-passes=ebpfos-idiom-census,verify', fixture,
                        '-o', work / 'after.ll'], env=env, check=True)
        assert (work / 'before.ll').read_bytes() == (work / 'after.ll').read_bytes(), 'census changed IR'
        census = json.loads((work / 'census.json').read_text())
        assert census['missing'] == []
        graph = {r['function']: r for r in census['call_graph']}
        assert graph['closure_alias_caller']['callees'] == ['closure_leaf']
        assert graph['closure_alias_caller']['indirect_sites'] == 0
        assert graph['closure_indirect_caller']['indirect_sites'] == 1
        assert graph['closure_leaf']['callees'] == []
        assert 'closure_leaf' not in {r['function'] for r in census['functions']}
        assert census['image_functions'] == []
        records = {r['function']: r for r in census['functions']}
        for name, ids in expected.items():
            measured = set(records[name]['idioms'])
            assert measured - {i for i in measured if i.startswith('native_effect:')} == ids, (name, measured, ids)
        assert records['allocate_to_field']['allocation_sinks'][0]['sinks'] == ['field:struct.box[0,0]']
        assert next(s for s in records['allocate_to_field']['sites']
                    if s['idiom'] == 'allocation_escape')['instruction'] == 3
        assert records['asm_field_output']['sites'][0]['evidence'] == 'inline-asm indirect output: field:struct.box[0,1]'
        imported = {call['callee']: set(call['effects'])
                    for call in records['native_inline_imports']['native_calls']}
        assert imported['inline_reference_provider'] == {'reference_count', 'read_only'}
        # LLVM conservatively marks a volatile load as potentially writing.
        assert imported['inline_rcu_provider'] == {'rcu', 'may_write'}
        assert 'native_effect:reference_count' in records['native_inline_imports']['idioms']
        assert 'native_effect:rcu' in records['native_inline_imports']['idioms']
        assert records['native_transitive_import']['native_calls'][0]['effects'] == ['may_write']
        assert records['allocation_condition_selects_existing']['allocation_sinks'][0]['sinks'] == []
        assert records['allocation_index_selects_existing']['allocation_sinks'][0]['sinks'] == []
        assert records['allocation_value_select_to_field']['allocation_sinks'][0]['sinks'] == ['field:struct.box[0,0]']
        env['EBPFOS_IDIOM_WHOLE_KERNEL'] = '1'
        subprocess.run(['opt-18', '-S', '-load-pass-plugin=' + str(args.plugin.resolve()),
                        '-passes=ebpfos-idiom-census,verify', fixture,
                        '-o', work / 'whole.ll'], env=env, check=True)
        assert (work / 'before.ll').read_bytes() == (work / 'whole.ll').read_bytes()
        whole = json.loads((work / 'census.json').read_text())
        all_records = {r['function']: r for r in whole['functions']}
        assert all_records['closure_alias_caller']['idioms'] == []
        assert all_records['closure_indirect_caller']['idioms'] == ['indirect_call']
    print(f'{len(expected)} idiom fixtures, alias/indirect/leaf graph checks and unchanged normalized IR: pass')


if __name__ == '__main__':
    main()
