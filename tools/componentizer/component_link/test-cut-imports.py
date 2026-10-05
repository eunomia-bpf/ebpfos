#!/usr/bin/env python3
"""Resolve actual C++ native-cut metadata; host diagnostics, no admission claim."""
import argparse
import copy
import csv
import ctypes
import json
import os
from pathlib import Path
import subprocess
import tempfile


SOURCE = '''
__attribute__((noinline)) long foo(long x) { return x + 10; }
__attribute__((noinline)) long outside(long x) { return x + 20; }
__attribute__((noinline)) long root(long x) { return foo(x) + outside(x); }
'''


def run(*command, ok=True, **kwargs):
    result = subprocess.run(list(map(str, command)), text=True, capture_output=True, **kwargs)
    if ok and result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--linker', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--indirect-plugin', type=Path, required=True)
    parser.add_argument('--btf-versions', type=Path, required=True)
    parser.add_argument('--baseline-linker', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    linker, splitter, indirect, versions = [path.resolve() for path in
        (args.linker, args.splitter, args.indirect_plugin, args.btf_versions)]
    with tempfile.TemporaryDirectory(prefix='lk-cpp-cut-') as directory:
        work = Path(directory)
        source, image = work / 'source.bc', work / 'image.o'
        (work / 'source.c').write_text(SOURCE)
        run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'source.c', '-o', source)
        run('clang', '-g', '-O1', '-c', work / 'source.c', '-o', image)
        run('pahole', '-J', image)
        type_file = work / 'types.json'
        run(versions, '--btf', image, '--out', type_file)
        types = json.loads(type_file.read_text())
        manifest = {'components': [
            {'id': 'caller', 'member_functions': ['root'],
             'exports': [{'symbol': 'root', 'btf': types['functions']['root']}],
             'imports': [{'symbol': name, 'btf': types['functions'][name]} for name in ('foo', 'outside')]},
            {'id': 'provider', 'member_functions': ['foo'],
             'exports': [{'symbol': 'foo', 'btf': types['functions']['foo']}], 'imports': []},
            {'id': 'private-copy', 'member_functions': ['foo'], 'exports': [], 'imports': []}]}
        manifest_file = work / 'manifest.json'
        manifest_file.write_text(json.dumps(manifest))
        addresses, native = work / 'addresses.tsv', work / 'native.txt'
        addresses.write_text('foo\t1000\noutside\t2000\n')
        native.write_text('foo\noutside\n')
        units = work / 'cut'
        run(splitter, '--input', source, '--out', units, '--count', '3', '--cut-native-callees',
            '--native-addresses', addresses, '--native-btf-functions', native)
        rows = list(csv.DictReader((units / 'functions.tsv').open(), delimiter='\t'))
        root = next(row for row in rows if row['function'] == 'root')
        unit = Path(root['unit'])
        assert root['native_imports'] == '2', root
        cut_ir = run('llvm-dis', unit, '-o', '-').stdout
        assert 'inttoptr (i64 4096 to ptr)' in cut_ir and 'inttoptr (i64 8192 to ptr)' in cut_ir
        command = ['--manifest', manifest_file, '--component', 'caller', '--input', unit,
                   '--out', work / 'linked.bc', '--graph', work / 'calls.tsv',
                   '--native-addresses', addresses, '--native-btf-functions', native,
                   '--image-btf', image]
        # The linker derives the native function catalogue directly from image
        # BTF. Compare with the legacy list on whole-source named calls, which
        # exercise its native binding rather than the cut's existing metadata.
        named = list(command)
        named[named.index('--input') + 1] = source
        run(linker, *named)
        legacy = (work / 'linked.bc').read_bytes()
        image_only = list(named)
        index = image_only.index('--native-btf-functions')
        del image_only[index:index + 2]
        run(linker, *image_only)
        assert (work / 'linked.bc').read_bytes() == legacy
        native_ir = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
        assert 'inttoptr (i64 8192 to ptr)' in native_ir
        assert 'root\tfoo\tcomponent_entry_pending' in (work / 'calls.tsv').read_text()
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / 'image-native.ll').write_text(native_ir)
            (args.out / 'image-native-calls.tsv').write_text((work / 'calls.tsv').read_text())
        if args.baseline_linker:
            run(args.baseline_linker.resolve(), *command)
            baseline = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
            assert 'inttoptr (i64 4096 to ptr)' in baseline
            assert 'root\tfoo\tcomponent_entry_pending' not in (work / 'calls.tsv').read_text()
            print('LK_CPP_CUT_BASELINE resolved manifest foo still calls its native address')
            if args.out:
                args.out.mkdir(parents=True, exist_ok=True)
                (args.out / 'baseline.ll').write_text(baseline)
                (args.out / 'baseline-calls.tsv').write_text((work / 'calls.tsv').read_text())

        run(linker, *command)
        linked = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
        assert 'inttoptr (i64 4096 to ptr)' not in linked
        assert 'inttoptr (i64 8192 to ptr)' in linked
        assert 'root\tfoo\tcomponent_entry_pending' in (work / 'calls.tsv').read_text()
        assert any(line.startswith('declare ') and '@foo(' in line and
                   '!ebpfos.component.import' in line and 'section ".ksyms"' not in line
                   for line in linked.splitlines())
        assert not any(line.startswith('define ') and '@foo(' in line for line in linked.splitlines())
        # I must still lower/count the native-only import, while foo stays a
        # pending component declaration rather than being rebound to native.
        env = {**os.environ, 'EBPFOS_NATIVE_ADDRESSES': str(addresses)}
        dispatched = run('opt', '-load-pass-plugin=' + str(indirect),
            '-passes=ebpfos-indirect-dispatch,verify', work / 'linked.bc',
            '-o', work / 'dispatch.bc', env=env)
        assert 'indirect_target\troot\toutside\tnative_import' in dispatched.stderr
        assert 'indirect_target\troot\tfoo\tnative_import' not in dispatched.stderr
        after = run('llvm-dis', work / 'dispatch.bc', '-o', '-').stdout
        assert 'ebpfos.component.import' in after
        assert '__ebpfos_indirect_native_calls' in after

        # Clearing .ksyms must reach actual object parsing: a still-pending
        # component is not a native kfunc accepted by stock libbpf open.
        # This separate scalar fixture has no native-only import/private fault
        # ABI, keeping the object-opening control independent of ABI lowering.
        (work / 'elf-source.c').write_text(SOURCE.replace('return foo(x) + outside(x);', 'return foo(x);'))
        run('clang', '-g', '-O1', '-emit-llvm', '-c', work / 'elf-source.c', '-o', work / 'elf-source.bc')
        elf_units = work / 'elf-cut'
        run(splitter, '--input', work / 'elf-source.bc', '--out', elf_units, '--count', '3',
            '--cut-native-callees', '--native-addresses', addresses, '--native-btf-functions', native)
        elf_root = next(row for row in csv.DictReader((elf_units / 'functions.tsv').open(), delimiter='\t')
                        if row['function'] == 'root')
        elf_command = list(command)
        elf_command[elf_command.index('--input') + 1] = elf_root['unit']
        run(linker, *elf_command, '--scalar-diagnostic')
        run('opt', '-mtriple=bpf', '-load-pass-plugin=' + str(indirect),
            '-passes=ebpfos-indirect-dispatch,verify', work / 'linked.bc',
            '-o', work / 'pending.bc', env=env)
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'pending.bc',
            '-o', work / 'pending.o')
        libbpf = ctypes.CDLL('libbpf.so.1', use_errno=True)
        libbpf.bpf_object__open_file.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
        libbpf.bpf_object__open_file.restype = ctypes.c_void_p
        libbpf.libbpf_get_error.argtypes = [ctypes.c_void_p]
        libbpf.libbpf_get_error.restype = ctypes.c_long
        libbpf.bpf_object__close.argtypes = [ctypes.c_void_p]
        obj = libbpf.bpf_object__open_file(os.fsencode(work / 'pending.o'), None)
        error = libbpf.libbpf_get_error(obj)
        if obj and error == 0:
            libbpf.bpf_object__close(obj)
            raise AssertionError('pending component object opened as a native import')
        print('LK_CPP_CUT_PENDING_OPEN_REFUSED', error, 'errno', ctypes.get_errno())

        # Missing/stale native identity must refuse conversion, not redirect a
        # different constant function pointer to the manifest export.
        original = addresses.read_text()
        for text in ('outside\t2000\n', 'foo\t1001\noutside\t2000\n'):
            addresses.write_text(text)
            failure = run(linker, *command, ok=False)
            assert failure.returncode and 'address identity mismatch or unavailable: foo' in failure.stderr
        addresses.write_text(original)
        for value, reason in (
            ('wrong', 'BTF function type'), ('', 'BTF function type')):
            bad = copy.deepcopy(manifest)
            bad['components'][0]['imports'][0]['btf'][0]['prototype'] = value
            manifest_file.write_text(json.dumps(bad))
            failure = run(linker, *command, ok=False)
            assert failure.returncode and 'component import refused: foo:' in failure.stderr and reason in failure.stderr
        manifest_file.write_text(json.dumps(manifest))

        # Actual LLVM fixtures model the private ABI and unsupported indirect
        # inventory boundaries. No production source/IR text parser is involved.
        fixture = '''
declare i32 @foo(i32)
define i64 @root(i64 %x) {
 %r = call i64 inttoptr (i64 4096 to ptr)(i64 %x), !ebpfos.indirect.targets !0
 ret i64 %r
}
!0 = !{!"direct-native", !1}
!1 = !{!"foo", null}
'''
        bad_unit = work / 'bad.ll'
        bad_unit.write_text(fixture)
        control = list(command)
        control[control.index('--input') + 1] = bad_unit
        failure = run(linker, *control, ok=False)
        assert failure.returncode and 'component cut import ABI mismatch: foo' in failure.stderr
        for text in (fixture.replace('!"direct-native"', '!"indirect"'),
                     fixture.replace('!0 = !{!"direct-native", !1}', '!0 = !{!"direct-native", !1, !1}')):
            bad_unit.write_text(text)
            failure = run(linker, *control, ok=False)
            assert failure.returncode and 'needs typed indirect entry lowering: foo' in failure.stderr
        # An absent declaration can be recreated from the actual typed call;
        # a source body is never fabricated. Supply root debug via the real cut.
        decl = next(line for line in cut_ir.splitlines() if line.startswith('declare ') and '@foo(' in line)
        # Equal LLVM types do not imply equal calling ABIs. A changed return
        # extension must refuse before the pending import can be lowered.
        bad_unit.write_text(cut_ir.replace(decl, decl.replace('i64 @foo(', 'signext i64 @foo(', 1)))
        failure = run(linker, *control, ok=False)
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / 'return-abi.ll').write_text(bad_unit.read_text())
            (args.out / 'return-abi.log').write_text(failure.stdout + failure.stderr)
        assert failure.returncode and 'component cut import ABI mismatch: foo' in failure.stderr
        bad_unit.write_text(cut_ir.replace(decl, ''))
        run(linker, *control)
        missing = run('llvm-dis', work / 'linked.bc', '-o', '-').stdout
        assert any(line.startswith('declare ') and '@foo(' in line and '!ebpfos.component.import' in line
                   for line in missing.splitlines())
        if args.out:
            args.out.mkdir(parents=True, exist_ok=True)
            (args.out / 'cut.ll').write_text(cut_ir)
            (args.out / 'linked.ll').write_text(linked)
            (args.out / 'dispatch.ll').write_text(after)
            (args.out / 'dispatch.log').write_text(dispatched.stderr)
    print('LK_CPP_CUT_IMPORTS_HOST_PASS real native cut, pending component vs counted native, stale contracts/address/ABI and indirect refusals')


if __name__ == '__main__':
    main()
