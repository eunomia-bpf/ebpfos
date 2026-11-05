"""Bind a named object retained with anonymous ConstantMerge debug data."""
import argparse
import csv
import gzip
import io
import json
import re
from pathlib import Path
import subprocess
import pytest
from tests.toolchain import ROOT, WORK, build, libbpf
from tools.kvm_guest import guest
from tools.common import run_logged


@pytest.mark.guest
def test_named_alias(guest_arguments):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'codegen', 'pahole']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--before', type=Path)
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent

    def run(label, argv, failed=False):
        result = subprocess.run(list(map(str, argv)), capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(result.stdout + result.stderr))
        if not failed:
            result.check_returncode()
        return result

    source = here / 'named_alias_fixture.c'
    flags = ['clang-18', '-O0', '-fsigned-char', '-g', '-gdwarf-5']
    run_logged([*flags, '-DNAMED_ALIAS_EXECUTABLE', '-emit-llvm', '-c', source, '-o', work / 'native-source.bc'], out / ('native-ir' + '.log.gz'))
    for index in [1, 2]:
        (work / ('extra-' + str(index) + '.c')).write_text('#include "' + str(source) + '"\n')
        run_logged([*flags, '-DNAMED_ALIAS_EXTRA=' + str(index), '-emit-llvm', '-c', work / ('extra-' + str(index) + '.c'), '-o', work / ('native-extra-' + str(index) + '.bc')], out / ('native-extra-' + str(index) + '.log.gz'))
    run_logged(['llvm-link-18', work / 'native-extra-1.bc', work / 'native-extra-2.bc', '-o', work / 'native-pool.bc'], out / ('native-pool' + '.log.gz'))
    run_logged(['opt-18', '-passes=constmerge', work / 'native-pool.bc', '-o', work / 'native-pooled.bc'], out / ('native-merge' + '.log.gz'))
    run_logged(['llvm-link-18', work / 'native-source.bc', work / 'native-pooled.bc', '-o', work / 'native-linked.bc'], out / ('native-link' + '.log.gz'))
    names = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    run_logged(['opt-18', '-load-pass-plugin=' + str(names), '-passes=wk-native-symbol-names,verify', work / 'native-linked.bc', '-o', work / 'native-named.bc'], out / ('native-names' + '.log.gz'))
    run_logged([*flags, '-no-pie', work / 'native-named.bc', '-o', work / 'native'], out / ('native' + '.log.gz'))
    run_logged([args.pahole.resolve(), '-j1', '--btf_features=var,global_var', '--btf_encode_detached=' + str(work / 'native.btf'), work / 'native'], out / ('native-btf' + '.log.gz'))
    run_logged(['llvm-objcopy-18', '--add-section=.BTF=' + str(work / 'native.btf'), work / 'native', work / 'native-image'], out / ('native-image' + '.log.gz'))
    views = build('native_set/append_storage_views.cpp')
    run_logged([views, work / 'native-image', work / 'storage.btf'], out / ('views' + '.log.gz'))
    run_logged(['llvm-objcopy-18', '--update-section=.BTF=' + str(work / 'storage.btf'), work / 'native-image', work / 'image'], out / ('image' + '.log.gz'))
    source_flags = ['clang-18', '-O1', '-Xclang', '-disable-llvm-passes', '-fsigned-char', '-g', '-gdwarf-5', '-target', 'bpf', '-emit-llvm', '-c', source]
    run_logged([*source_flags, '-o', work / 'source-main.bc'], out / ('source-main' + '.log.gz'))
    for index in [1, 2]:
        run_logged([*source_flags[:-1], work / ('extra-' + str(index) + '.c'), '-DNAMED_ALIAS_EXTRA=' + str(index), '-o', work / ('source-extra-' + str(index) + '.bc')], out / ('source-extra-' + str(index) + '.log.gz'))
    run_logged(['llvm-link-18', work / 'source-main.bc', work / 'source-extra-1.bc', work / 'source-extra-2.bc', '-o', work / 'source.bc'], out / ('source' + '.log.gz'))
    run_logged(['opt-18', '-passes=constmerge,internalize,globaldce', '-internalize-public-api-list=alias_step,literal_only,literal_again,literal_wide,literal_extent,literal_index,header_one,header_two', work / 'source.bc', '-o', work / 'merged.bc'], out / ('merge' + '.log.gz'))
    merger = build('native_set/test_merged_storage.cpp')
    # An unknown Native array bound cannot remove a same-position candidate.
    native_ir = run_logged(['llvm-dis-18', work / 'native-named.bc', '-o', '-'], out / ('native-opaque-ir' + '.log.gz')).stdout.decode()
    peer = next(line for line in native_ir.splitlines() if line.startswith('@') and 'c"a different extent' in line)
    expression = re.search(r'!dbg !(\d+)', peer).group(1)
    metadata = dict(re.findall(r'^!(\d+) = (.*)$', native_ir, re.M))
    variable = re.search(r'var: !(\d+)', metadata[expression]).group(1)
    array = re.search(r'type: !(\d+)', metadata[variable]).group(1)
    element = re.search(r'baseType: !(\d+)', metadata[array]).group(1)
    fresh = max(map(int, metadata)) + 1
    opaque = re.sub(r'type: !\d+', 'type: !' + str(fresh), metadata[variable], count=1)
    native_ir = native_ir.replace('!' + variable + ' = ' + metadata[variable], '!' + variable + ' = ' + opaque)
    native_ir += '\n!' + str(fresh) + ' = !DICompositeType(tag: DW_TAG_array_type, baseType: !' + element + ', elements: !' + str(fresh + 1) + ')\n'
    native_ir += '!' + str(fresh + 1) + ' = !{!' + str(fresh + 2) + '}\n!' + str(fresh + 2) + ' = !DISubrange(count: -1)\n'
    (work / 'native-opaque.ll').write_text(native_ir)
    opaque_build = run_logged([*flags, '-no-pie', work / 'native-opaque.ll', '-o', work / 'native-opaque'], out / ('native-opaque' + '.log.gz'))
    assert b'ignoring invalid debug info' not in opaque_build.stderr
    missing_type = run_logged([merger, work / 'merged.bc', work / 'opaque.bc', work / 'native-opaque'], out / ('opaque-refusal' + '.log.gz'), check=not True)
    assert missing_type.returncode == 10 and not (work / 'opaque.bc').exists()
    # Compatible CUs must identify one allocation; two same-valued objects
    # with the same source origin cannot be selected by their contents.
    pool = run_logged(['llvm-dis-18', work / 'native-pool.bc', '-o', '-'], out / ('separate-ir' + '.log.gz')).stdout.decode()
    lines = pool.splitlines()
    selected = [i for i, line in enumerate(lines) if line.startswith('@') and 'c"shared source' in line]
    assert len(selected) == 2
    for index in selected:
        lines[index] = lines[index].replace('unnamed_addr ', '')
    (work / 'native-separate-pool.ll').write_text('\n'.join(lines) + '\n')
    run_logged(['opt-18', '-passes=constmerge', work / 'native-separate-pool.ll', '-o', work / 'native-separate-pool.bc'], out / ('separate-merge' + '.log.gz'))
    run_logged(['llvm-link-18', work / 'native-source.bc', work / 'native-separate-pool.bc', '-o', work / 'native-separate-linked.bc'], out / ('separate-link' + '.log.gz'))
    run_logged(['opt-18', '-load-pass-plugin=' + str(names), '-passes=wk-native-symbol-names,verify', work / 'native-separate-linked.bc', '-o', work / 'native-separate.bc'], out / ('separate-names' + '.log.gz'))
    run_logged([*flags, '-no-pie', work / 'native-separate.bc', '-o', work / 'native-separate'], out / ('separate-native' + '.log.gz'))
    separate = run_logged([merger, work / 'merged.bc', work / 'separate-out.bc', work / 'native-separate'], out / ('separate-refusal' + '.log.gz'), check=not True)
    assert separate.returncode == 10 and not (work / 'separate-out.bc').exists()
    run_logged([merger, work / 'merged.bc', work / 'renamed.bc', work / 'image'], out / ('rename' + '.log.gz'))
    if args.before:
        before = run_logged([args.before.resolve(), work / 'renamed.bc', work / 'image', work / 'before.bc', '--require-bound'], out / ('before' + '.log.gz'), check=not True)
        assert before.returncode == 6 and not (work / 'before.bc').exists()
    binder = build('native_set/typed_kernel_globals.cpp')
    bindings = json.loads(run_logged([binder, work / 'renamed.bc', work / 'image', work / 'bound.bc', '--require-bound'], out / ('bind' + '.log.gz')).stdout)
    assert {'states', 'extra'} <= {row['symbol'] for row in bindings if row['status'] == 'typed kernel symbol'}
    # Anonymous addresses are recovered on the complete host module. The
    # execution control below retains only alias_step's original named arrays.
    bound_ir = run_logged(['llvm-dis-18', work / 'bound.bc', '-o', '-'], out / ('bound-ir' + '.log.gz')).stdout.decode()
    assert '__compiler_anonymous_' not in bound_ir
    run_logged(['llvm-extract-18', '--func=alias_step', '--recursive', work / 'bound.bc', '-o', work / 'leaf.bc'], out / ('leaf' + '.log.gz'))
    private_storage = build('native_set/test_array_private_storage.cpp')
    run_logged([private_storage, work / 'source.bc', work / 'leaf.bc', work / 'private.bc'], out / ('fixture-storage' + '.log.gz'))
    run_logged(['clang-18', '-O2', '-g', '-gdwarf-5', '-I' + str(ROOT / 'kernel/tools/lib'), '-emit-llvm', '-c', here / 'named_alias_program.c', '-o', work / 'entry.bc'], out / ('entry' + '.log.gz'))
    run_logged(['llvm-link-18', work / 'private.bc', work / 'entry.bc', '-o', work / 'linked.bc'], out / ('link' + '.log.gz'))
    lowering = build('plan/x86_ir_pass.cpp', plugin=True)
    run_logged(['opt-18', '-load-pass-plugin=' + str(lowering), '-passes=p-x86-lower,always-inline,globaldce,verify', work / 'linked.bc', '-o', work / 'bpf.bc'], out / ('lower' + '.log.gz'))
    run_logged([args.codegen.resolve(), '-stack-size-section', work / 'bpf.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'))
    run_logged([*flags, '-c', source, '-o', work / 'oracle.o'], out / ('oracle' + '.log.gz'))
    run_logged(['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), '-I' + str(ROOT / 'kernel/tools/lib'), here / 'named_alias_driver.cpp', work / 'oracle.o', libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'driver'], out / ('driver' + '.log.gz'))
    guest(work / 'guest', out, args.image.resolve(), {'driver': work / 'driver', 'program.o': work / 'program.o'},
          '/driver /program.o /output > /output/results.csv 2> /output/stderr\necho $? >/output/rc\n',
          'named-alias', memory_mib=1024, timeout_seconds=180)
    raw = out / 'named-alias'
    assert gzip.decompress((raw / 'rc.gz').read_bytes()).strip() == b'0'
    rows = list(csv.DictReader(io.StringIO(gzip.decompress((raw / 'results.csv.gz').read_bytes()).decode())))
    assert len(rows) == 1 and rows[0]['comparisons'] == '4096' and rows[0]['errors'] == '0' and rows[0]['tier'] == 'ordinary'
    log = gzip.decompress((raw / 'alias.verifier.gz').read_bytes()).decode()
    assert 'verifier bug' not in log and log.count('Validating alias_step()') == 1
    assert "('alias_step') is safe for any args that match its prototype" in log
