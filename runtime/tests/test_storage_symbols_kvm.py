"""Original kernel storage through runtime binding and AOT object linking."""
from functools import partial
from tools.common import run_logged as run_labeled
from tools import toolchain
import csv
import gzip
import io
import os
from pathlib import Path

import pytest
from tests.toolchain import ROOT, WORK, libbpf
from tools.aot.elf import ELF
from tools.aot.frames import frames
from tools.aot.jit import finish
from tools.aot.replace import REGENERATED, replace_functions
from tools.kvm_guest import guest


@pytest.mark.guest
def test_storage_symbols(guest_arguments):
    import argparse
    parser = argparse.ArgumentParser()
    for name in ['work', 'out', 'image', 'kernel-source', 'kernel-build', 'codegen']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--storage-plugin', type=Path,
                        help='prepared shared storage pass; otherwise build the current source')
    args = parser.parse_args(guest_arguments)
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    here = Path(__file__).resolve().parent
    commands = []

    run = partial(run_labeled, commands=commands, record=out / 'commands.json', newline='\n')

    native = work/'native'
    native.mkdir(exist_ok=True)
    for name in ['storage_symbols_fixture.c', 'storage_symbols_body.h']:
        (native/name).write_bytes((here/name).read_bytes())
    native_producer = toolchain.path('test-aot-function_sections-plugin')
    (native/'Makefile').write_text('obj-m := storage_symbols_fixture.o\n'
        'ccflags-y += -ffunction-sections -fdata-sections -fpass-plugin='+str(native_producer)+'\n'
        'CFLAGS_REMOVE_storage_symbols_fixture.o += -pg -mfentry\n')
    make = ['make', '-s', '-C', args.kernel_source.resolve(),
            'O='+str(args.kernel_build.resolve()), 'LLVM=-18', 'M='+str(native)]
    run([*make, 'CONFIG_DEBUG_INFO_BTF_MODULES=', '-j2', 'modules'], out / ('native-module' + '.log.gz'), label='native-module').stdout
    original = (native/'storage_symbols_fixture.o').read_bytes()
    # Recover static linkage directly from this translation unit's native
    # object. Its section offsets are not final runtime addresses.
    run(['clang-18', '-O1', '-g', '-target', 'bpf', '-emit-llvm', '-c', '-x', 'c', native / 'storage_symbols_fixture.c', '-o', work / 'source.bc'], out / ('source' + '.log.gz'), label='source').stdout
    # Retained type IDs can outlive the allocation coordinates they described.
    # Refresh those optional descriptions through the production completer;
    # unavailable coordinates must still reach ordinary symbol compilation.
    run(['llc-18', '-march=bpf', '-filetype=obj', work / 'source.bc', '-o', work / 'storage-types.o'], out / ('storage-type-object' + '.log.gz'), label='storage-type-object').stdout
    run(['llvm-objcopy-18', '--dump-section=.BTF=' + str(work / 'storage-types.btf'), work / 'storage-types.o'], out / ('storage-type-data' + '.log.gz'), label='storage-type-data').stdout
    storage_prepare = toolchain.path('test-native_set-prepare_global_vars')
    run([storage_prepare, native / 'storage_symbols_fixture.o', work / 'storage-types.btf', '--typed-storage'], out / ('prepare-storage-types' + '.log.gz'), label='prepare-storage-types').stdout
    completer = toolchain.path('test-native_set-append_static_vars')
    run([completer, native / 'storage_symbols_fixture.o', work / 'storage-types.btf', work / 'retained-types.btf', '--retained-storage'], out / ('retained-storage' + '.log.gz'), label='retained-storage').stdout
    run(['llvm-objcopy-18', '--add-section=.BTF=' + str(work / 'retained-types.btf'), native / 'storage_symbols_fixture.o', work / 'storage-image.o'], out / ('retained-storage-image' + '.log.gz'), label='retained-storage-image').stdout
    source_ir = run(['llvm-dis-18', work / 'source.bc', '-o', '-'], out / ('source-ir' + '.log.gz'), label='source-ir').stdout.decode()
    first, second = '@storage_file.llvm.741', '@storage_read.cache.llvm.742'
    assert first in source_ir and second in source_ir
    source_ir = source_ir.replace(first, '@temporary.static.name')
    source_ir = source_ir.replace(second, first).replace('@temporary.static.name', second)
    (work/'source.ll').write_text(source_ir)
    plugin = args.storage_plugin.resolve() if args.storage_plugin else toolchain.path('test-native_set-kernel_global_storage_pass-plugin')
    run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-native-kernel-globals,verify', work / 'source.ll', '-o', work / 'bound.bc'], out / ('storage' + '.log.gz'), env={**os.environ, 'EBPFOS_NATIVE_IMAGE': str(work / 'storage-image.o')}, label='storage').stdout
    include = ['-I/usr/include/x86_64-linux-gnu', '-I'+str(ROOT/'kernel/tools/lib'),
               '-I'+str(ROOT/'kernel/include/uapi')]
    run(['clang-18', '-O2', '-g', '-target', 'bpf', *include, '-emit-llvm', '-c', here / 'storage_symbols_program.c', '-o', work / 'entry.bc'], out / ('entry' + '.log.gz'), label='entry').stdout
    run(['llvm-link-18', work / 'bound.bc', work / 'entry.bc', '-o', work / 'program.bc'], out / ('link-ir' + '.log.gz'), label='link-ir').stdout
    run([args.codegen.resolve(), '-stack-size-section', work / 'program.bc', '-o', work / 'program.o'], out / ('codegen' + '.log.gz'), label='codegen').stdout
    (work/'frames.tsv').write_text(''.join(f'{name}\t{size}\n' for name,size in frames(work/'program.o').items()))
    addresses = [('address', 'storage_global', 'native'),
                 ('kernel-address', 'calc_load_update', 'kallsyms')]
    address_files, address_commands = {}, []
    for label, symbol, oracle in addresses:
        run(['clang-18', '-O2', '-g', '-target', 'bpf', *include, '-emit-llvm', '-c', '-DSTORAGE_ADDRESS_SYMBOL=' + symbol, here / 'storage_symbols_address.c', '-o', work / (label + '.bc')], out / (label + '-source' + '.log.gz'), label=label + '-source').stdout
        run([args.codegen.resolve(), '-stack-size-section', work / (label + '.bc'), '-o', work / (label + '.o')], out / (label + '-codegen' + '.log.gz'), label=label + '-codegen').stdout
        (work/(label+'-frames.tsv')).write_text(''.join(f'{name}\t{size}\n' for name,size in frames(work/(label+'.o')).items()))
        for name in [label+'.o', label+'-frames.tsv']:
            address_files[name] = work/name
        expected = '' if oracle == 'native' else (
            'EBPFOS_STORAGE_EXPECTED_ADDRESS=$(/bin/busybox awk \'$3=="'+symbol+'" {print $1}\' /proc/kallsyms) ')
        address_commands.append('mkdir /output/'+label+'\n'+expected+
            '/check /'+label+'.o /'+label+'-frames.tsv /output/'+label+' address > /output/'+label+'.stdout 2> /output/'+label+'.stderr\n')
    run(['clang++-18', '-O2', '-static', '-I' + str(WORK / 'uapi'), *include, toolchain.path('guest-runtime-tests-storage_symbols_check.o'), libbpf(), '-lelf', '-lz', '-lzstd', '-o', work / 'check'], out / ('driver' + '.log.gz'), label='driver').stdout
    base_files = {'check':work/'check', 'storage_symbols_fixture.ko':native/'storage_symbols_fixture.ko'}
    # Each module lives in a separate guest. Guest shutdown also releases it
    # on minimal configurations that do not support module unloading.
    guest(work/'guest-native', out, args.image.resolve(),
          {**base_files, 'program.o':work/'program.o', 'frames.tsv':work/'frames.tsv', **address_files},
          'set -e\ninsmod /storage_symbols_fixture.ko\n'
          '/check native > /output/native.stdout 2> /output/native.stderr\n'
          '/check /program.o /frames.tsv /output export > /output/runtime.stdout 2> /output/runtime.stderr\n'+
          ''.join(address_commands),
          'native-runtime', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    raw = out/'native-runtime'
    read = lambda path: gzip.decompress(path.read_bytes())
    assert read(raw/'launch.rc.gz').strip() == b'0'
    assert read(raw/'native.stdout.gz') == read(raw/'runtime.stdout.gz')
    assert b'invalid mem access' in read(raw/'verifier.log.gz')
    for label, symbol, _ in addresses:
        assert read(raw/'native.stdout.gz') == read(raw/(label+'.stdout.gz'))
        address_rows = list(csv.DictReader(io.StringIO(read(raw/(label+'/objects.csv.gz')).decode())))
        assert all(r['error'] == '0' and r['tier'] == '0' for r in address_rows)
        address_export = ELF(read(raw/(label+'/'+address_rows[0]['file']+'.gz')))
        assert any(address_export.symbol_name(s) == symbol and s[3] == 0
                   for s in address_export.symbols)
    objects = list(csv.DictReader(io.StringIO(read(raw/'objects.csv.gz').decode())))
    row = next(r for r in objects if r['function'] == 'storage_read')
    assert row['error'] == '0' and row['tier'] == '1'
    source = work/'export.o'
    source.write_bytes(read(raw/(row['file']+'.gz')))
    replacement = work/'storage_read.o'
    finish(source, replacement, [])
    _command = run(['ld.lld-18', '-static', '-e', 'storage_read', replacement, '-o', work / 'missing-storage'], out / ('missing-native-storage' + '.log.gz'), check=False, label='missing-native-storage')
    assert _command.returncode != 0
    assert b'undefined symbol: storage_global' in gzip.decompress((out/'missing-native-storage.log.gz').read_bytes())
    imported = ELF(replacement)
    names = {imported.symbol_name(symbol) for symbol in imported.symbols if symbol[3] == 0}
    assert {"storage_global", "storage_file.llvm.741", "storage_section",
            "storage_read.cache.llvm.742", "storage_cpu", "storage_pool", ".str"} <= names
    # The whole-image AOT path merges before final objtool. Recreate that
    # same input boundary for a module compiled by ordinary Kbuild.
    (work/'original.o').write_bytes(original)
    rebuilt = {'.orc_unwind', '.orc_unwind_ip', *REGENERATED}
    run(['llvm-objcopy-18', *['--remove-section=' + name for section in sorted(rebuilt) for name in [section, '.rela' + section]], work / 'original.o', work / 'link-input.o'], out / ('discard-stale-objtool' + '.log.gz'), label='discard-stale-objtool').stdout
    image = ELF(work/'link-input.o')
    replace_functions(image, {'storage_read':replacement})
    image.write(native/'storage_symbols_fixture.o')
    run([args.kernel_build.resolve() / 'tools/objtool/objtool', '--hacks=jump_label', '--hacks=noinstr', '--ibt', '--mcount', '--mnop', '--orc', '--static-call', '--uaccess', '--link', '--module', native / 'storage_symbols_fixture.o'], out / ('aot-objtool' + '.log.gz'), label='aot-objtool').stdout
    # Move original data in the final link, so a baked-in address cannot
    # accidentally pass because both boots reused one module placement.
    (work/'padding.S').write_text('.section .data,"aw",@progbits\n.zero 4096\n')
    run(['clang-18', '-c', work / 'padding.S', '-o', work / 'padding.o'], out / ('data-padding' + '.log.gz'), label='data-padding').stdout
    # Reuse Kbuild's generated module metadata and the ordinary ELF linker.
    # Rebuilding the C object here would silently restore the native body.
    run(['ld.lld-18', '-r', '-m', 'elf_x86_64', '-T', args.kernel_build.resolve() / 'scripts/module.lds', work / 'padding.o', native / 'storage_symbols_fixture.o', native / 'storage_symbols_fixture.mod.o', native / '.module-common.o', '-o', work / 'storage_symbols_fixture.ko'], out / ('aot-module' + '.log.gz'), label='aot-module').stdout
    old_module, new_module = ELF(native/'storage_symbols_fixture.ko'), ELF(work/'storage_symbols_fixture.ko')
    def storage_offset(module):
        return next(s[4] for s in module.symbols if module.symbol_name(s) == 'storage_global')
    assert storage_offset(new_module) >= storage_offset(old_module)+4096
    guest(work/'guest-aot', out, args.image.resolve(),
          {'check':work/'check', 'storage_symbols_fixture.ko':work/'storage_symbols_fixture.ko'},
          'set -e\ninsmod /storage_symbols_fixture.ko\n/check aot > /output/aot.stdout 2> /output/aot.stderr\n',
          'aot', memory_mib=1024, timeout_seconds=180, retire_staging=True)
    assert read(out/'aot/launch.rc.gz').strip() == b'0'
    assert read(out/'aot/aot.stdout.gz') == read(raw/'native.stdout.gz')
