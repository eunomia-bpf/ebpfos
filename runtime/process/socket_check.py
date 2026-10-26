"""Exercise native source versions through real socket object lifetimes in KVM."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess

from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.sdk import sdk_includes
from runtime.link.source_module import build_versions
from tools.kvm_guest import guest


def read(raw, name):
    return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()


def report(raw):
    native = list(csv.DictReader(io.StringIO(read(raw/'native/native', 'sockets.csv'))))
    if read(raw/'native/native', 'sockets.rc').strip() != '0':
        raise ValueError('native socket workload failed')
    rows = []
    for actor in ['global', 'first', 'keep', 'revoke']:
        values = list(csv.DictReader(io.StringIO(read(raw/'session/object-link', actor+'.csv'))))
        for row in values:
            if row['expected'] != row['mmap_errno'] or row['worker_errors'] != '0' or row['worker_has_mm'] != '0':
                raise ValueError('socket observation differs: '+actor)
            rows.append(dict(actor=actor, **row))
        common = [row for row in values if row['stage'] in {r['stage'] for r in native}]
        if [(r['stage'], r['type'], r['mmap_errno']) for r in common] != [
                (r['stage'], r['type'], r['mmap_errno']) for r in native]:
            raise ValueError('native differential mismatch: '+actor)
    events = [json.loads(line) for line in read(raw/'session/object-link', 'object-session.jsonl').splitlines()]
    prepared = [event for event in events if event['op'] == 'prepare']
    if len(prepared) != 3 or any(event['errno'] or event['operations_tables'] != 4 for event in prepared):
        raise ValueError('four operations tables were not prepared in each view')
    statuses = [event for event in events if event['op'] == 'status']
    if [event['code_units_alive'] for event in statuses] != [1, 1, 0, 0]:
        raise ValueError('code lease retention or retirement differs')
    destination = raw/'extract';destination.mkdir(exist_ok=True)
    for name, records in [('sockets', rows), ('session', [dict(step=e['step'], op=e['op'], errno=e['errno'],
              operations_tables=e.get('operations_tables', ''), code_units_alive=e.get('code_units_alive', '')) for e in events])]:
        with (destination/(name+'.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator='\n')
            writer.writeheader();writer.writerows(records)
    return dict(observations=len(rows), worker_calls=sum(int(row['worker_calls']) for row in rows),
                native_observations=len(native), session_steps=len(events))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'native-image', 'binding-ir', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--libbpf', type=Path)
    parser.add_argument('--effects-reader', type=Path)
    parser.add_argument('--pahole', default='pahole')
    args = parser.parse_args()
    source, build, work, out = [getattr(args, name).resolve() for name in ['source', 'build', 'work', 'out']]
    work.mkdir(parents=True, exist_ok=True);out.mkdir(parents=True, exist_ok=True)
    def run(label, command, cwd=None):
        command = list(map(str, command));result = subprocess.run(command, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
        if result.returncode:
            raise RuntimeError(label+': '+result.stderr.decode(errors='replace')[-3000:])
        return result.stdout
    fixtures = ROOT/'tests/socket-views'
    for path in [Path(__file__), *fixtures.iterdir()]:
        if path.is_file():
            (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    libbpf = args.libbpf.resolve() if args.libbpf else build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    includes = sdk_includes(source, work, run)
    run('workload-build', ['clang-18', '-O2', '-static', '-I'+str(ROOT), *includes,
                          fixtures/'workload.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', work/'socket-workload'])
    observer = work/'observer';observer.mkdir(exist_ok=True)
    for name in ['device.c', 'control.h']:
        shutil.copyfile(fixtures/name, observer/name)
    (observer/'Makefile').write_text('obj-m := rt_socket_observer.o\nrt_socket_observer-y := device.o\n')
    run('observer-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(observer), 'LLVM=-18', '-j2', 'modules'])
    text = (source/'net/core/sock.c').read_text()
    # Two independent builds of the unmodified Linux function. The method
    # addresses distinguish versions; syscall results must remain equal.
    module, versions, effects = build_versions(source_tree=source, build=build,
        recipe=build/'net/core/.sock.o.cmd', root='sock_no_mmap', module='rt_socket_versions',
        units=[('linux-first', text), ('linux-second', text)], work=work, out=out, run=run, pahole=args.pahole)
    targets = [version['entries'][0]['target'] for version in versions]
    session = Session().baseline('sock_no_mmap', effects[0])
    session.execute(['/bin/busybox', 'insmod', '/rt_socket_versions.ko'])
    session.execute(['/bin/busybox', 'insmod', '/rt_socket_observer.ko'])
    session.execute(['/socket-workload', '19'], stdout='/output/global.csv')
    for name, index in [('first', 0), ('keep', 1), ('revoke', 1)]:
        session.link(name, [dict(function='sock_no_mmap', replacement=targets[index],
                    source=str(effects[index]), source_function='sock_no_mmap')],
                    backend='native', module='rt_socket_versions')
    session.select('first').execute(['/socket-workload', '19', 'run', 'first', '19', targets[0], targets[0]], stdout='/output/first.csv')
    session.select().unlink('first')
    for name in ['keep', 'revoke']:
        after = targets[1] if name == 'keep' else 'sock_no_mmap'
        session.spawn(name, ['/socket-workload', '19', 'hold', name, '19', targets[1], after],
                      view=name, ready=True, stdout='/output/'+name+'.csv')
    session.revoke('revoke').unlink('keep').unlink('revoke')
    session.status('keep').status('revoke')
    session.execute(['/socket-workload', 'pinned'])
    session.execute(['/bin/busybox', 'touch', '/output/release-socket-keep', '/output/release-socket-revoke'])
    session.join('keep').join('revoke').execute(['/socket-workload', 'unload'])
    session.status('keep', release_wait_ms=5000).status('revoke', release_wait_ms=5000)
    session.execute(['/bin/busybox', 'rmmod', 'rt_socket_observer'])
    session.run(work=work/'session', out=out/'session', sdk=source, image=args.image.resolve(), libbpf=libbpf,
        binding_ir=args.binding_ir.resolve(), effects_reader=args.effects_reader.resolve() if args.effects_reader else None,
        mode='native-comparison', file=['socket-workload='+str(work/'socket-workload'),
        'rt_socket_versions.ko='+str(module/'rt_socket_versions.ko'),
        'rt_socket_observer.ko='+str(observer/'rt_socket_observer.ko')])
    native_out = out/'native';native_out.mkdir(exist_ok=True)
    guest(work/'native', native_out, args.native_image.resolve(),
          {'socket-workload': work/'socket-workload', 'manager.o': work/'session/manager.o'},
          '/socket-workload 19 native > /output/sockets.csv 2> /output/sockets.log\necho $? > /output/sockets.rc\n',
          'native', memory_mib=512, timeout_seconds=120)
    print(json.dumps(report(out)))


if __name__ == '__main__':
    main()
