"""Exercise stopped code/data publication with a BTF-generated fixture migration.

The optional journal mode publishes a closed static fixture through the native
entry journal. Production kernel object and layout-user discovery is not
established by these controls.
"""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

from runtime.link.pipeline import ROOT, guest
from runtime.native.native_build import compiler_command


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'base', 'headers', 'image', 'native-image', 'pahole',
                 'exports', 'work', 'out', 'csv']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--journal', action='store_true',
                        help='Publish through the native entry journal with a module source')
    parser.add_argument('--exact-btf-base', action='store_true',
                        help='Keep full split BTF IDs for the test image instead of distilling base types')
    parser.add_argument('--libbpf', type=Path)
    parser.add_argument('--sdk', type=Path)
    args = parser.parse_args(arguments)
    if args.journal and (not args.libbpf or not args.sdk):
        parser.error('--journal requires --libbpf and --sdk')
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run(label, command, cwd=None):
        command = list(map(str, command))
        result = subprocess.run(command, cwd=cwd or ROOT, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, cwd=str(cwd or ROOT), rc=result.returncode)).encode()+
            b'\n'+result.stdout+result.stderr))
        print(label, result.returncode, flush=True)
        if result.returncode:
            raise RuntimeError(label+': '+result.stderr.decode(errors='replace')[-2500:])
        return result.stdout

    module = work/'module'
    module.mkdir(exist_ok=True)
    # Keep Kbuild preparation away from the frozen build shared by other
    # lanes. Only this lane's small generated-header/host-tool copy is mutable.
    build = work/'kernel-build'
    build.mkdir(exist_ok=True)
    for directory in ['include', 'scripts', 'arch/x86/include/generated', 'tools/objtool',
                      'tools/bpf/resolve_btfids']:
        source = args.base.resolve()/directory
        if source.is_dir():
            shutil.copytree(source, build/directory, dirs_exist_ok=True)
    for name in ['.config', 'Module.symvers', 'vmlinux.symvers', 'modules.builtin',
                 'modules.builtin.modinfo', 'modules.order', '.version']:
        source = args.base.resolve()/name
        if source.is_file():
            shutil.copy2(source, build/name)
    target = build/'vmlinux'
    if not target.exists():
        target.symlink_to(args.exports.resolve().parent/'vmlinux')
    fixtures = ROOT/'tests/layout-transaction'
    for destination, source in [('old.c', 'versions.c'), ('new.c', 'versions.c'),
                                ('driver.c', 'driver.c'), ('oracle.c', 'oracle.c'), ('journal.h', 'journal.h')]:
        shutil.copyfile(fixtures/source, module/destination)
    required = ['smp_text_poke_quiescent_transaction', 'ebpfos_code_stopped_ranges']
    if args.journal:
        required += ['ebpfos_function_entries_open_epoch', 'ebpfos_function_entries_epoch']
    exports = [line for line in args.exports.read_text().splitlines()
               if len(line.split()) > 1 and line.split()[1] in
               required]
    if len(exports) != len(required):
        raise ValueError('the built kernel must export the actual L1 operations')
    (module/'l1.symvers').write_text('\n'.join(exports)+'\n')
    makefile = (
        'obj-m += epoch_transaction.o epoch_oracle.o\n'
        'epoch_transaction-y := driver.o old.o new.o forward.o reverse.o\n'
        'epoch_oracle-y := oracle.o old.o\n'
        'ccflags-y += -fno-lto -I'+str(args.headers.resolve()/'kernel/ebpfos')+
        ' -include linux/cache.h -include '+str(args.headers.resolve()/'arch/x86/include/asm/text-patching.h')+'\n'
        'CFLAGS_old.o += -DEPOCH_READ=epoch_read_old -DEPOCH_WRITE=epoch_write_old\n'
        'CFLAGS_new.o += -DEPOCH_NEW -DEPOCH_READ=epoch_read_new -DEPOCH_WRITE=epoch_write_new\n')
    if args.journal:
        makefile += 'CFLAGS_driver.o += -DEPOCH_JOURNAL\n'
    (module/'Makefile').write_text(makefile)
    make = ['make', '-s', '-C', args.source.resolve(), 'O='+str(build),
            'LLVM=-18', 'PAHOLE='+str(args.pahole.resolve()), 'M='+str(module),
            'KBUILD_EXTRA_SYMBOLS='+str(module/'l1.symvers')]
    run('version-objects', [*make, 'old.o', 'new.o'])
    sizes = {}
    for generation in ['old', 'new']:
        rows = run('sizes-'+generation, ['llvm-nm-18', '-S', module/(generation+'.o')]).decode()
        for line in rows.splitlines():
            fields = line.split()
            if len(fields) == 4 and fields[3] in ['epoch_read_'+generation, 'epoch_write_'+generation]:
                sizes[fields[3]] = int(fields[1], 16)
        schema = work/('schema-'+generation+'.o')
        shutil.copyfile(module/(generation+'.o'), schema)
        run('schema-'+generation, [args.pahole.resolve(), '-J', '-j1', schema])
    expected = {f'epoch_{operation}_{generation}' for operation in ['read', 'write']
                for generation in ['old', 'new']}
    if set(sizes) != expected or not all(sizes.values()):
        raise ValueError('missing actual ELF extents for fixture versions')
    (out/'function-sizes.json').write_text(json.dumps(sizes, indent=2)+'\n')
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    compiler = work/'version-pass'
    run('migration-compiler', ['clang++-18', '-O1', *flags, '-std=c++17', '-fexceptions',
        '-I'+str(args.source.resolve()/'tools/lib'), ROOT/'tools/ownership/btf_model.cpp',
        ROOT/'tools/componentizer/migrate/version_pass.cpp', '-l:libbpf.so.1', '-lelf', '-lz', '-o', compiler])
    run('generate-migration', [compiler, '--old-btf', work/'schema-old.o', '--old-type', 'epoch_record',
        '--new-btf', work/'schema-new.o', '--new-type', 'epoch_record', '--elf', work/'schema-old.o',
        '--out', work/'migration.h', '--llvm-out', work/'forward.bc',
        '--reverse-llvm-out', work/'reverse.bc'])
    command = compiler_command(module/'.old.o.cmd')
    for direction in ['forward', 'reverse']:
        run('migration-'+direction, [*command, '-Wno-unused-command-line-argument',
            '-x', 'ir', '-c', work/(direction+'.bc'),
            '-o', module/(direction+'.o')], build)
    for name, size in sizes.items():
        operation, generation = name.removeprefix('epoch_').split('_')
        macro = 'EPOCH_'+generation.upper()+'_'+operation.upper()+'_SIZE'
        makefile += 'CFLAGS_driver.o += -D'+macro+'='+str(size)+'\n'
    (module/'Makefile').write_text(makefile)
    run('modules', [*make, 'modules'])
    native_module = module/'epoch_oracle.ko'
    if args.exact_btf_base:
        # Keep the separate native oracle's relocatable distilled BTF. The
        # test module instead retains its exact current kernel's base IDs.
        native_module = work/'epoch_oracle-native.ko'
        shutil.copyfile(module/'epoch_oracle.ko', native_module)
        original = work/'epoch_transaction-distilled.ko'
        shutil.copyfile(module/'epoch_transaction.ko', original)
        (module/'epoch_transaction.ko').unlink()
        configuration = (build/'include/config/auto.conf').read_text().splitlines()
        flags = '--fatal_warnings' if 'CONFIG_WERROR=y' in configuration else ''
        run('exact-base-module', [*make, 'RESOLVE_BTFIDS_FLAGS='+flags, 'modules'])
        checker = work/'native-type-witnesses'
        run('metadata-checker', ['clang++-18', '-O1', *shlex.split(subprocess.check_output(
            ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True)),
            '-std=c++17', '-fexceptions', ROOT/'tools/componentizer/native_set/native_type_witnesses.cpp',
            '-o', checker])
        run('metadata-machine-check', [checker, '--check-machine', original,
            module/'epoch_transaction.ko', out/'metadata-machine-check.json'])
        assert json.loads((out/'metadata-machine-check.json').read_text())['additional_allocated_bytes'] == 0
    replay = out/'replay'
    replay.mkdir(exist_ok=True)
    for source in [module/'epoch_transaction.ko', native_module,
                   work/'schema-old.o', work/'schema-new.o', work/'forward.bc', work/'reverse.bc']:
        with source.open('rb') as original, gzip.open(replay/(source.name+'.gz'), 'wb') as target:
            shutil.copyfileobj(original, target)
    files = {'test.ko': module/'epoch_transaction.ko'}
    if args.journal:
        from runtime.link.sdk import sdk_includes
        includes = sdk_includes(args.sdk.resolve(), work, run)
        run('controller', ['cc', '-static', '-O2', '-Wall', '-Wextra', *includes,
            ROOT/'runtime/link/host/layout_journal.c', args.libbpf.resolve(),
            '-lelf', '-lz', '-lzstd', '-o', work/'epoch-controller'])
        files['epoch-controller'] = work/'epoch-controller'
        run('policy', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2',
            *includes, '-I/usr/include/x86_64-linux-gnu', '-c',
            fixtures/'journal.bpf.c', '-o', work/'policy.o'])
        files['policy.o'] = work/'policy.o'
    execution = Path(tempfile.mkdtemp(prefix='guest-', dir=work))
    script = ('/bin/busybox insmod /test.ko > /output/module.stdout 2> /output/module.stderr\n'
              'echo $? > /output/module.rc\n'
              '/bin/busybox dmesg > /output/kernel.log\n')
    test_script = script
    if args.journal:
        test_script = script.replace('/bin/busybox dmesg',
            '/epoch-controller /policy.o > /output/controller.stdout 2> /output/controller.stderr\n'
            'echo $? > /output/controller.rc\n/bin/busybox dmesg')
    guest(execution/'test', out, args.image.resolve(), files,
          test_script, 'test', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    guest(execution/'native', out, args.native_image.resolve(), {'test.ko': native_module},
          script, 'native', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    report(out, args.csv, journal=args.journal)


def report(out, destination, *, journal=False):
    def unpack(run, name):
        return gzip.decompress((out/run/(name+'.gz')).read_bytes()).decode()
    for run in ['test', 'native']:
        assert unpack(run, 'module.rc').strip() == '0'
    if journal:
        assert unpack('test', 'controller.rc').strip() == '0'
        policy = list(csv.reader(unpack('test', 'controller.stdout').splitlines()))
        assert len(policy) == 5 and all(row[0] == 'journal-policy' and row[2] == row[3] for row in policy)
    checks = [line.split('layout-transaction,', 1)[1].split(',')
              for line in unpack('test', 'kernel.log').splitlines() if 'layout-transaction,' in line]
    assert checks and all(row[1] == row[2] for row in checks)
    observed = {stage: [] for stage in ['initial', 'progress']}
    for line in unpack('native', 'kernel.log').splitlines():
        if 'layout-oracle,' in line:
            stage, index, value = line.split('layout-oracle,', 1)[1].split(',')
            observed[stage].append((int(index), int(value)))
    assert all(len(values) == 8 for values in observed.values())
    for label, stage in [('old-value-after-undo', 'initial'), ('new-value', 'initial'),
                         ('retained-progress', 'progress'),
                         *([('after-active-close', 'progress')] if journal else [])]:
        actual = [int(row[1]) for row in checks if row[0] == label]
        assert actual == [value for index, value in sorted(observed[stage])]
    rows = [['control_assertions', len(checks), 'checks'], ['migrated_fixture_objects', 8, 'objects'],
            ['code_entry_bindings', 2, 'entries'], ['separate_native_observations', 16, 'returns'],
            ['complete_kernel_layout_epochs', 0, 'epochs'],
            ['journal_fixture_layout_epochs', 3 if journal else 0, 'epochs']]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['metric', 'value', 'unit'])
        writer.writerows(rows)
    print(json.dumps(dict(checks=len(checks), fixture_objects=8, complete_kernel_epochs=0)))


if __name__ == '__main__':
    main()
