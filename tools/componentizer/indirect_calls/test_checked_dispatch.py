#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One checked-dispatch class PoC. Host results never claim KVM admission."""
import argparse
import json
from pathlib import Path
import subprocess
import struct


def bpf_metrics(path, expected_calls=10):
    """Read executable BPF instructions, without assembly-text matching."""
    data = path.read_bytes()
    assert data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<H', data, 18)[0] == 247
    offset = struct.unpack_from('<Q', data, 40)[0]
    stride, count = struct.unpack_from('<HH', data, 58)
    calls = callx = deepest = 0
    for index in range(count):
        section = struct.unpack_from('<IIQQQQIIQQ', data, offset + stride * index)
        if section[1] != 1 or not section[2] & 4:
            continue
        assert section[5] % 8 == 0
        for at in range(section[4], section[4] + section[5], 8):
            opcode, registers, displacement, immediate = struct.unpack_from('<BBhi', data, at)
            calls += opcode == 0x85
            callx += opcode == 0x8d
            if opcode & 7 in (2, 3) and registers & 15 == 10 and displacement < 0:
                deepest = max(deepest, -displacement)
    assert calls == expected_calls and callx == 0
    return dict(direct_calls=calls, callx=callx, deepest_direct_r10_offset=deepest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--source-ir', type=Path)
    parser.add_argument('--source-btf', type=Path)
    parser.add_argument('--scope', type=Path)
    parser.add_argument('--status', action='store_true', help='exercise BPF-visible rejection status and stock exceptions')
    parser.add_argument('--destructive', action='store_true', help='exercise separately flagged privileged status entries')
    args = parser.parse_args()
    args.status |= args.destructive
    mode = ['status'] if args.status else []
    cases = 11 if args.status else 10
    catalog_refused = 1 if args.status else 2
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    root = here.parents[2]
    commands = []

    def run(label, command, env=None, expected=0):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True, text=True, env=env)
        commands.append({'label': label, 'command': command, 'rc': result.returncode,
                         'stdout': result.stdout, 'stderr': result.stderr})
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        (out / (label + '.stdout')).write_text(result.stdout)
        (out / (label + '.stderr')).write_text(result.stderr)
        if result.returncode != expected:
            raise RuntimeError(f'{label}: {result.returncode}: {result.stderr[-2000:]}')
        return result.stdout

    flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs', 'all'], text=True).split()
    for name, source in [('controls', 'test_checked_dispatch.cpp'),
                         ('catalog', 'native_function_catalog.cpp')]:
        run('build-' + name, ['clang++', '-O0', here / source, '-o', out / name,
            '-I' + str(root / 'kernel/tools/lib'), *flags, '-l:libbpf.so.1', '-lelf', '-lz'])
    controls = run('controls', [out / 'controls', out / 'source.btf', out / 'dispatch.bc', out / 'entries.csv',
                               *(['destructive'] if args.destructive else mode)])
    phi_driver = '''#include <stdint.h>
#include <stdio.h>
unsigned long scalar_case(unsigned long x) { return x ^ 0xa55a5aa55aa55aa5UL; }
unsigned long other_case(unsigned long x) { return x + 19UL; }
unsigned long getter(void) { return (unsigned long)&scalar_case; }
unsigned long getter_other(void) { return (unsigned long)&other_case; }
'''
    shapes = [(edges, reverse) for edges in (2, 3, 5) for reverse in (0, 1)]
    for edges, reverse in shapes:
        phi_driver += f'extern void *phi_duplicate_{edges}_{reverse}(unsigned);\n'
    phi_driver += 'int main(void) {\n'
    for edges, reverse in shapes:
        phi_driver += f'''for(unsigned i=0;i<257;++i) {{
 unsigned selector=i%9; void *p=phi_duplicate_{edges}_{reverse}(selector);
 void *expected=selector<{edges}?(void *)&scalar_case:(void *)&other_case;
 if(p!=expected)return 1;
 unsigned long x=(unsigned long)i*0x9e3779b97f4a7c15UL;
 printf("{edges}:{reverse}:%u:%lu\\n",i,((unsigned long (*)(unsigned long))p)(x));
}}\n'''
    phi_driver += 'return 0; }\n'
    (out / 'reference-phi-driver.c').write_text(phi_driver)
    phi_results = []
    for arm in ('before', 'after'):
        run('build-reference-phi-' + arm, ['clang', '-Wno-override-module', '-O2',
            out / ('dispatch.bc.reference-phi.' + arm + '.bc'), out / 'reference-phi-driver.c',
            '-o', out / ('reference-phi-' + arm)])
        phi_results.append(run('reference-phi-' + arm, [out / ('reference-phi-' + arm)]))
    assert phi_results[0] == phi_results[1] and len(phi_results[0].splitlines()) == 1542
    run('bpf-callers', ['clang', '-target', 'bpf', '-mcpu=v3', '-O2', '-c',
        out / 'dispatch.bc.callers.bc', '-o', out / 'callers.bpf.o'])
    bpf = bpf_metrics(out / 'callers.bpf.o', cases * (2 if args.status else 1))
    run('native-source', ['clang', '-O0', '-g', '-gdwarf-4', '-emit-llvm', '-c',
        here / 'checked_dispatch_cases.c', '-o', out / 'originals.bc'])
    catalog = json.loads(run('catalog', [out / 'catalog', out / 'originals.bc', out / 'source.btf', out / 'catalog.bc']))
    assert catalog == {'callable': cases, 'refused': catalog_refused}, catalog
    # Image capture retains multiple native entries for one source spelling.
    # The ordinary callback must not erase either flags or argument contracts.
    (out / 'capture.def').write_text(
        'NATIVE_FUNCTION(source_alias, read_case, 0)\n'
        'NATIVE_FUNCTION(source_alias, scalar_case, KF_DESTRUCTIVE)\n'
        'NATIVE_FUNCTION(pointer_case, pointer_case, KF_RET_NULL)\n'
        'NATIVE_ARG(read_case, 0, "arg:nonnull")\n')
    restricted = json.loads(run('capture-contracts', [out / 'catalog', out / 'originals.bc',
        out / 'source.btf', out / 'capture.bc', out / 'dispatch.bc.requests.json',
        out / 'capture-exports.def', out / 'capture.def']))
    assert restricted['callable'] == cases - 2 and restricted['refused'] == catalog_refused + 2, restricted
    assert restricted['exports']['dispatch_entries'] == cases
    retained = json.loads(run('retain-native-inputs', [out / 'catalog', '--retain-boundary',
        out / 'originals.bc', out / 'capture.def', out / 'retained.bc']))
    assert retained['retained_native_entries'] == 3, retained
    prototype_source = '''
void original_assembly(void);
int unrelated_state = 7;
void unrelated_body(void) { ++unrelated_state; }
struct ebpfos_native_proto_original_assembly { __typeof__(&original_assembly) fn; };
static const struct ebpfos_native_proto_original_assembly
ebpfos_native_proto_capture_original_assembly __attribute__((used)) = { &original_assembly };
'''
    for variant, source in [('declaration', prototype_source),
                            ('definition', prototype_source.replace('void original_assembly(void);',
                             'void original_assembly(void) {}'))]:
        (out / (variant + '.c')).write_text(source)
        run('prototype-' + variant + '-source', ['clang', '-O0', '-g', '-emit-llvm', '-c',
            out / (variant + '.c'), '-o', out / (variant + '.bc')])
        run('prototype-' + variant, [out / 'catalog', '--prototype-only',
            out / (variant + '.bc'), out / (variant + '-types.bc')], expected=0 if variant == 'declaration' else 1)
    run('prototype-object', ['llc', '-filetype=obj', out / 'declaration-types.bc', '-o', out / 'prototype.o'])
    symbols = run('prototype-symbols', ['llvm-nm', '--defined-only', out / 'prototype.o']).splitlines()
    assert len(symbols) == 1 and symbols[0].split()[-1] == 'ebpfos_native_proto_capture_original_assembly', symbols
    exports = json.loads(run('export-originals', [out / 'catalog', out / 'originals.bc', out / 'source.btf',
        out / 'exported-originals.bc', out / 'dispatch.bc.requests.json', out / 'exported.def']))
    assert exports['callable'] == cases and exports['refused'] == catalog_refused
    assert exports['exports']['dispatch_entries'] == cases and exports['exports']['reference_entries'] == 1, exports
    if args.destructive:
        lines=(out / 'exported.def').read_text().splitlines()
        dispatch_lines=[line for line in lines if '__ebpfos_function_ref_' not in line]
        assert len(dispatch_lines)==cases and all('KF_DESTRUCTIVE' in line and
            '__ebpfos_checked_destructive_status_p' in line for line in dispatch_lines)
        effectful=json.loads(run('destructive-catalog', [out/'catalog', '--destructive-dispatch',
            out/'originals.bc',out/'source.btf',out/'destructive-catalog.bc',
            out/'dispatch.bc.requests.json',out/'destructive.def',out/'capture.def']))
        # The registration alias retains scalar_case's privilege effect; the
        # separate read_case argument contract remains outside this class.
        assert effectful['callable']==cases-1 and effectful['refused']==catalog_refused+1
        invalid=dict(json.loads((out/'dispatch.bc.requests.json').read_text()), checked_status=False)
        (out/'invalid-effect-mode.json').write_text(json.dumps(invalid))
        run('refuse-hidden-privilege-status',[out/'catalog',out/'originals.bc',out/'source.btf',
            out/'invalid.bc',out/'invalid-effect-mode.json',out/'invalid.def'],expected=-6)
    # Adding a prototype must retain the original callable catalog and the
    # already published entries. Rebuilding all descriptions in a different
    # visitation order can change recursive full-record/FWD edges.
    whole_requests = json.loads((out / 'dispatch.bc.requests.json').read_text())
    first = dict(whole_requests, dispatch=whole_requests['dispatch'][:1], references=[])
    remaining = dict(whole_requests, dispatch=whole_requests['dispatch'][1:])
    (out / 'first-requests.json').write_text(json.dumps(first))
    (out / 'remaining-requests.json').write_text(json.dumps(remaining))
    initial = json.loads(run('initial-exports', [out / 'catalog', out / 'originals.bc', out / 'source.btf',
        out / 'initial.bc', out / 'first-requests.json', out / 'initial.def']))
    extended = json.loads(run('extend-exports', [out / 'catalog', '--extend', out / 'initial.bc',
        out / 'source.btf', out / 'extended.bc', out / 'remaining-requests.json', out / 'extended.def']))
    assert extended['extended'] and extended['exports']['dispatch_entries'] == cases - 1
    assert extended['exports']['reference_entries'] == 1
    first_entry = initial['exports']['entries'][0]['entry']
    run('extend-retained-body', ['llvm-diff', out / 'initial.bc', out / 'extended.bc', first_entry])
    # An explicit boundary list can refresh permissions after a generic ABI
    # proof improves. Existing entries, bodies and published types stay intact.
    (out / 'empty-requests.json').write_text(json.dumps(dict(dispatch=[], references=[])))
    (out / 'empty-boundary.def').write_text('')
    refreshed = json.loads(run('refresh-catalog', [out / 'catalog', '--extend', out / 'capture.bc',
        out / 'source.btf', out / 'refreshed.bc', out / 'empty-requests.json',
        out / 'refreshed.def', out / 'empty-boundary.def']))
    assert refreshed['previous_callable'] == cases - 2 and refreshed['callable'] == cases
    # Generated entry/witness bodies and the reference getter are deliberately
    # outside the original-source callable catalog as well.
    assert refreshed['added_callable'] == 2 and refreshed['refused'] == catalog_refused + cases * 2 + 1
    for function in ('read_case', 'scalar_case'):
        run('refresh-retained-' + function, ['llvm-diff', out / 'capture.bc', out / 'refreshed.bc', function])
    run('refresh-permission-loss', [out / 'catalog', '--extend', out / 'initial.bc',
        out / 'source.btf', out / 'permission-loss.bc', out / 'empty-requests.json',
        out / 'permission-loss.def', out / 'capture.def'], expected=-6)
    run('extend-missing-catalog', [out / 'catalog', '--extend', out / 'originals.bc',
        out / 'source.btf', out / 'absent-catalog.bc', out / 'remaining-requests.json',
        out / 'absent-catalog.def'], expected=1)
    run('extend-collision', [out / 'catalog', '--extend', out / 'initial.bc',
        out / 'source.btf', out / 'collision.bc', out / 'first-requests.json',
        out / 'collision.def'], expected=-6)
    # Same physical pointer ABI, different nominal source record; an absent
    # original also cannot become a fabricated external declaration.
    requests = json.loads((out / 'dispatch.bc.requests.json').read_text())
    requests['references'].extend(json.loads((out / 'dispatch.bc.negative-references.json').read_text()))
    requests['references'].append(dict(requests['references'][0], symbol='absent_original'))
    (out / 'negative-requests.json').write_text(json.dumps(requests))
    refused = json.loads(run('refuse-exports', [out / 'catalog', out / 'originals.bc', out / 'source.btf',
        out / 'refused-originals.bc', out / 'negative-requests.json', out / 'refused.def']))
    assert refused['exports']['reference_entries'] == 1
    assert sum(row['status'] == 'missing_or_incompatible_original_definition'
               for row in refused['exports']['entries']) == 2
    reasons = {row.get('symbol'): row.get('reason') for row in refused['exports']['entries']
               if row['status'] != 'emitted'}
    assert reasons == {'read_case': 'original native source prototype differs from requested BTF',
                       'absent_original': 'no original native symbol'}, reasons
    run('build-differential', ['clang++', '-O0', '-rdynamic', here / 'test_checked_dispatch_native.cpp',
        out / 'exported-originals.bc', '-o', out / 'differential',
        '-I' + str(root / 'kernel/tools/lib'), '-l:libbpf.so.1', '-ldl'])
    # The original C and compiler-generated C debug units carry BTF. C++
    # orchestration types are deliberately absent from pahole's input.
    run('native-btf', ['pahole', '-J', out / 'differential'])
    native = run('native', [out / 'differential', out / 'entries.csv', 'native', *mode])
    checked = run('checked', [out / 'differential', out / 'entries.csv', 'checked', *mode])
    assert native == checked and len(native.splitlines()) == 65
    negative = run('negative', [out / 'differential', out / 'entries.csv', 'negative', *mode])
    assert len(negative.splitlines()) == (13 if args.status else 11)
    summary = {'host_controls': controls.strip(), 'cases': cases, 'inputs': 64,
               'negative_targets_trapped': 0 if args.status else 7, 'invalid_buffer_lengths_trapped': 0 if args.status else 4,
               'status_refusals': 13 if args.status else 0, 'function_reference_matches': True,
               'native_catalog': catalog, 'kvm': False, 'admitted': 0}
    summary['bpf_callers'] = bpf
    summary['reference_phi_differential_pairs'] = 1542
    summary['original_module_exports'] = exports
    summary['incremental_exports'] = extended
    if any([args.source_ir, args.source_btf, args.scope]):
        assert all([args.source_ir, args.source_btf, args.scope])
        run('build-poc', ['clang++', '-O0', here / 'checked_dispatch_poc.cpp', '-o', out / 'poc',
            '-I' + str(root / 'kernel/tools/lib'), *flags, '-l:libbpf.so.1', '-lelf', '-lz'])
        command = [out / 'poc', args.source_ir.resolve(), args.source_btf.resolve(), args.scope.resolve(), out / 'native.bc']
        emitted = json.loads(run('source-group', [*command, *(['destructive'] if args.destructive else mode)]))
        run('build-source-entries', ['clang', '-O0', '-g', '-c', out / 'native.bc', '-o', out / 'native.o'])
        run('source-entry-btf', ['pahole', '-J', out / 'native.o'])
        applied = json.loads(run('apply-source-group', [*command, out / 'native.o', out / 'native.bc.def']))
        (out / 'empty.def').write_text('')
        absent = json.loads(run('absent-registration', [*command, out / 'native.o', out / 'empty.def']))
        assert absent['advanced_calls'] == absent['advanced_addresses'] == 0
        summary['source_emitted'] = emitted
        summary['source_applied'] = applied
        summary['absent_registration'] = {'advanced_calls': 0, 'advanced_addresses': 0}
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
