#!/usr/bin/env python3
"""Generic memory contracts survive LLVM symbol renaming; native identities stay exact."""
import argparse
import json
import os
from pathlib import Path
import struct
import subprocess
from tools.componentizer.tests.test_abi_frame_types import btf_types
from tools.componentizer.tests.test_elf_types import sections
from tests.compiler.btf import storage_size


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--baseline-plugin', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv, env=None):
        argv = list(map(str, argv))
        r = subprocess.run(argv, capture_output=True, text=True, env=env)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append({'argv': argv, 'returncode': r.returncode})
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        r.check_returncode()
        return r.stdout

    native = a.out / 'native.c'
    native.write_text('struct record { unsigned long value; }; unsigned long read_record(const struct record *p) { return p->value; }\n')
    run('native', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', native, '-o', a.out / 'native.o'])
    env = {**os.environ, 'EBPFOS_TYPE_BTF': str((a.out / 'native.o').resolve())}
    reports = []
    for label, text, renamed, expected in [
        ('plain', native.read_text(), False, 1),
        ('renamed', native.read_text(), True, 1),
        ('wrong-field', native.read_text().replace('value', 'other'), True, 1),
        ('forward', 'struct record; unsigned long read_record(const struct record *p) { return p != 0; }\n', True, 1),
        ('no-native-symbol', native.read_text().replace('read_record', 'unrelated'), True, 1),
        ('linked-symbol', native.read_text(), False, 1),
        ('linked-void', 'unsigned long read_record(const void *p) { return *(const unsigned long *)p; }\n', False, 2),
        ('linked-writer', 'struct record { unsigned long value; }; void read_record(struct record *p,unsigned long n) { p->value+=n; }\n', False, 1),
        ('linked-optional-writer', 'struct record { unsigned long value; }; void read_record(struct record *p,unsigned long n) { if(p)p->value+=n; }\n', False, 0),
        ('linked-tagged', 'unsigned long read_record(const unsigned long __attribute__((btf_type_tag("user"))) *p) { return *p; }\n', False, 0),
        ('linked-escape', 'const void *saved; unsigned long read_record(const void *p) { saved=p; return *(const unsigned long *)p; }\n', False, 1),
    ]:
        source = a.out / (label + '.c')
        source.write_text(text)
        run(label + '-source', ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-delete-null-pointer-checks', '-emit-llvm', '-S', source, '-o', a.out / (label + '.ll')])
        ir = (a.out / (label + '.ll')).read_text()
        if renamed:
            # Test input only: retain the real LLVM symbol and type graph,
            # as a debug-name producer does, while changing its display name.
            name = 'unrelated' if label == 'no-native-symbol' else 'read_record'
            ir = ir.replace('!DISubprogram(name: "' + name + '"', '!DISubprogram(name: "renamed_' + name + '"')
            (a.out / (label + '.ll')).write_text(ir)
        if label.startswith('linked-'):
            # LLVM linking renames a private body while leaving its source scope.
            ir=ir.replace('@read_record(', '@read_record.7(')
            (a.out / (label + '.ll')).write_text(ir)
        lower = ['opt-18', '-load-pass-plugin=' + str(a.plugin.resolve()), '-passes=ebpfos-btf-call-types,verify']
        result = json.loads(run(label + '-lower', [*lower, a.out / (label + '.ll'), '-o', a.out / (label + '.bc')], env))
        assert result['call_parameters'] == expected, (label, result)
        repeat = json.loads(run(label + '-repeat', [*lower, a.out / (label + '.bc'), '-o', a.out / (label + '-twice.bc')], env))
        assert repeat['call_parameters'] == 0, (label, repeat)
        run(label + '-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out / (label + '.bc'), '-o', a.out / (label + '.o')])
        types = btf_types(a.out / (label + '.o'))
        primary = {i for i,t in types.items() if t['kind']==12 and not t['name'].startswith('__ebpfos_')}
        tags = [entry for entry in types.values() if entry['kind'] == 17 and entry['target'] in primary and entry['name'] in ('arg:untrusted','arg:nonnull')]
        # One pointer parameter can gain both non-NULL and read-only facts;
        # the counter counts facts, while this list selects nullness tags only.
        assert len(tags) == bool(expected) and all(struct.unpack('<i', t['payload'])[0] == 0 for t in tags), (label,tags,expected)
        if label=='linked-void':
            function=next(t for i,t in types.items()if i in primary)
            prototype=types[function['target']]
            pointer=types[struct.unpack_from('<II',prototype['payload'])[1]]
            roles={t['name']for t in types.values()if t['kind']==17 and t['target']in primary}
            assert {'arg:nonnull','arg:readonly'}<=roles,(label,roles)
            assert storage_size(types,pointer['target'])==8,(label,pointer)

        assert not any(t['name']=='arg:trusted' for t in types.values() if t['kind']==17)
        run(label + '-before-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', a.out / (label + '.ll'), '-o', a.out / (label + '-before.o')])
        before = sections((a.out / (label + '-before.o')).read_bytes())[1]
        after = sections((a.out / (label + '.o')).read_bytes())[1]
        assert all(data == after[name][1] for name, (header, data) in before.items() if header[2] & 4), label
        if label in ('wrong-field','no-native-symbol','linked-symbol'):
            function=next(t for t in types.values() if t['kind']==12)
            prototype=types[function['target']]
            pointer=types[struct.unpack_from('<II',prototype['payload'])[1]]
            assert pointer['kind']==2, (label,pointer)
            if pointer['target']:
                # A fixed scalar read retains a read-only memory contract,
                # including when its source record differs from native BTF.
                # It gains no native trusted-pointer authority.
                roles={t['name']for t in types.values()if t['kind']==17 and t['target']in primary}
                assert {'arg:nonnull','arg:readonly'}<=roles, (label,roles)
                assert 'arg:trusted'not in roles
            else:
                assert 'ebpfos.source.value-abi' in run(label+'-source-contract',['llvm-dis-18',a.out/(label+'.bc'),'-o','-'])
        if a.baseline_plugin and (label in ('wrong-field','no-native-symbol') or label.startswith('linked-')):
            previous = json.loads(run(label + '-baseline', ['opt-18', '-load-pass-plugin=' + str(a.baseline_plugin.resolve()),
                '-passes=ebpfos-btf-call-types,verify', a.out / (label + '.ll'), '-disable-output'], env))
            assert previous['call_parameters'] == (1 if label=='wrong-field' else 0), (label,previous)
        reports.append({'case': label, 'call_parameters': result['call_parameters'], 'prototypes_recovered': 0})
    summary = {'cases': reports, 'executable_bytes_unchanged': True, 'no_native_trust_added': True, 'writer_nonnull_requirement_preserved': True,
        'optional_and_qualified_views_excluded': True, 'escaping_memory_receives_no_native_identity': True,
        'unmatched_records_gain_no_native_identity': True, 'linked_private_spellings_supported': True, 'forward_source_record_retained': True, 'idempotent_contracts': True,
        'stock_admission_claim': False}
    (a.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
