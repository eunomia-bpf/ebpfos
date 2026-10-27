"""Execute a closed private-record epoch in a fixed native Linux image.

Inputs are the checked source package and its actual image. This diagnostic
does not establish general layout admission or an eBPF verifier result.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path
import shlex
import shutil
import subprocess

from runtime.link.pipeline import ROOT, guest
from runtime.link.sdk import sdk_includes
from runtime.native.native_build import compiler_command
from tools.componentizer.native_set.relink_registered_image import configured_dependencies


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['old-source', 'new-source', 'package', 'manifest', 'oracle-manifest',
                 'old-btf', 'new-btf', 'base', 'source', 'sdk', 'headers', 'image',
                 'oracle-image', 'libbpf', 'pahole', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--cycles', type=int, default=1,
                        help='Complete migration and rollback cycles on the same journal')
    args = parser.parse_args(arguments)
    if args.cycles<1:parser.error('positive cycle count required')
    work, out = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run(label, command, cwd=ROOT):
        command = list(map(str, command))
        result = subprocess.run(command, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(
            argv=command, cwd=str(cwd), rc=result.returncode)).encode()+b'\n'+
            result.stdout+result.stderr))
        print(label, result.returncode, flush=True)
        if result.returncode:
            raise RuntimeError(label+': '+result.stderr.decode(errors='replace')[-3000:])
        return result.stdout

    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    metadata = work/'epoch-metadata'
    run('metadata-compiler', ['clang++-18', '-O1', *flags, '-std=c++17', '-fexceptions',
        '-I'+str(args.sdk.resolve()/'tools/lib'), ROOT/'tools/componentizer/migrate/epoch_metadata.cpp',
        '-l:libbpf.so.1', '-lelf', '-lz', '-o', metadata])
    migration = work/'version-pass'
    run('migration-compiler', ['clang++-18', '-O1', *flags, '-std=c++17', '-fexceptions',
        '-I'+str(args.sdk.resolve()/'tools/lib'), ROOT/'tools/ownership/btf_model.cpp',
        ROOT/'tools/componentizer/migrate/version_pass.cpp', '-l:libbpf.so.1', '-lelf', '-lz', '-o', migration])
    package = json.loads(args.package.read_text())
    typename = package['original_population']['records'][0]['name']
    run('migration', [migration, '--old-btf', args.old_btf.resolve(), '--old-type', typename,
        '--new-btf', args.new_btf.resolve(), '--new-type', typename, '--elf', args.old_btf.resolve(),
        '--out', work/'migration.h', '--llvm-out', work/'forward.bc', '--reverse-llvm-out', work/'reverse.bc'])
    includes = sdk_includes(args.sdk.resolve(), work, run)
    run('controller', ['cc', '-static', '-O2', '-Wall', '-Wextra', *includes,
        ROOT/'runtime/link/host/native_epoch.c', args.libbpf.resolve(), '-lelf', '-lz', '-lzstd', '-o', work/'controller'])
    run('policy', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2', *includes,
        '-I/usr/include/x86_64-linux-gnu', '-c', ROOT/'tests/layout-transaction/journal.bpf.c', '-o', work/'policy.o'])
    for arm, image, manifest in [('epoch', args.image, args.manifest),
                                  ('oracle', args.oracle_image, args.oracle_manifest)]:
        module = work/arm/'module'
        module.mkdir(parents=True, exist_ok=True)
        build = work/arm/'build'
        build.mkdir(exist_ok=True)
        for directory in ['include', 'scripts', 'arch/x86/include/generated', 'tools/objtool', 'tools/bpf/resolve_btfids']:
            shutil.copytree(args.base.resolve()/directory, build/directory, dirs_exist_ok=True)
        for name in ['.config', 'Module.symvers', 'vmlinux.symvers', 'modules.builtin',
                     'modules.builtin.modinfo', 'modules.order', '.version']:
            if (args.base/name).is_file():
                shutil.copy2(args.base/name, build/name)
        (build/'vmlinux').symlink_to(image.resolve()/'vmlinux')
        required = ['smp_text_poke_quiescent_transaction', 'ebpfos_code_stopped_ranges',
                    'ebpfos_function_entries_open_epoch', 'ebpfos_function_entries_epoch']
        exports = [line for line in (image/'vmlinux.symvers').read_text().splitlines()
                   if len(line.split())>1 and line.split()[1] in required]
        if len(exports)!=len(required):
            raise ValueError('actual image lacks cold epoch exports')
        (module/'l1.symvers').write_text('\n'.join(exports)+'\n')
        for name in ['native_epoch_module.c', 'native_epoch.h']:
            shutil.copyfile(ROOT/'runtime/link/host'/name, module/name)
        run(arm+'-metadata', [metadata, args.old_source.resolve(), args.new_source.resolve(),
            args.package.resolve(), image.resolve()/'vmlinux', manifest.resolve(),
            module/'epoch-descriptors.h', out/(arm+'-descriptors.json'), arm])
        makefile = ('obj-m += native_record_epoch.o\n'
            'native_record_epoch-y := native_epoch_module.o forward.o reverse.o\n'
            'ccflags-y += -fno-lto -I'+str(args.headers.resolve()/'kernel/ebpfos')+
            ' -include linux/cache.h -include '+str(args.headers.resolve()/'arch/x86/include/asm/text-patching.h')+'\n')
        if arm=='oracle':
            makefile += 'ccflags-y += -DEPOCH_ORACLE\n'
        (module/'Makefile').write_text(makefile)
        make = ['make', '-s', '-C', args.source.resolve(), 'O='+str(build), 'LLVM=-18',
            'PAHOLE='+str(args.pahole.resolve()), 'M='+str(module),
            'KBUILD_EXTRA_SYMBOLS='+str(module/'l1.symvers'), 'RESOLVE_BTFIDS_FLAGS=']
        run(arm+'-driver', [*make, 'native_epoch_module.o'])
        command = compiler_command(module/'.native_epoch_module.o.cmd')
        # Frozen source declarations must match the retained image, including
        # task_struct fields. Kbuild's full source is used only for its rules.
        command = configured_dependencies(command, build, args.sdk.resolve())
        original_source = str(args.source.resolve())
        command = [item.replace(original_source, str(args.sdk.resolve())) for item in command]
        run(arm+'-frozen-driver', [*command, '-c', module/'native_epoch_module.c',
            '-o', module/'native_epoch_module.o'], build)
        for direction in ['forward', 'reverse']:
            run(arm+'-'+direction, [*command, '-Wno-unused-command-line-argument', '-x', 'ir',
                '-c', work/(direction+'.bc'), '-o', module/(direction+'.o')], build)
        run(arm+'-module', [*make, 'modules'])
        files = {'test.ko': module/'native_record_epoch.ko'}
        script = ('/bin/busybox insmod /test.ko > /output/module.stdout 2> /output/module.stderr\n'
                  'echo $? > /output/module.rc\n')
        if arm=='epoch':
            files.update({'controller': work/'controller', 'policy.o': work/'policy.o'})
            script += '/controller /policy.o'+(' '+str(args.cycles) if args.cycles!=1 else '')+' > /output/controller.stdout 2> /output/controller.stderr\necho $? > /output/controller.rc\n'
        memory = subprocess.check_output(['free', '-g'], text=True)
        (out/(arm+'-memory.txt')).write_text(memory)
        if int(memory.splitlines()[1].split()[-1])<6:
            raise RuntimeError('guest start requires at least 6 GB available')
        guest(work/arm/'guest', out, image.resolve()/'arch/x86/boot/bzImage', files, script, arm,
              extra_qemu_args=['-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init nokaslr nmi_watchdog=0'],
              timeout_seconds=180, retire_staging=True)
    report(out,cycles=args.cycles)


def report(out, *, cycles=1):
    def read(arm, name):
        return gzip.decompress((out/arm/(name+'.gz')).read_bytes()).decode()
    for arm in ['epoch', 'oracle']:
        assert read(arm, 'module.rc').strip()=='0'
    assert read('epoch', 'controller.rc').strip()=='0'
    counts = {}
    for arm in ['epoch', 'oracle']:
        rows = [line.split('native-epoch,', 1)[1].split(',') for line in read(arm, 'kernel.log').splitlines() if 'native-epoch,' in line]
        assert rows and all(row[1]==row[2] for row in rows), rows
        counts[arm] = len(rows)
        with (out/(arm+'-checks.csv')).open('w') as stream:
            writer = csv.writer(stream, lineterminator='\n')
            writer.writerow(['check', 'actual', 'expected'])
            writer.writerows(rows)
    policies = list(csv.reader(read('epoch', 'controller.stdout').splitlines()))
    assert len(policies)==4*cycles and all(row[2]==row[3] for row in policies)
    print(json.dumps(counts))


if __name__=='__main__':
    main()
