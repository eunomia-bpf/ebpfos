#!/usr/bin/env python3
"""Real optimized private ABIs must keep accurate, named BTF parameters."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'indirect-plugin', 'abi-plugin', 'abi-debug-plugin', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before-abi', type=Path)
    parser.add_argument('--before-finalizer', type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr +
                    '\nEXIT ' + str(result.returncode))
        (out / 'commands.log').write_text('\n'.join(logs) + '\n')
        assert result.returncode == 0, logs[-1]
        return result.stdout

    flags = run('llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'irreader', 'bitwriter').split()
    audit = work / 'audit'
    run('clang++', ROOT / 'tools/componentizer/component_link/test-parameter-debug.cpp',
        '-o', audit, *flags, '-Wl,-z,defs')
    source = work / 'source.bc'
    run('clang', '-target', 'bpf', '-g', '-O2', '-emit-llvm', '-c',
        ROOT / 'experiments/lk-component-linker/scope-fixture.bpf.c', '-o', source)
    cached = source.read_bytes()
    members = work / 'members.txt'
    members.write_text('lk_scope_open\nlk_scope_use\nlk_rcu_open\nlk_rcu_use\n')
    names = ('bpf_preempt_disable', 'bpf_preempt_enable', 'bpf_rcu_read_lock', 'bpf_rcu_read_unlock')
    addresses = work / 'addresses.tsv'
    addresses.write_text(''.join(f'{name}\t{0x1000 + index * 0x100:x}\n' for index, name in enumerate(names)))
    native = work / 'native-functions.txt'
    native.write_text('\n'.join(names) + '\n')
    run(args.linker.resolve(), '--input', source, '--members', members,
        '--entry', 'lk_scope_entry', '--entry', 'lk_rcu_entry', '--native-addresses', addresses,
        '--native-btf-functions', native, '--out', work / 'linked.bc',
        '--graph', out / 'calls.tsv', '--layout', out / 'layout.tsv', '--scope-joins', out / 'joins.tsv')
    env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(addresses)}
    for key in ('U_BOUND_PAIRS', 'EBPFOS_COMPONENT_EXPORTS'):
        env.pop(key, None)
    run('opt', '-load-pass-plugin=' + str(args.indirect_plugin.resolve()),
        '-passes=ebpfos-indirect-dispatch,verify', work / 'linked.bc', '-o', work / 'dispatch.bc', env=env)
    finalizer = args.linker.resolve().parent / 'subprograms.so'
    variants = [('current', args.abi_plugin.resolve(), finalizer)]
    if args.before_abi and args.before_finalizer:
        variants += [('before', args.before_abi.resolve(), args.before_finalizer.resolve()),
                     ('without-ssa', args.before_abi.resolve(), finalizer),
                     ('without-normalize', args.abi_plugin.resolve(), args.before_finalizer.resolve())]
    results = {}

    def finalize(label, input_file, plugin=finalizer):
        pre = work / (label + '-pre.bc')
        artifact = work / (label + '-final.bc')
        run('opt', '-load-pass-plugin=' + str(args.abi_debug_plugin.resolve()),
            '-passes=ebpfos-abi-debug,verify', input_file, '-o', pre)
        run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-component-subprograms,verify',
            pre, '-o', artifact)
        results[label] = json.loads(run(audit, '--input', artifact))
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', artifact, '-o', out / (label + '.o'))
        return artifact

    for label, abi, plugin in variants:
        packed = work / (label + '-packed.bc')
        run('opt', '-load-pass-plugin=' + str(abi),
            '-passes=ebpfos-pack-defined-return,default<O2>,verify', work / 'dispatch.bc', '-o', packed)
        finalize(label, packed, plugin)
    for change in ('missing', 'fragment', 'conflict'):
        modified = work / (change + '.bc')
        # Mutate only debug descriptions after real return packing, before DAE.
        run('opt', '-load-pass-plugin=' + str(args.abi_plugin.resolve()),
            '-passes=ebpfos-pack-defined-return,verify', work / 'dispatch.bc', '-o', work / 'pre-dae.bc')
        run(audit, '--input', work / 'pre-dae.bc', '--change', change, '--out', modified)
        run('opt', '-passes=default<O2>,verify', modified, '-o', modified)
        finalize(change, modified)
    run(audit, '--input', work / 'current-packed.bc', '--change', 'public', '--finalize',
        '--out', work / 'public.bc')
    results['public'] = json.loads(run(audit, '--input', work / 'public.bc'))
    for label, report in results.items():
        mismatches = [f for f in report['functions'] if f['actual_arguments'] != f['debug_arguments']]
        assert len(mismatches) == (0 if label == 'current' else 2), (label, report)
    for mode, extra in (('intrinsics', []), ('records', ['--records'])):
        artifact = work / (mode + '.bc')
        run(audit, '--input', work / 'current-pre.bc', '--finalize', *extra, '--out', artifact)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', artifact, '-o', out / (mode + '.o'))
    assert (out / 'intrinsics.o').read_bytes() == (out / 'records.o').read_bytes()
    run('opt', '-load-pass-plugin=' + str(finalizer), '-passes=ebpfos-component-subprograms,verify',
        work / 'current-final.bc', '-o', work / 'twice.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'twice.bc', '-o', out / 'twice.o')
    assert (out / 'current.o').read_bytes() == (out / 'twice.o').read_bytes()
    # Check actual binary BTF through libbpf; no object repair or text parsing.
    lib = ctypes.CDLL('libbpf.so.1')
    lib.btf__parse.argtypes, lib.btf__parse.restype = [ctypes.c_char_p, ctypes.c_void_p], ctypes.c_void_p
    lib.libbpf_get_error.argtypes, lib.libbpf_get_error.restype = [ctypes.c_void_p], ctypes.c_long
    lib.btf__type_cnt.argtypes = [ctypes.c_void_p]
    lib.btf__type_by_id.argtypes, lib.btf__type_by_id.restype = [ctypes.c_void_p, ctypes.c_uint], ctypes.POINTER(ctypes.c_uint)
    lib.btf__name_by_offset.argtypes, lib.btf__name_by_offset.restype = [ctypes.c_void_p, ctypes.c_uint], ctypes.c_char_p
    lib.btf__free.argtypes = [ctypes.c_void_p]
    btf_reports, executable = {}, []
    for label, _, _ in variants:
        obj = out / (label + '.o')
        btf = lib.btf__parse(os.fsencode(obj), None)
        assert btf and not lib.libbpf_get_error(btf)
        rows = []
        try:
            for ident in range(1, lib.btf__type_cnt(btf)):
                function = lib.btf__type_by_id(btf, ident)
                if (function[1] >> 24) & 31 != 12 or function[1] & 65535 == 2:
                    continue
                name = lib.btf__name_by_offset(btf, function[0]).decode()
                proto = lib.btf__type_by_id(btf, function[2])
                parameters = [lib.btf__name_by_offset(btf, proto[3 + 2 * i]).decode()
                              for i in range(proto[1] & 65535)]
                rows.append(dict(function=name, parameters=parameters))
                if label == 'current':
                    assert len(parameters) == 1 and parameters[0], (name, parameters)
                    if name in ('lk_scope_use', 'lk_rcu_use'):
                        pointer = lib.btf__type_by_id(btf, proto[4])
                        assert (pointer[1] >> 24) & 31 == 2
                        record = lib.btf__type_by_id(btf, pointer[2])
                        assert (record[1] >> 24) & 31 == 4 and record[2] == 8
        finally:
            lib.btf__free(btf)
        btf_reports[label] = rows
        sections = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--sections', obj))[0]['Sections']
        data = obj.read_bytes()
        executable.append({s['Section']['Name']['Name']: data[s['Section']['Offset']:s['Section']['Offset'] + s['Section']['Size']]
                           for s in sections if s['Section']['Flags']['Value'] & 4})
    assert all(code == executable[0] for code in executable)
    if 'before' in results:
        run(audit, '--input', work / 'current-final.bc', '--reference', work / 'before-final.bc')
    run('llc', '-mtriple=x86_64', '-relocation-model=pic', '-filetype=obj',
        work / 'current-final.bc', '-o', work / 'host.o')
    assert source.read_bytes() == cached
    (out / 'llvm.json').write_text(json.dumps(results, indent=2) + '\n')
    (out / 'btf.json').write_text(json.dumps(btf_reports, indent=2) + '\n')
    (out / 'inventory.tsv').write_text('function\nlk_scope_entry\nlk_scope_open\nlk_scope_use\nlk_rcu_entry\nlk_rcu_open\nlk_rcu_use\n')
    (out / 'test-returns.tsv').write_text('lk_scope_entry 43\nlk_rcu_entry 44\n')
    print('LK_PARAMETER_DEBUG_HOST_PASS accurate optimized private BTF, missing/fragment/conflict/public controls, intrinsic/record equivalence, repeated ELF equality, unchanged executable bytes and cached source; KVM unmeasured')


if __name__ == '__main__':
    main()
