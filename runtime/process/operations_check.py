"""Build and exercise the shared BTF operations-table preparer in KVM."""
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import subprocess

from runtime.link.pipeline import ROOT
from runtime.link.api import Session
from tools.kvm_guest import guest


def report(raw, destination):
    rows = list(csv.DictReader(io.StringIO(gzip.decompress(
        (raw/'tables/tables.csv.gz').read_bytes()).decode())))
    if len(rows) != 12:
        raise ValueError('incomplete operations-table results')
    for kind, original, changed in [('inode', 0, 17), ('socket', 0, 29), ('scheduler', 1, 43)]:
        selected = [row for row in rows if row['kind'] == kind]
        expected = {('0', 'lease_after_close'): original, ('1', 'lease_after_close'): changed,
                    ('1', 'revoked'): original, ('1', 'size_refused'): 0}
        if {(r['variant'], r['phase']) for r in selected} != set(expected):
            raise ValueError('missing or duplicate table case: ' + kind)
        for row in selected:
            if int(row['value']) != expected[row['variant'], row['phase']]:
                raise ValueError('incorrect callback result: ' + kind)
            if row['phase'] != 'size_refused' and (
                int(row['calls']) != 64 or row['bound_slots'] != '1' or
                row['preserved'] != '1' or row['worker_has_mm'] != '0'
            ):
                raise ValueError('table/worker lifetime result missing: ' + kind)
    if gzip.decompress((raw/'tables/tables.rc.gz').read_bytes()).strip() != b'0':
        raise ValueError('table client failed')
    destination.mkdir(parents=True, exist_ok=True)
    with (destination/'tables.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--reuse-build', action='store_true')
    parser.add_argument('--libbpf', type=Path)
    parser.add_argument('--effects-reader', type=Path)
    args = parser.parse_args()
    work, out = args.work.resolve(), args.out.resolve()
    source, build = work/'source', work/'build'
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)

    def run(label, argv, **options):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, **options)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(
            json.dumps(dict(argv=argv, rc=result.returncode)).encode() + b'\n' +
            result.stdout + result.stderr))
        if result.returncode:
            raise RuntimeError(label + ': ' + result.stderr.decode(errors='replace')[-3000:])
        return result.stdout

    fixtures = ROOT/'tests/operations-views'
    if not args.reuse_build:
        source.mkdir();build.mkdir()
        pin = run('kernel-pin', ['git', '-C', ROOT/'kernel', 'rev-parse', 'HEAD']).decode().strip()
        with subprocess.Popen(['git', '-C', str(ROOT/'kernel'), 'archive', pin], stdout=subprocess.PIPE) as archive:
            subprocess.run(['tar', '-x', '-C', str(source)], stdin=archive.stdout, check=True)
            archive.stdout.close()
            if archive.wait():
                raise RuntimeError('kernel archive failed')
        for name in ['include/linux/ebpfos_operations.h', 'kernel/ebpfos/views.c', 'kernel/ebpfos/function_views.h']:
            data = (ROOT/'kernel'/name).read_bytes()
            (source/name).write_bytes(data)
            (out/(name.replace('/', '-')+'.gz')).write_bytes(gzip.compress(data))
        for name in ['device.c', 'control.h', 'versions.c']:
            (source/'kernel/ebpfos'/('operations_test.c' if name == 'device.c' else name)).write_bytes((fixtures/name).read_bytes())
        with (source/'kernel/ebpfos/Makefile').open('a') as stream:
            stream.write('\nobj-y += operations_test.o\n')
        (source/'include/linux/ebpfos_native_set.def').write_text('/* Diagnostic: no native registrations. */\n')
        config = work/'min.config'
        config.write_bytes((fixtures/'min.config').read_bytes())
        make = ['make', '-s', '-C', source, 'O='+str(build)]
        run('configure', make+['allnoconfig'], env=dict(os.environ, KCONFIG_ALLCONFIG=str(config)))
        run('build', make+['-j4', 'bzImage'])
    for path in fixtures.iterdir():
        if path.is_file():
            (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    image = build/'arch/x86/boot/bzImage'
    (out/'kernel.config.gz').write_bytes(gzip.compress((build/'.config').read_bytes()))
    (out/'kernel-image.gz').write_bytes(gzip.compress(image.read_bytes()))
    run('client-build', ['cc', '-static', '-O2', fixtures/'client.c', '-o', work/'operations-client'])
    includes = [source/'arch/x86/include', build/'arch/x86/include/generated',
                source/'include', build/'include', source/'arch/x86/include/uapi',
                build/'arch/x86/include/generated/uapi', source/'include/uapi',
                build/'include/generated/uapi']
    run('source-ir', ['clang-18', '-O1', '-g', '-gdwarf-4', '-fstandalone-debug',
                     '-std=gnu11', '-fms-extensions', '-fshort-wchar', '-funsigned-char',
                     '-D__KERNEL__', '-nostdinc', *['-I'+str(path) for path in includes],
                     '-include', source/'include/linux/kconfig.h',
                     '-include', source/'include/linux/compiler_types.h',
                     '-emit-llvm', '-c', fixtures/'versions.c', '-o', work/'versions.bc'])
    (out/'versions.bc.gz').write_bytes(gzip.compress((work/'versions.bc').read_bytes()))
    guest(work/'guest'/out.name, out, image, {'operations-client': work/'operations-client'},
          '/bin/busybox --install -s /bin\n/operations-client > /output/tables.csv 2> /output/client.log\necho $? > /output/tables.rc\n',
          'tables', memory_mib=512, timeout_seconds=120)
    report(out, out/'extract')
    session = Session().baseline('rt_ops_socket_old', work/'versions.bc')
    for name, replacement in [('old', 'rt_ops_socket_old'), ('new', 'rt_ops_socket_new')]:
        session.link(name, [dict(function='rt_ops_socket_old', replacement=replacement,
                                 source=str(work/'versions.bc'))], backend='native')
    for name, generation in [('old', 2), ('new', 3), (None, 0)]:
        session.select(name).execute(['/operations-client', str(generation)])
    session.select('new').unlink('new').execute(['/operations-client', '0'])
    session.status('new').unlink('old').status('old')
    session.run(work=work/'session'/out.name, out=out/'session', sdk=source, image=image,
                libbpf=args.libbpf.resolve() if args.libbpf else build/'tools/bpf/resolve_btfids/libbpf/libbpf.a',
                effects_reader=args.effects_reader.resolve() if args.effects_reader else None,
                file=['operations-client='+str(work/'operations-client')])


if __name__ == '__main__':
    main()
