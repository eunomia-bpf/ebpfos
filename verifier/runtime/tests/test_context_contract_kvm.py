"""F8: typed mixed calls on real task, timer softirq and hard hrtimer paths."""
from collections import Counter
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess
import time

import pytest
from tools.common import file_lock
from tools.kvm_guest import case_option, guest
from verifier.runtime.tests.test_derived_source_obligations import standalone_reader, artifacts, private_writer_contract, source_sleep_contracts, source_declared_contracts, source_shared_contracts, source_multiple_contracts, source_semantic_contracts, source_blocking_contracts, source_alias_contracts, source_entry_contracts, source_interrupt_sharing, source_irq_transitions, source_irq_flag_reads, unproved_binding_contexts, immutable_callback_dispatch, recorded_entry_sleepability

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.guest
def test_execution_context_contracts(request, tmp_path):
    inputs = case_option(request, '--inputs', type=Path)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    config = case_option(request, '--kernel-config', type=Path)
    assert image and output
    output = output.resolve()
    results = case_option(request, '--results-csv', type=Path)
    if inputs is None:
        tree = request.config.getoption('--runtime-tree')
        if (tree is None or not (tree / 'inputs/native.bzImage').is_file()
                or not image.samefile(tree / 'inputs/native.bzImage')):
            pytest.skip('provide matching --runtime-tree or prepared F8 --inputs')
        inputs = ROOT / '.build/verifier/f8'
        inputs.mkdir(parents=True, exist_ok=True)
        tree = tree.resolve()
        config = tree / 'build/.config'
        output = output / 'execution-context'
        output.mkdir(parents=True, exist_ok=True)
        results = results or output / 'results.csv'
        env = dict(os.environ, F8_KERNEL_SOURCE=str(tree / 'kernel'),
                   F8_KERNEL_BUILD=str(tree / 'build'), F8_INPUTS=str(inputs),
                   F8_KERNEL_BTF=str(tree / 'build/vmlinux'),
                   PAHOLE=str(ROOT / 'scripts/pahole-globals.sh'))
        with file_lock(inputs.parent / 'readers.lock'), (output / 'prepare.log').open('w') as log:
            subprocess.run(['sh', Path(__file__).with_name('prepare_context_contract.sh')],
                           env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    output.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    (output / 'memory.txt').write_text(memory)
    files = {name: inputs / name for name in ('controller', 'fixture.ko', 'good.o', 'badref.o', 'badrcu.o', 'badcycle.o')}
    unload_disabled = config and '# CONFIG_MODULE_UNLOAD is not set' in config.read_text().splitlines()
    launch = '''/bin/busybox ln -s busybox /bin/sh
/bin/busybox insmod /fixture.ko > /output/insmod.stdout 2> /output/insmod.stderr
rc=$?; echo "$rc" > /output/insmod.rc
if [ "$rc" != 0 ]; then exit "$rc"; fi
/controller > /output/controller.stdout 2> /output/controller.stderr
rc=$?; echo "$rc" > /output/controller.rc
/bin/busybox dmesg > /output/dmesg
if [ "$rc" != 0 ]; then exit "$rc"; fi
'''
    if unload_disabled:
        launch += '''/bin/busybox rmmod f8_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
echo $? > /output/rmmod.rc
'''
    else:
        launch += '''attempt=0
while :; do
 /bin/busybox rmmod f8_fixture > /output/rmmod.stdout 2> /output/rmmod.stderr
 rc=$?
 if [ "$rc" = 0 ] || [ "$attempt" -ge 100 ]; then break; fi
 attempt=$((attempt + 1)); /bin/busybox sleep 0.1
done
echo "$rc" > /output/rmmod.rc
exit "$rc"
'''
    (output / 'config.json').write_text(json.dumps(dict(kernel=str(image), inputs=str(inputs),
        contexts='task; timer softirq; hard hrtimer', launch=launch.splitlines()), indent=2) + '\n')
    started, verdict = time.monotonic(), 'failed'
    try:
        guest(tmp_path, output, image, files, launch, 'run', memory_mib=2048,
              extra_qemu_args=('-cpu', 'host,pcid=off,la57=off'),
              timeout_seconds=180, retire_staging=True)

        def read(name):
            return gzip.decompress((output / 'run' / (name + '.gz')).read_bytes()).decode()

        for phase in ('insmod', 'controller'):
            assert read(phase + '.rc').strip() == '0', read(phase + '.stderr')
        if unload_disabled:
            assert int(read('rmmod.rc')) != 0
            assert read('rmmod.stderr').strip().endswith('Function not implemented')
        else:
            assert read('rmmod.rc').strip() == '0', read('rmmod.stderr')
        rows = list(csv.DictReader(io.StringIO(read('checks.csv'))))
        assert rows and all(row['passed'] == '1' for row in rows)
        counts = Counter(row['check'] for row in rows)
        # Original, selected, three refused updates, then restored.
        for check in ('real_task', 'real_softirq', 'real_hardirq', 'native_leaf_executed',
                      'rollback_original_body'):
            assert counts[check] == 6, (check, counts)
        for check in ('context_link_admitted', 'reference_consumption_refused',
                      'rcu_consumption_refused', 'rcu_recreation_refused', 'detach'):
            assert counts[check] == 1, (check, counts)
        for check in ('failed_admission_keeps_revision', 'failed_admission_keeps_programs',
                      'resource_failure_reason'):
            assert counts[check] == 3, (check, counts)
        for check in ('reference_balance', 'irq_balance', 'original_context_restored',
                      'original_resources_at_native_call'):
            assert counts[check] == 18, (check, counts)
        for check in ('derived_entry_context_found', 'derived_entry_context_contains_fixture',
                      'verified_body_executed', 'normal_verified_body'):
            assert counts[check] == 12, (check, counts)
        programs = list(csv.DictReader(io.StringIO(read('programs.csv'))))
        expected = {(variant, entry) for variant in ('good', 'badref', 'badrcu', 'badcycle')
                    for entry in ('f8_task', 'f8_softirq', 'f8_hardirq')}
        assert len(programs) == len(expected)
        assert {(r['variant'], r['entry']) for r in programs} == expected
        assert all(r['tier'] == '0' and r['scope_options'] == 'D' and
                   r['native_effects'] == 'source contracts' for r in programs)
        verdict = 'passed'
    finally:
        path = ROOT / (results or 'experiments/formal-f8/results.csv')
        path.parent.mkdir(parents=True, exist_ok=True)
        exists = path.exists()
        with path.open('a') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            if not exists:
                writer.writerow(['run', 'verdict', 'contexts', 'seconds', 'scope'])
            writer.writerow([os.path.relpath(output, ROOT), verdict, 'task;softirq;hardirq',
                             f'{time.monotonic() - started:.3f}',
                             'loaded eBPF versions; original Native owner and declared Native effects'])


@pytest.mark.guest
def test_source_derived_private_writer_contracts(request, tmp_path, private_writer_contract):
    work, summary = private_writer_contract
    assert summary['fields'][0]['write_max'] == '255'
    tool = standalone_reader('state-contract')
    for symbol, maximum in [('copies', '7'), ('wide', '255')]:
        spec = json.loads((work/'private-writers.spec.json').read_text())
        spec['symbol'] = symbol
        spec['fields'][0]['maximum'] = maximum
        declaration = tmp_path/(symbol+'.json')
        declaration.write_text(json.dumps(spec))
        subprocess.run([tool, '--input', work/'private-writers.bc',
                        '--btf', work/'private-writers.o', '--spec', declaration,
                        '--source-obligations', work/'private-writers.derived.json',
                        '--output', tmp_path/(symbol+'.h')], check=True)
    source = tmp_path/'check.c'
    source.write_text(r'''#include "state_contract.h"
#include "copies.h"
#include "wide.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>
int main(void) {
 struct rt_state_error error = {};
 if(rt_state_compatible(&wide,&wide,&error))return 1;
 if(rt_state_compatible(&copies,&copies,&error)!=-1 || errno!=EPROTO ||
    strcmp(error.reason,"writer leaves peer invariant"))return 2;
 puts("wide=compatible;narrow=writer leaves peer invariant");return 0;
}
''')
    binary = tmp_path/'check'
    subprocess.run(['clang-18', '-static', '-Wall', '-Wextra', '-Werror',
                    '-I'+str(ROOT/'verifier/runtime/link'), '-I'+str(tmp_path), source,
                    ROOT/'verifier/runtime/link/state_contract.c', '-o', binary], check=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    assert int(memory.splitlines()[1].split()[-1]) >= 6, memory
    output = request.config.getoption('--guest-results')/'private-writer-contracts'
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'),
          {'check': binary}, '/check > /output/check.log 2>&1\necho $? > /output/check.rc\n',
          'run', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    assert gzip.decompress((output/'run/check.rc.gz').read_bytes()).strip() == b'0'
    assert b'wide=compatible;narrow=writer leaves peer invariant' in gzip.decompress(
        (output/'run/check.log.gz').read_bytes())


@pytest.mark.guest
def test_source_sleep_marker_order(request, tmp_path, source_sleep_contracts):
    _, variants, rows, _ = source_sleep_contracts
    assert not next(row for row in rows if row["name"] == "branch_barrier")["resources"]["complete"]
    assert {"barrier_balanced", "barrier_under_lock", "flags_barrier", "barrier_call"} <= variants.keys()
    rejected = {name: "sleep in atomic context" for name in
                ['under_lock', 'fault_under_lock', 'nested_fault_under_lock', 'barrier_under_lock']}
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'sleep-order')


@pytest.mark.guest
@pytest.mark.parametrize('contracts', ['source_declared_contracts', 'source_shared_contracts', 'source_multiple_contracts', 'source_semantic_contracts'])
def test_source_declared_context_contracts(request, tmp_path, contracts):
    _, rows, variants = request.getfixturevalue(contracts)
    assert set(variants) == {'guarded', 'missing', 'guarded_assumption', 'missing_assumption',
                             'guarded_statement', 'missing_statement'} | ({'partial'} if contracts == 'source_multiple_contracts' else set())
    for name in ['pretend_enter', 'pretend_exit', 'excluded', 'unproved', 'attempt', 'malformed', 'compound', 'empty_contract']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    rejected = {name: 'original caller context differs' for name in ['missing', 'missing_assumption', 'missing_statement', 'partial'] if name in variants}
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, contracts)


@pytest.mark.guest
def test_source_call_blocking_states(request, tmp_path, source_blocking_contracts):
    _, rows, variants = source_blocking_contracts
    assert rows['lifetime']['invalidated'] == ['arg:0']
    rejected = {name: 'sleep in atomic context' for name in variants if name.startswith('bad')}
    rejected['lifetime'] = 'invalid block context'
    rejected['bad_mutex'] = 'blocking lock in atomic context'
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'call-blocking')


@pytest.mark.guest
def test_source_resource_aliases(request, tmp_path, source_alias_contracts):
    _, rows, variants = source_alias_contracts
    assert set(variants) == {'aliased', 'chained', 'branched', 'loop_alias', 'shadowed',
                             'address_of_deref', 'deref_address', 'round_trip_chain', 'parameter_round_trip',
                             'guarded_assumed_member', 'missing_assumed_member',
                             'good_diagnostics', 'missing_once', 'good_absence', 'good_released_absence',
                             'global_mixed', 'global_reverse', 'global_nested', 'global_wrong',
                             'mixed_member', 'reverse_member', 'local_member', 'private_member', 'nested_member',
                             'global_member', 'global_helper_member', 'distinct_member', 'mixed_recreate',
                             'return_pair', 'return_member', 'return_nested', 'return_global', 'return_branch',
                             'return_private_slot', 'return_second', 'return_cleanup', 'return_wrong', 'return_held_assumption', 'return_missing_assumption', 'return_recreated',
                             'readonly_slot_pair', 'readonly_slot_cleanup', 'readonly_slot_forward',
                             'readonly_slot_alias', 'readonly_slot_assumption', 'missing_slot_assumption',
                             'readonly_slot_loop', 'readonly_slot_early', 'readonly_slot_same_object',
                             'readonly_slot_different', 'readonly_slot_second',
                             'selected_pair', 'chosen_pair', 'selected_control', 'selected_unused', 'chosen_unused', 'selected_cleanup', 'selected_nested', 'selected_round_trip', 'selected_wrong', 'selected_recreated', 'conditional_pair', 'conditional_local', 'conditional_global', 'conditional_return', 'conditional_owner', 'conditional_recreated', 'zero_pair', 'zero_reverse', 'zero_alias', 'zero_nested', 'zero_global', 'zero_wrong', 'zero_second', 'zero_caller'}
    for name in ['selected_duplicate', 'selected_mutated', 'selected_escaped', 'selected_address_escape', 'changed', 'escaped', 'redirected', 'skipped', 'by_value', 'copied',
                 'round_trip_escape', 'round_trip_changed', 'assumed_escaped', 'bad_absence',
                 'global_double', 'global_pointer_slot', 'global_partial_overlap',
                 'duplicate_member', 'partial_member', 'byvalue_member', 'cast_member',
                 'return_duplicate', 'return_ambiguous', 'return_mutated', 'return_escaped', 'return_loaded',
                 'return_casted', 'return_erased_caller', 'return_local_caller', 'return_copy_caller', 'return_cycle',
                 'return_incomplete', 'return_unavailable', 'return_unknown_effect',
                 'return_parameter_storage_caller', 'return_pointer_storage_caller',
                 'mutable_slot_cleanup', 'volatile_slot_cleanup', 'escaping_slot_cleanup', 'cast_slot',
                 'skipped_slot', 'changed_slot_cleanup', 'copied_pointer_slot', 'global_read_slot', 'conditional_slot_cleanup', 'atomic_slot_cleanup',
                 'conditional_ambiguous', 'conditional_unknown', 'conditional_partial_overlap', 'conditional_copied', 'zero_duplicate', 'zero_nonzero', 'zero_unknown', 'zero_mutated', 'zero_partial', 'zero_effects', 'zero_copy']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    for name in ['loaded_pointer', 'round_trip_load', 'read_hold_slot', 'read_drop_slot', 'forward_drop_slot', 'assumed_loaded']:
        assert not rows[name]['certificates'], name
    assert not rows['pointer_slot']['certificates']
    assert not rows['loaded_member']['certificates']
    assert not rows['return_unbound_member']['certificates']
    assert not rows['vla_release_caller']['certificates']
    assert not rows['selected_loaded']['certificates']
    assert not rows['conditional_unbound_member']['certificates']
    _check_context_certificates_in_guest(request, tmp_path, variants,
        {name: 'original caller context differs' for name in ['selected_wrong', 'shadowed', 'missing_assumed_member', 'missing_once', 'global_wrong', 'zero_wrong', 'missing_slot_assumption', 'readonly_slot_different', 'distinct_member', 'return_wrong', 'return_missing_assumption']} | {'mixed_recreate': 'return obligations differ: inherited token released', 'return_recreated': 'invalid block context', 'conditional_recreated': 'invalid block context', 'selected_recreated': 'invalid block context'}, 'source-aliases')


@pytest.mark.guest
def test_source_irq_requirements(request, tmp_path, source_sleep_contracts):
    from verifier.runtime.tests.test_context_contract import op, program, state
    _, _, rows, _ = source_sleep_contracts
    variants, rejected = {}, {}
    for row in rows:
        name = row['name']
        if name not in {'irq_off', 'irq_on', 'irq_off_forward', 'irq_on_forward',
                        'irq_off_branch', 'irq_off_loop', 'irq_conflict', 'irq_off_nested', 'irq_on_nested'}:
            continue
        assert row['resources']['complete'] and row['resources']['certificates'], name
        for cert in row['resources']['certificates']:
            irq = cert['functions'][0]['before']['irq_disabled']
            label = name+('-off' if irq else '-on')
            variants[label] = cert
            if name == 'irq_conflict' or irq != (not name.startswith('irq_on')):
                rejected[label] = 'interrupts must be enabled' if irq else 'interrupts must be disabled'
    variants['saved-state'] = program([op('save_irq', 'flags'), op('require_irqs_disabled'),
                                      op('restore_irq', 'flags'), op('require_irqs_enabled')])
    variants['transient-enable'] = program([op('enable_irq'), op('require_irqs_disabled'),
                                           op('disable_irq')], before=state(irq=True))
    rejected['transient-enable'] = 'interrupts must be disabled'
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'irq-requirements')


def _check_context_certificates_in_guest(request, tmp_path, variants, rejected, result_name):
    from verifier.runtime.link.context_contract import certificate
    declarations, checks = [], []
    for number, (name, data) in enumerate(variants.items()):
        program = certificate(data)
        prefix = f'case_{number}'
        def state(value, suffix):
            held = ','.join(str(value.held[i]) for i in range(program.resource_count))
            stack = ','.join(str(value.irq_stack[i]) for i in range(value.irq_depth))
            declarations.extend([f'static const unsigned char {suffix}_held[] = {{{held}}};',
                                 f'static const size_t {suffix}_stack[] = {{{stack}}};'])
            return ('{'+f'.kind={value.kind},.sleepable={value.sleepable},'
                    f'.irq_disabled={value.irq_disabled},.held={suffix}_held,'
                    f'.irq_stack={suffix}_stack,.irq_depth={value.irq_depth}'+'}')
        resources = []
        for i in range(program.resource_count):
            resource = program.resources[i]
            resources.append('{'+f'{json.dumps(resource.name.decode())},'
                             f'{json.dumps(resource.object.decode())},{resource.kind}'+'}')
        declarations.append(f'static const struct rt_context_resource {prefix}_resources[] = '+
                            '{'+','.join(resources)+'};')
        functions = []
        for i in range(program.function_count):
            function, blocks = program.functions[i], []
            for j in range(function.block_count):
                block = function.blocks[j]
                label = f'{prefix}_f{i}_b{j}'
                steps = ['{'+f'{op.operation},{op.resource},{op.other},{op.callee}'+'}'
                         for op in [block.steps[k] for k in range(block.step_count)]]
                declarations.append(f'static const struct rt_context_step {label}_steps[] = '+
                                    '{'+','.join(steps)+'};')
                edges = ','.join(str(block.successors[k]) for k in range(block.successor_count))
                declarations.append(f'static const size_t {label}_edges[] = '+'{'+edges+'};')
                blocks.append('{.before='+state(block.before,label)+
                              f',.steps={label}_steps,.step_count={block.step_count},'
                              f'.successors={label}_edges,.successor_count={block.successor_count}'+'}')
            label = f'{prefix}_f{i}'
            declarations.append(f'static const struct rt_context_block {label}_blocks[] = '+
                                '{'+','.join(blocks)+'};')
            functions.append('{.name='+json.dumps(function.name.decode())+
                             ',.before='+state(function.before,label+'_before')+
                             ',.after='+state(function.after,label+'_after')+
                             f',.blocks={label}_blocks,.block_count={function.block_count},'
                             f'.external={function.external},.may_sleep={function.may_sleep}'+'}')
        declarations.append(f'static const struct rt_context_function {prefix}_functions[] = '+
                            '{'+','.join(functions)+'};')
        entries = ['{.function='+str(program.entries[i].function)+
                   ',.before='+state(program.entries[i].before,f'{prefix}_e{i}_before')+
                   ',.after='+state(program.entries[i].after,f'{prefix}_e{i}_after')+'}'
                   for i in range(program.entry_count)]
        declarations.append(f'static const struct rt_context_entry {prefix}_entries[] = '+
                            '{'+','.join(entries)+'};')
        declarations.append(f'static const struct rt_context_program {prefix} = '+'{'+
                            f'{prefix}_resources,{program.resource_count},{prefix}_functions,'
                            f'{program.function_count},{prefix}_entries,{program.entry_count}'+'};')
        result = f'rt_context_check(&{prefix},&error)'
        if name in rejected:
            checks.append(f'if({result}!=-1 || strcmp(error.reason,{json.dumps(rejected[name])}))return 2;')
        else:
            checks.append(f'if({result})return 1;')
    source, binary = tmp_path/'check.c', tmp_path/'check'
    source.write_text('#include "context_contract.h"\n#include <string.h>\n#include <stdio.h>\n'+
                      '\n'.join(declarations)+'\nint main(void){struct rt_context_error error={};\n'+
                      '\n'.join(checks)+'\nputs("source context certificates checked");return 0;}\n')
    subprocess.run(['clang-18','-static','-Wall','-Wextra','-Werror',
                    '-I'+str(ROOT/'verifier/runtime/link'),source,ROOT/'verifier/runtime/link/context_contract.c',
                    '-o',binary],check=True)
    memory = subprocess.check_output(['free','-g'],text=True)
    assert int(memory.splitlines()[1].split()[-1]) >= 6, memory
    output = request.config.getoption('--guest-results')/result_name
    guest(tmp_path/'guest',output,request.config.getoption('--kernel-image'),{'check':binary},
          '/check > /output/check.log 2>&1\necho $? > /output/check.rc\n','run',
          memory_mib=2048,timeout_seconds=180,retire_staging=True)
    assert gzip.decompress((output/'run/check.rc.gz').read_bytes()).strip() == b'0'
    assert b'source context certificates checked' in gzip.decompress((output/'run/check.log.gz').read_bytes())


@pytest.mark.guest
def test_source_assumption_entry_metadata(request, tmp_path, source_entry_contracts):
    work, checker, cases = source_entry_contracts
    files = {'check': checker, 'assertion-entry.o': work/'assertion-entry.o',
             'weaker-entry.o': work/'weaker-entry.o'}
    launch = 'set -e\n/check > /output/matrix.log 2>&1\n'
    for label, native, compiled, function, verdict in cases:
        launch += f'/check /{native} /{compiled} {function} {verdict} > /output/{label}.log 2>&1\n'
    memory = subprocess.check_output(['free', '-g'], text=True)
    assert int(memory.splitlines()[1].split()[-1]) >= 6, memory
    output = request.config.getoption('--guest-results')/'assertion-entry'
    guest(tmp_path/'guest', output, request.config.getoption('--kernel-image'), files,
          launch, 'run', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    assert gzip.decompress((output/'run/launch.rc.gz').read_bytes()).strip() == b'0'
    matrix = gzip.decompress((output/'run/matrix.log.gz').read_bytes()).decode().splitlines()
    assert matrix == ['callback object layouts: 11 cross-namespace controls passed',
                      'native context contracts: 351 standalone controls passed'], matrix
    for label, _, _, _, verdict in cases:
        assert gzip.decompress((output/'run'/(label+'.log.gz')).read_bytes()).strip() == (
            'source entry context: '+verdict).encode()


@pytest.mark.guest
def test_source_interrupt_shared_resources(request, tmp_path, source_interrupt_sharing):
    _, rows, variants, rejected = source_interrupt_sharing
    assert not rows['bound_irq']['resources']['complete']
    assert not rows['bound_irq']['resources']['certificates']
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'global-irq-sharing')


@pytest.mark.guest
def test_source_irq_transitions(request, tmp_path, source_irq_transitions):
    _, rows, variants, rejected = source_irq_transitions
    assert rows['nested']['complete'] and variants
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'source-irq-transitions')


@pytest.mark.guest
def test_source_irq_flag_reads(request, tmp_path, source_irq_flag_reads):
    _, rows, variants, rejected, _ = source_irq_flag_reads
    for name in ['vla_parameter_caller', 'vla_pointer_caller', 'vla_nested_caller', 'vla_pure_caller']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    assert rows['snapshot']['complete'] and variants
    for name in ['atomic_store_restore', 'atomic_fetch_restore', 'atomic_helper_restore',
                 'atomic_exchange_restore', 'atomic_compare_restore', 'c11_atomic_effect']:
        assert not rows[name]['complete'] and not rows[name]['certificates'], name
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'source-irq-flag-reads')


@pytest.mark.guest
def test_unproved_binding_contexts(request, tmp_path, unproved_binding_contexts):
    _, rows = unproved_binding_contexts
    variants, rejected = {}, {}
    for name in ['neutral', 'callback']:
        for certificate in rows[name]['resources']['certificates']:
            state = certificate['functions'][0]['before']
            label = name + '-' + state['kind'] + ('-sleep' if state['sleepable'] else '-nosleep') + ('-off' if state['irq_disabled'] else '-on')
            variants[label] = certificate
            if name == 'callback' and (state['kind'] not in ['task', 'boot'] or not state['sleepable'] or state['irq_disabled']):
                rejected[label] = 'sleep in atomic context'
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'unproved-binding-contexts')


@pytest.mark.guest
def test_immutable_source_callback_dispatch(request, tmp_path, immutable_callback_dispatch):
    _, _, variants, rejected = immutable_callback_dispatch
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'immutable-callback-dispatch')


@pytest.mark.guest
def test_recorded_source_entry_sleepability(request, tmp_path, recorded_entry_sleepability):
    _, profiles = recorded_entry_sleepability
    variants, rejected = {}, {}
    for profile, rows in profiles.items():
        for name in ['dispatch', 'leaf']:
            for certificate in rows[name]['resources']['certificates']:
                state = certificate['functions'][0]['before']
                label = profile + '-' + name + '-' + state['kind'] + ('-sleep' if state['sleepable'] else '-nosleep') + ('-off' if state['irq_disabled'] else '-on')
                variants[label] = certificate
                if state['kind'] not in ['task','boot'] or not state['sleepable'] or state['irq_disabled']:
                    rejected[label] = 'sleep in atomic context'
    _check_context_certificates_in_guest(request, tmp_path, variants, rejected, 'recorded-entry-sleepability')
