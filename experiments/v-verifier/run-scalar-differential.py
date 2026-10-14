#!/usr/bin/env python3
"""Compare an original Linux scalar leaf with its WK unit in separate KVM boots."""
import argparse
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('canonical', 'plugin', 'image', 'build', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--bpf-unit', type=Path)
    parser.add_argument('--driver', type=Path,
                        help='prebuilt LLVM diagnostic driver with the scalar request ABI')
    parser.add_argument('--native-image', type=Path,
                        help='separate native oracle image; defaults to --image')
    parser.add_argument('--memory-input', action='store_true',
                        help='own source-sized objects for constant-offset integer and pointer-field reads')
    parser.add_argument('--control-source', type=Path)
    parser.add_argument('--bpf-control-bitcode', type=Path,
                        help='compiled generic control with separately recovered unit types; native uses --control-source')
    parser.add_argument('--native-control-bitcode', type=Path,
                        help='native control linked with unchanged source bodies, paired with --control-source')
    parser.add_argument('--packet-plugin', type=Path)
    parser.add_argument('--abi-plugin', type=Path)
    parser.add_argument('--callsite-plugin', type=Path)
    parser.add_argument('--export-test-helper', action='store_true',
                        help='export the selected private C control body for independent verification')
    parser.add_argument('--null-pointer-is-valid', action='store_true',
                        help='compile C controls with Linux null-pointer semantics')
    parser.add_argument('--varargs-plugin', type=Path,
                        help='compile a C control with its native ABI, then lower SysV varargs')
    parser.add_argument('--promote-private-arguments', action='store_true',
                        help='apply ordinary LLVM dead-argument elimination and argument promotion')
    parser.add_argument('--type-plugin', type=Path)
    parser.add_argument('--recover-source-types', action='store_true',
                        help='run full matching-image BTF recovery with --type-plugin')
    parser.add_argument('--table-plugin', type=Path)
    parser.add_argument('--wide-integer-plugin', type=Path)
    parser.add_argument('--instruction-plugin', type=Path)
    parser.add_argument('--operation-plugin', type=Path)
    parser.add_argument('--observation-start', type=int)
    parser.add_argument('--observation-selector', action='store_true', help='request word zero selects a five-field writer observation window')
    parser.add_argument('--writer-input-word', type=int, help='diagnostic first memory field input word (modulo five)')
    parser.add_argument('--writer-shared-inputs', action='store_true',
                        help='same diagnostic input columns in separate memory argument objects')
    parser.add_argument('--writer-address-input-mask', type=int,
                        help='diagnostic domain mask for opaque address-slot inputs')
    parser.add_argument('--writer-view', type=Path, help='derived IR observation schema; original native body is unchanged')
    parser.add_argument('--scalar-input-limit', type=int,
                        help='writer diagnostic: select scalar inputs in 1..N on both sides')
    parser.add_argument('--instruction-effects', action='store_true')
    parser.add_argument('--percpu-scalar-storage', action='store_true',
                        help='diagnostic private scalar CPU templates / compiled instance arrays')
    parser.add_argument('--native-scalar-global-input', action='append', default=[],
                        help='diagnostic native configuration: global=raw-byte-file')
    parser.add_argument('--pin-cpu', type=int,
                        help='same guest CPU for CPU-dependent instruction effects')
    parser.add_argument('--fence-plugin', type=Path,
                        help='lower system SC fences before recovering BPF argument types')
    parser.add_argument('--entry', required=True)
    parser.add_argument('--verifier-entry', help='emitted BTF name when source debug names were renamed')
    parser.add_argument('--cases', type=int, default=4096)
    parser.add_argument('--verifier-log-mib', type=int, choices=(32, 64, 128), default=32,
                        help='retain larger verbose diagnostic logs; verifier budgets are unchanged')
    parser.add_argument('--first-min', type=int, default=1)
    parser.add_argument('--first-max', type=int, default=64)
    parser.add_argument('--input-seed-stride', type=int, default=1,
                        help='sample both scalar-input axes without enumerating their whole product')
    parser.add_argument('--scalar-argument-mask', action='append', default=[],
                        help='same diagnostic scalar argument=index mask domain in both arms (index=mask)')
    parser.add_argument('--scalar-global-word', action='append', default=[],
                        help='same mutable scalar state input in both arms (global=input-word-index)')
    parser.add_argument('--linker-map', type=Path,
                        help='source linker map for exact data aliases in the native oracle')
    a = parser.parse_args()
    if not 0 < a.input_seed_stride < 1 << 64:
        parser.error('--input-seed-stride must fit a positive uint64')
    for name in ('canonical', 'bpf_unit', 'plugin', 'image', 'build', 'out', 'control_source', 'bpf_control_bitcode', 'native_control_bitcode', 'packet_plugin', 'type_plugin', 'table_plugin', 'varargs_plugin', 'abi_plugin', 'callsite_plugin', 'wide_integer_plugin', 'instruction_plugin', 'operation_plugin'):
        if getattr(a, name) is not None:
            setattr(a, name, getattr(a, name).resolve())
    if bool(a.bpf_unit) == bool(a.control_source):
        parser.error('provide either a WK unit or a generic C ABI control')
    if a.memory_input and not a.bpf_unit:
        parser.error('--memory-input requires an original source unit')
    if a.scalar_argument_mask and not a.bpf_unit:
        parser.error('--scalar-argument-mask requires an original source unit')
    if a.scalar_global_word and not a.bpf_unit:
        parser.error('--scalar-global-word requires an original source unit')
    if a.linker_map and not a.bpf_unit:
        parser.error('--linker-map requires an original source unit')
    if a.native_scalar_global_input and (not a.memory_input or not a.instruction_effects):
        parser.error('--native-scalar-global-input requires --memory-input and --instruction-effects')
    if a.percpu_scalar_storage and (not a.memory_input or not a.instruction_effects):
        parser.error('--percpu-scalar-storage requires --memory-input and --instruction-effects')
    if a.bpf_control_bitcode and not a.control_source:
        parser.error('--bpf-control-bitcode requires --control-source')
    if a.scalar_input_limit is not None and (not a.memory_input or
            not 0 < a.scalar_input_limit < 1 << 64):
        parser.error('--scalar-input-limit requires --memory-input and 0 < N < 2**64')
    if a.recover_source_types and not a.type_plugin:
        parser.error('--recover-source-types requires --type-plugin')
    if a.varargs_plugin and not a.control_source:
        parser.error('--varargs-plugin requires a native-ABI C control')
    if (a.export_test_helper or a.null_pointer_is_valid) and not a.control_source:
        parser.error('control export/null-pointer options require --control-source')
    if a.native_control_bitcode and not a.control_source:
        parser.error('--native-control-bitcode requires --control-source')
    a.build.mkdir(parents=True, exist_ok=True)
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def command(label, argv, env=None):
        argv = list(map(str, argv))
        row = {'label': label, 'argv': argv}
        commands.append(row)
        with (a.out / (label + '.log')).open('w') as log:
            row['returncode'] = subprocess.run(argv, cwd=ROOT, stdout=log,
                                              stderr=subprocess.STDOUT, env=env).returncode
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if row['returncode']:
            raise RuntimeError(label + ' failed; see raw log')

    def flags(*parts):
        return subprocess.check_output(['llvm-config-18', *parts], text=True).split()

    if a.control_source:
        semantics = ['-fno-delete-null-pointer-checks'] if a.null_pointer_is_valid else []
        if a.native_control_bitcode:
            shutil.copy2(a.native_control_bitcode, a.build / 'native.bc')
            command('native-source', ['opt-18', '-passes=verify', a.build / 'native.bc', '-disable-output'])
        else:
            command('native-source', ['clang-18', *semantics, '-O2', '-g', '-emit-llvm', '-c',
                a.control_source, '-o', a.build / 'native.bc'])
        if a.bpf_control_bitcode:
            shutil.copy2(a.bpf_control_bitcode, a.build / 'bpf.bc')
            command('bpf-source', ['opt-18', '-passes=verify', a.build / 'bpf.bc', '-disable-output'])
        else:
            target = [] if a.varargs_plugin else ['-target', 'bpf']
            command('bpf-source', ['clang-18', *target, *semantics, '-O2', '-g', '-emit-llvm',
                '-c', a.control_source, '-o', a.build / 'bpf.bc'])
    else:
        if a.driver:
            shutil.copy2(a.driver, a.build / 'driver')
        else:
            command('build-driver', ['clang++-18', *flags('--cxxflags'), '-O2',
                ROOT / 'tools/componentizer/whole_kernel/scalar_test_driver.cpp',
                *flags('--ldflags', '--system-libs', '--libs', 'core', 'irreader',
                       'bitwriter', 'transformutils'), '-o', a.build / 'driver'])
        # Read canonical IR in place. Only a derived WK unit is decompressed here.
        source = a.build / 'bpf-source.bc'
        source.write_bytes(gzip.decompress(a.bpf_unit.read_bytes()))
        memory_options = ['--memory-input'] if a.memory_input else []
        memory_options += ['--scalar-argument-mask=' + value for value in a.scalar_argument_mask]
        memory_options += ['--scalar-global-word=' + value for value in a.scalar_global_word]
        if a.writer_view:
            memory_options += ['--view-input',str(a.writer_view.resolve())]
        if a.observation_selector:
            memory_options += ['--observation-selector']
        if a.writer_input_word is not None:
            memory_options += ['--writer-input-word', str(a.writer_input_word)]
        if a.writer_shared_inputs:
            memory_options += ['--writer-shared-inputs']
        if a.writer_address_input_mask is not None:
            memory_options += ['--writer-address-input-mask', str(a.writer_address_input_mask)]
        if a.observation_start is not None:
            memory_options += ['--observation-start',str(a.observation_start)]
        if a.scalar_input_limit is not None:
            memory_options += ['--scalar-input-limit',str(a.scalar_input_limit)]
        if a.instruction_effects:
            memory_options += ['--instruction-effects']
        if a.percpu_scalar_storage:
            memory_options += ['--percpu-scalar-storage']
        native_inputs = ['--scalar-global-input='+value for value in a.native_scalar_global_input]
        if a.linker_map:
            native_inputs += ['--linker-map', str(a.linker_map.resolve())]
        command('native-source', [a.build / 'driver', '--native', *memory_options, *native_inputs, '--input',
            a.canonical / 'linked-ir.bc', '--entry', a.entry, '--out', a.build / 'native.bc'])
        command('bpf-source', [a.build / 'driver', *memory_options, '--input', source, '--entry', a.entry,
            '--out', a.build / 'bpf.bc'])
    current = a.build / 'bpf.bc'
    if a.instruction_plugin:
        plugins=['-load-pass-plugin',a.instruction_plugin]
        if a.operation_plugin:plugins += ['-load-pass-plugin',a.operation_plugin]
        command('bpf-instructions',['opt-18',*plugins,
            '-passes=ebpfos-koperation-bindings,p-x86-lower,verify',current,'-o',a.build/'instructions.bc'])
        current=a.build/'instructions.bc'
    if a.callsite_plugin:
        command('bpf-callsite-contracts', ['opt-18', '-load-pass-plugin', a.callsite_plugin,
            '-passes=ebpfos-callsite-contracts,verify', current, '-o', a.build / 'contracts.bc'])
        current = a.build / 'contracts.bc'
    if a.export_test_helper:
        command('build-export-driver', ['clang++-18', *flags('--cxxflags'), '-O2',
            ROOT / 'tools/componentizer/whole_kernel/scalar_test_driver.cpp',
            *flags('--ldflags', '--system-libs', '--libs', 'core', 'irreader',
                   'bitwriter', 'transformutils'), '-o', a.build / 'driver'])
        command('bpf-export-test-helper', [a.build / 'driver', '--export-only', '--input',
            current, '--entry', a.entry, '--out', a.build / 'export.bc'])
        current = a.build / 'export.bc'
    if a.varargs_plugin:
        command('bpf-native-varargs', ['opt-18', '-load-pass-plugin', a.varargs_plugin,
            '-passes=ebpfos-native-varargs,verify', current, '-o', a.build / 'varargs.bc'])
        # The production x86 lowering removes backend-only target attributes.
        # Use LLVM's forceattrs pass for this ABI-only diagnostic control.
        symbols = subprocess.check_output(['llvm-nm-18', '--defined-only', '--format=posix',
            a.build / 'varargs.bc'], text=True)
        remove = ['-force-remove-attribute=' + row.split()[0] + ':' + attr
            for row in symbols.splitlines() if len(row.split()) >= 2 and row.split()[1] in ('T', 't')
            for attr in ('target-cpu', 'target-features', 'tune-cpu')]
        command('bpf-native-varargs-target', ['opt-18', '-mtriple=bpf', *remove,
            '-passes=forceattrs,verify', a.build / 'varargs.bc', '-o', a.build / 'varargs-bpf.bc'])
        command('bpf-native-varargs-copies', ['opt-18', '-load-pass-plugin', a.varargs_plugin,
            '-passes=default<O2>,ebpfos-bpf-fences,verify', a.build / 'varargs-bpf.bc', '-o', a.build / 'varargs-copies.bc'])
        current = a.build / 'varargs-copies.bc'
    if a.promote_private_arguments:
        # Match the native-image IPA stage: BPF TTI does not promote i16.
        command('bpf-private-arguments', ['opt-18', '-mtriple=x86_64-unknown-linux-gnu',
            '-passes=deadargelim,cgscc(argpromotion),verify', current,
            '-o', a.build / 'promoted.bc'])
        command('bpf-private-arguments-target', ['opt-18', '-mtriple=bpf',
            '-passes=verify', a.build / 'promoted.bc', '-o', a.build / 'promoted-bpf.bc'])
        current = a.build / 'promoted-bpf.bc'
    if a.table_plugin:
        command('bpf-constant-tables', ['opt-18', '-mtriple=bpf', '-load-pass-plugin', a.table_plugin,
            '-passes=ebpfos-constant-table-loads,verify', current, '-o', a.build / 'tables.bc'])
        current = a.build / 'tables.bc'
    if a.wide_integer_plugin:
        command('bpf-wide-integers', ['opt-18', '-load-pass-plugin', a.wide_integer_plugin,
            '-passes=ebpfos-wide-integers,verify', current, '-o', a.build / 'wide-integers.bc'])
        current = a.build / 'wide-integers.bc'
    if a.fence_plugin:
        command('bpf-full-fences', ['opt-18', '-load-pass-plugin', a.fence_plugin,
            '-passes=ebpfos-bpf-fences,verify', current, '-o', a.build / 'fences.bc'])
        current = a.build / 'fences.bc'
    if a.type_plugin:
        type_pass = 'ebpfos-btf-types' if a.recover_source_types else 'ebpfos-btf-call-types'
        command('bpf-argument-types', ['opt-18', '-load-pass-plugin', a.type_plugin,
            '-passes=' + type_pass + ',verify', current, '-o', a.build / 'argument-types.bc'],
            env={**os.environ, 'EBPFOS_TYPE_BTF': str(a.canonical / 'vmlinux.btf')})
        current = a.build / 'argument-types.bc'
    if a.abi_plugin:
        command('bpf-register-abi', ['opt-18', '-mtriple=bpf', '-load-pass-plugin', a.abi_plugin,
            '-passes=ebpfos-abi-debug,verify', current, '-o', a.build / 'register-abi.bc'])
        current = a.build / 'register-abi.bc'
    if a.packet_plugin:
        command('bpf-scalar-packets', ['opt-18', '-load-pass-plugin', a.packet_plugin,
            '-passes=ebpfos-scalar-arg-packets,verify', current, '-o', a.build / 'packets.bc'])
        current = a.build / 'packets.bc'
    # WK can retire its temporary compiler after this command completes.
    # Record the actually selected plugin while it is still being consumed.
    plugin_sha256 = hashlib.sha256(a.plugin.read_bytes()).hexdigest()
    command('bpf-export-linkage', ['opt-18', '-mtriple=bpf', '-load-pass-plugin', a.plugin,
        '-passes=ebpfos-component-subprograms,verify', current,
        '-o', a.build / 'fixed.bc'])
    command('bpf-object', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        a.build / 'fixed.bc', '-o', a.build / 'program.o'])
    runner = HERE / 'scalar_differential_runner.c'
    command('native-runner', ['clang-18', '-O2', '-static', '-DNATIVE_ORACLE', runner,
        a.build / 'native.bc', '-o', a.build / 'native'])
    command('bpf-runner', ['clang-18', '-O2', '-static', runner,
        '-DV_VERIFIER_LOG_MIB=' + str(a.verifier_log_mib),
        '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
        a.canonical / 'libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd',
        '-o', a.build / 'bpf'])

    def guest(mode):
        fs = a.build / ('rootfs-' + mode)
        for directory in ('bin', 'dev', 'proc', 'sys'):
            (fs / directory).mkdir(parents=True, exist_ok=True)
        shutil.copy2('/bin/busybox', fs / 'bin/busybox')
        shutil.copy2(a.build / mode, fs / 'run')
        if mode == 'bpf':
            shutil.copy2(a.build / 'program.o', fs / 'program.o')
        (fs / 'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo V_CPUS=$(/bin/busybox nproc)
''' + shlex.join(([] if a.pin_cpu is None else ['/bin/busybox','taskset','-c',str(a.pin_cpu)]) +
                ['/run', str(a.cases), str(a.first_min), str(a.first_max),
                 (a.verifier_entry or a.entry) if mode == 'bpf' else a.entry,
                 str(a.input_seed_stride)]) + '\n' + '''status=$?
if [ -f /verifier.log ]; then
  echo VERIFIER_GZIP_BASE64_BEGIN
  /bin/busybox gzip -c /verifier.log | /bin/busybox base64
  echo VERIFIER_GZIP_BASE64_END
fi
echo V_SCALAR_RC=$status
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''')
        (fs / 'init').chmod(0o755)
        initrd = a.build / (mode + '-initramfs.gz')
        listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
        packed = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
            cwd=fs, input=listing, capture_output=True, check=True)
        initrd.write_bytes(gzip.compress(packed.stdout, compresslevel=1))
        argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host',
            '-smp', '4', '-m', '1024', '-kernel',
            (a.native_image or a.image) if mode == 'native' else a.image, '-initrd', initrd,
            '-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init',
            '-nographic', '-no-reboot']))
        row = {'label': mode + '-kvm', 'argv': argv}
        commands.append(row)
        path = a.out / (mode + '-kvm.log')
        complete = False
        with path.open('w') as log:
            process = GuestProcess(argv, timeout=180, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 180
            try:
                while process.poll() is None and time.monotonic() < deadline:
                    if 'V_SCALAR_RC=' in path.read_text():
                        complete = True
                        break
                    time.sleep(0.2)
            finally:
                process.shutdown()
        text = path.read_text()
        complete = 'V_SCALAR_RC=' in text
        row.update(returncode=process.returncode,
                   stopped_after_marker=complete and process.host_reclaimed,
                   host_reclaimed=process.host_reclaimed)
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if 'VERIFIER_GZIP_BASE64_BEGIN' in text:
            encoded = text.split('VERIFIER_GZIP_BASE64_BEGIN', 1)[1].split('VERIFIER_GZIP_BASE64_END', 1)[0]
            (a.out / 'stock-verifier.log').write_bytes(gzip.decompress(base64.b64decode(encoded)))
        if not complete or 'V_SCALAR_RC=0' not in text or 'V_CPUS=4' not in text:
            raise RuntimeError(mode + ' KVM did not complete; see raw serial')
        rows = [line.strip() for line in text.splitlines() if line.startswith('CASE ')]
        if len(rows) != a.cases:
            raise RuntimeError(mode + ' case count differs')
        return rows

    native, bpf = guest('native'), guest('bpf')
    differences = sum(left != right for left, right in zip(native, bpf))
    result = {'entry': a.entry, 'paired_cases': a.cases, 'differences': differences,
        'verifier_log_mib': a.verifier_log_mib,
        'writer_address_input_mask': a.writer_address_input_mask,
        'scalar_input_limit': a.scalar_input_limit,
        'scalar_argument_masks': a.scalar_argument_mask,
        'percpu_scalar_storage': a.percpu_scalar_storage,
        'observation_start': a.observation_start, 'observation_selector': a.observation_selector,
        'writer_view': str(a.writer_view) if a.writer_view else None, 'pinned_guest_cpu': a.pin_cpu,
        'verifier_entry': a.verifier_entry or a.entry,
        'distinct_results': sorted({line.split()[-1] for line in native}),
        'first_argument_range': [a.first_min, a.first_max], 'vcpus': 4,
        'input_seed_stride': a.input_seed_stride,
        'scalar_global_words': a.scalar_global_word,
        'linker_map': str(a.linker_map.resolve()) if a.linker_map else None,
        'linker_map_sha256': hashlib.sha256(a.linker_map.read_bytes()).hexdigest() if a.linker_map else None,
        'native_source': str(a.control_source or (a.canonical / 'linked-ir.bc')),
        'native_control_bitcode': str(a.native_control_bitcode) if a.native_control_bitcode else None,
        'native_scalar_global_inputs': [dict(global_name=value.split('=',1)[0],
            path=value.split('=',1)[1],
            sha256=hashlib.sha256(Path(value.split('=',1)[1]).read_bytes()).hexdigest())
            for value in a.native_scalar_global_input],
        'bpf_unit': str(a.bpf_unit) if a.bpf_unit else None,
        'bpf_control_bitcode': str(a.bpf_control_bitcode) if a.bpf_control_bitcode else None,
        'image': str(a.image), 'image_sha256': hashlib.sha256(a.image.read_bytes()).hexdigest(),
        'native_image': str(a.native_image or a.image),
        'native_image_sha256': hashlib.sha256((a.native_image or a.image).read_bytes()).hexdigest(),
        'compiler': subprocess.check_output(['llc-18', '--version'], text=True),
        'plugin_sha256': plugin_sha256}
    (a.out / 'comparison.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'entry': a.entry, 'paired_cases': a.cases, 'differences': differences,
                      'distinct_results': len(result['distinct_results'])}))
    if differences:
        raise RuntimeError('native/BPF results differ')


if __name__ == '__main__':
    main()
