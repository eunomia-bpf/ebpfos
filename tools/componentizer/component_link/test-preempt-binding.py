#!/usr/bin/env python3
"""Early native binding must preserve preemption lowering and split scopes."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess

SOURCE = r'''
unsigned int __preempt_count __attribute__((section(".data..percpu"))) = 0;
register unsigned long current_stack_pointer asm("rsp");
__attribute__((noinline)) void open_scope(void) {
    asm volatile("incl %%gs:%0" : "+m"(__preempt_count));
}
__attribute__((noinline)) void close_scope(void) {
    unsigned char flag;
    asm volatile("decl %%gs:%0" : "+m"(__preempt_count), "=@cce"(flag) : : "memory");
    if (flag)
        asm volatile("call preempt_schedule_thunk" : "+r"(current_stack_pointer));
}
__attribute__((section("syscall"),used)) int root(void *ctx) {
    open_scope(); close_scope(); return 7;
}
const char lk_license[] __attribute__((section("license"),used)) = "GPL";
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linker', 'scope-inventory', 'globals-plugin', 'machine-plugin',
                 'before-machine', 'work', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    logs = []

    def run(*command, ok=True, **kwargs):
        result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
        logs.append('COMMAND ' + ' '.join(map(str, command)) + '\n' + result.stdout + result.stderr)
        (out / 'commands.log').write_text('\n'.join(logs))
        if ok and result.returncode:
            raise RuntimeError(logs[-1])
        return result

    (work / 'source.c').write_text(SOURCE)
    (out / 'source.c').write_text(SOURCE)
    run('clang', '-g', '-O2', '-emit-llvm', '-c', work / 'source.c', '-o', work / 'source.bc')
    original = (work / 'source.bc').read_bytes()
    run('clang', '-g', '-O2', '-c', work / 'source.c', '-o', work / 'image.o')
    run('pahole', '-J', work / 'image.o')
    (work / 'addresses.tsv').write_text('__preempt_count\t1000\n')
    members = work / 'members.txt'
    members.write_text('open_scope\nclose_scope\n')
    env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(work / 'addresses.tsv'),
           'EBPFOS_ROUTE_BTF': str(work / 'image.o')}
    common = ['opt', '-load-pass-plugin=' + str(args.globals_plugin.resolve())]
    # Native scope placement must also see the original storage convention
    # after binding; it remains a candidate analysis, not verifier admission.
    run(*common, '-passes=ebpfos-native-globals,verify', work / 'source.bc',
        '-o', work / 'bound.bc', env=env)
    for name, file in [('native', 'source.bc'), ('bound', 'bound.bc')]:
        run(args.scope_inventory.resolve(), '--input', work / file, '--members', members,
            '--native-preempt-candidates', '--effects', out / (name + '-effects.tsv'),
            '--pairs', out / (name + '-pairs.tsv'))
        rows = list(csv.DictReader((out / (name + '-effects.tsv')).open(), delimiter='\t'))
        assert {r['function']: (r['preempt_opens'], r['preempt_closes']) for r in rows} == {
            'open_scope': ('1', '0'), 'close_scope': ('0', '1')}
    # The previous machine pass fails only when the producer binds early.
    run('opt', '-load-pass-plugin=' + str(args.before_machine.resolve()),
        '-passes=u-machine-imports,verify', work / 'bound.bc', '-o', work / 'before.bc')
    failed = run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'before.bc',
                 '-o', work / 'before.o', ok=False)
    assert failed.returncode and "constraint '{@cce}'" in failed.stderr
    objects = {}
    for name, passes in [('late', 'u-machine-imports,ebpfos-native-globals,verify'),
                         ('early', 'ebpfos-native-globals,ebpfos-native-globals,u-machine-imports,verify')]:
        run(*common, '-load-pass-plugin=' + str(args.machine_plugin.resolve()),
            '-passes=' + passes, work / 'source.bc', '-o', work / (name + '.bc'), env=env)
        run(args.linker.resolve(), '--input', work / (name + '.bc'), '--members', members,
            '--entry', 'root', '--out', work / (name + '-linked.bc'),
            '--graph', out / (name + '-calls.tsv'), '--layout', out / (name + '-layout.tsv'),
            '--scope-joins', out / (name + '-joins.tsv'))
        layout = {r['function']: r for r in csv.DictReader((out / (name + '-layout.tsv')).open(), delimiter='\t')}
        assert layout['root']['policy'] == 'global'
        assert all(layout[x]['policy'] == 'static' for x in ('open_scope', 'close_scope'))
        joins = list(csv.DictReader((out / (name + '-joins.tsv')).open(), delimiter='\t'))
        assert len(joins) == 1 and joins[0]['open_function'] == 'open_scope' and joins[0]['close_function'] == 'close_scope'
        obj = out / (name + '.o')
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (name + '-linked.bc'), '-o', obj)
        sections = json.loads(run('llvm-readobj', '--elf-output-style=JSON', '--sections', obj).stdout)[0]['Sections']
        objects[name] = {x['Section']['Name']['Name']: obj.read_bytes()[x['Section']['Offset']:x['Section']['Offset'] + x['Section']['Size']]
                         for x in sections if x['Section']['Name']['Name'] in ('.text', 'syscall')}
    assert objects['early'] == objects['late']
    # A source storage convention or a different variable name cannot grant
    # the special preemption effect. These unsupported forms remain visible.
    for name, source in [('ordinary', SOURCE.replace('.data..percpu', '.data..ordinary')),
                         ('other-symbol', SOURCE.replace('__preempt_count', 'other_count'))]:
        (work / (name + '.c')).write_text(source)
        run('clang', '-g', '-O2', '-emit-llvm', '-c', work / (name + '.c'), '-o', work / (name + '.bc'))
        run(*common, '-load-pass-plugin=' + str(args.machine_plugin.resolve()),
            '-passes=ebpfos-native-globals,u-machine-imports,verify', work / (name + '.bc'),
            '-o', work / (name + '-final.bc'), env=env)
        failed = run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (name + '-final.bc'),
                     '-o', work / (name + '.o'), ok=False)
        assert failed.returncode
    assert (work / 'source.bc').read_bytes() == original
    (out / 'inventory.tsv').write_text('function\nroot\nopen_scope\nclose_scope\n')
    (out / 'test-returns.tsv').write_text('root 7\n')
    (out / 'summary.json').write_text(json.dumps(dict(
        source_cache_unchanged=True, early_late_executable_bytes_equal=True,
        scope_pairs_joined=1, source_functions=3, global_members=1, static_members=2,
        programs_loaded=0, admitted_functions=0, per_call_cost_ns=None,
        composed_count=0, execution='not_run'), indent=2) + '\n')
    print('LK_PREEMPT_BINDING_HOST_PASS real asm, preserved native scope facts, early/late identical instructions, ordinary/other-symbol refusals')


if __name__ == '__main__':
    main()
