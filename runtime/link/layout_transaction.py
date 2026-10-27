"""Exercise stopped code/data publication with a BTF-generated fixture migration.

This diagnoses the L1 transaction. It does not establish a whole-kernel object
population, all layout users, or integration with the native entry journal.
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
    args = parser.parse_args(arguments)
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
                                ('driver.c', 'driver.c'), ('oracle.c', 'oracle.c')]:
        shutil.copyfile(fixtures/source, module/destination)
    exports = [line for line in args.exports.read_text().splitlines()
               if len(line.split()) > 1 and line.split()[1] in
               ['smp_text_poke_quiescent_transaction', 'ebpfos_code_stopped_ranges']]
    if len(exports) != 2:
        raise ValueError('the built kernel must export both actual L1 operations')
    (module/'l1.symvers').write_text('\n'.join(exports)+'\n')
    makefile = (
        'obj-m += epoch_transaction.o epoch_oracle.o\n'
        'epoch_transaction-y := driver.o old.o new.o forward.o reverse.o\n'
        'epoch_oracle-y := oracle.o old.o\n'
        'ccflags-y += -fno-lto -I'+str(args.headers.resolve()/'kernel/ebpfos')+
        ' -include linux/cache.h -include '+str(args.headers.resolve()/'arch/x86/include/asm/text-patching.h')+'\n'
        'CFLAGS_old.o += -DEPOCH_READ=epoch_read_old -DEPOCH_WRITE=epoch_write_old\n'
        'CFLAGS_new.o += -DEPOCH_NEW -DEPOCH_READ=epoch_read_new -DEPOCH_WRITE=epoch_write_new\n')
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
    replay = out/'replay'
    replay.mkdir(exist_ok=True)
    for source in [module/'epoch_transaction.ko', module/'epoch_oracle.ko',
                   work/'schema-old.o', work/'schema-new.o', work/'forward.bc', work/'reverse.bc']:
        with source.open('rb') as original, gzip.open(replay/(source.name+'.gz'), 'wb') as target:
            shutil.copyfileobj(original, target)
    execution = Path(tempfile.mkdtemp(prefix='guest-', dir=work))
    script = ('/bin/busybox insmod /test.ko > /output/module.stdout 2> /output/module.stderr\n'
              'echo $? > /output/module.rc\n'
              '/bin/busybox dmesg > /output/kernel.log\n')
    guest(execution/'test', out, args.image.resolve(), {'test.ko': module/'epoch_transaction.ko'},
          script, 'test', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    guest(execution/'native', out, args.native_image.resolve(), {'test.ko': module/'epoch_oracle.ko'},
          script, 'native', memory_mib=2048, timeout_seconds=180, retire_staging=True)
    report(out, args.csv)


def report(out, destination):
    def unpack(run, name):
        return gzip.decompress((out/run/(name+'.gz')).read_bytes()).decode()
    for run in ['test', 'native']:
        assert unpack(run, 'module.rc').strip() == '0'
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
                         ('retained-progress', 'progress')]:
        actual = [int(row[1]) for row in checks if row[0] == label]
        assert actual == [value for index, value in sorted(observed[stage])]
    rows = [['control_assertions', len(checks), 'checks'], ['migrated_fixture_objects', 8, 'objects'],
            ['code_entry_bindings', 2, 'entries'], ['separate_native_observations', 16, 'returns'],
            ['complete_kernel_layout_epochs', 0, 'epochs']]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['metric', 'value', 'unit'])
        writer.writerows(rows)
    print(json.dumps(dict(checks=len(checks), fixture_objects=8, complete_kernel_epochs=0)))


if __name__ == '__main__':
    main()
