"""Observe socket bindings after SCM_RIGHTS transfer and creator exit in KVM."""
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
from tools.kvm_guest import guest


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()

    def table(path):
        return list(csv.DictReader(io.StringIO(read(path))))

    native = raw/'native/native'; output = raw/'session/object-link'
    for name in ['observer.rc', 'sender.rc', 'receiver.rc', 'observer-close.rc']:
        if read(native/name).strip() != '0':
            raise ValueError('native transfer failed: '+name)
    references = {role: table(native/(role+'.csv')) for role in ['sender', 'receiver']}
    rows = []
    for actor in ['keep', 'revoke']:
        sent = table(output/(actor+'-sender.csv')); received = table(output/(actor+'-receiver.csv'))
        if len(sent) != 6 or len(received) != 16:
            raise ValueError('incomplete transfer: '+actor)
        for role, values in [('sender', sent), ('receiver', received)]:
            if len(values) != len(references[role]):
                raise ValueError('incomplete native transfer')
            for row, original in zip(values, references[role]):
                if any(row[key] != original[key] for key in row if key not in ['method', 'object']):
                    raise ValueError('native transfer differs: '+actor+'/'+role)
                if row['worker_calls'] != '64' or row['worker_errors'] != '0' or row['worker_has_mm'] != '0':
                    raise ValueError('worker observation differs')
                rows.append(dict(actor=actor, role=role, **row))
        # SCM_RIGHTS must retain the actual objects, their ordering and bindings.
        if [r['object'] for r in sent] != [r['object'] for r in received[:6]] or [r['object'] for r in sent] != [r['object'] for r in received[8:14]]:
            raise ValueError('transferred socket identity changed: '+actor)
        if len({r['object'] for r in received[:8]}) != 8 or any(r['object'] == '0' for r in received):
            raise ValueError('socket identities missing or aliased')
        selected = sent[0]['method']; original = received[6]['method']
        if selected == original or any(r['method'] != selected for r in sent+received[:6]):
            raise ValueError('source selection did not follow the object')
        after = selected if actor == 'keep' else original
        if any(r['method'] != after for r in received[8:14]) or any(received[i]['method'] != original for i in [6, 7, 14, 15]):
            raise ValueError('retained or revoked binding differs: '+actor)
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    if any(e['errno'] for e in events):
        raise ValueError('socket transfer session failed')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 1, 0, 0]:
        raise ValueError('transferred object code lifetime differs')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, records in [('sockets', rows), ('native', [dict(role=role, **row) for role, values in references.items() for row in values]),
                          ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], operations_tables=e.get('operations_tables', ''), code_units_alive=e.get('code_units_alive', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator='\n'); writer.writeheader(); writer.writerows(records)
    return dict(operations=len(events), observations=len(rows), explicit_worker_calls=sum(int(r['worker_calls']) for r in rows),
                transferred_sockets=12, native_observations=sum(map(len, references.values())), executed_native_bodies=2,
                new_executed_function_names=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'effects-reader', 'module', 'versions', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    a = parser.parse_args(); work = a.work.resolve(); out = a.out.resolve()
    source = a.source.resolve(); build = a.build.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)

    def run(label, command):
        command = list(map(str, command)); q = subprocess.run(command, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode:
            raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2000:])
        return q.stdout

    fixtures = ROOT/'tests/socket-views'
    for path in [Path(__file__), *fixtures.iterdir()]:
        if path.is_file():
            (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    libbpf = build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    includes = sdk_includes(source, work, run)
    client = work/'socket-workload'
    run('workload-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-D__EXPORTED_HEADERS__', '-static', '-I'+str(ROOT), *includes,
                           fixtures/'workload.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', client])
    observer = work/'observer'; observer.mkdir(exist_ok=True)
    for name in ['device.c', 'control.h']:
        shutil.copyfile(fixtures/name, observer/name)
    (observer/'Makefile').write_text('obj-m := rt_socket_observer.o\nrt_socket_observer-y := device.o\n')
    run('observer-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(observer), 'LLVM=-18', '-j2', 'modules'])
    versions = json.loads(a.versions.read_text())['versions']
    s = Session().baseline('sock_no_mmap', versions[0]['source_file'].replace('.c', '.bc'))
    s.execute(['/bin/busybox', 'insmod', '/rt_socket_versions.ko']).execute(['/bin/busybox', 'insmod', '/rt_socket_observer.ko'])
    for index, actor in enumerate(['keep', 'revoke']):
        target = versions[index]['entries'][0]['target']; after = target if actor == 'keep' else 'sock_no_mmap'
        s.link(actor, [dict(function='sock_no_mmap', replacement=target, source=versions[index]['source_file'].replace('.c', '.bc'), source_function='sock_no_mmap')], backend='native', module='rt_socket_versions')
        args = ['/socket-workload', 'receive', '/run/'+actor, target, after, '/output/release-'+actor]
        s.spawn(actor, args, ready=True, stdout='/output/'+actor+'-receiver.csv')
        s.execute(['/socket-workload', 'send', '/run/'+actor, target, target, '-'], view=actor, stdout='/output/'+actor+'-sender.csv')
    s.revoke('revoke').unlink('keep').unlink('revoke').status('keep').status('revoke')
    s.execute(['/socket-workload', 'pinned'])
    s.execute(['/bin/busybox', 'touch', '/output/release-keep', '/output/release-revoke'])
    s.join('keep').join('revoke').execute(['/socket-workload', 'unload'])
    s.status('keep', release_wait_ms=5000).status('revoke', release_wait_ms=5000)
    s.execute(['/bin/busybox', 'rmmod', 'rt_socket_observer'])
    files = ['socket-workload='+str(client), 'rt_socket_versions.ko='+str(a.module.resolve()), 'rt_socket_observer.ko='+str(observer/'rt_socket_observer.ko')]
    configuration = dict(sdk=source, libbpf=libbpf, image=a.image.resolve(), binding_ir=a.binding_ir.resolve(),
                         effects_reader=a.effects_reader.resolve(), differential_effects=True, mode='native-comparison',
                         memory_mib=1024, timeout_seconds=300, file=files)
    if a.interface == 'library':
        s.run(work=work/'session', out=out/'session', **configuration)
    else:
        plan = s.write(work/'plan.json')
        command = ['python3', '-B', ROOT/'tools/rt.py', 'session', '--plan', plan, '--work', work/'session', '--out', out/'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value: command += ['--file', item]
            elif value is True: command += ['--'+key.replace('_', '-')]
            else: command += ['--'+key.replace('_', '-'), str(value)]
        run('command', command)
    native = out/'native'; native.mkdir(exist_ok=True)
    launch = '/bin/busybox insmod /rt_socket_observer.ko\necho $? > /output/observer.rc\n'
    launch += '/socket-workload receive /tmp/transfer sock_no_mmap sock_no_mmap /output/release > /output/receiver.csv 2> /output/receiver.log &\nreceiver=$!\n'
    launch += '/socket-workload send /tmp/transfer sock_no_mmap sock_no_mmap - > /output/sender.csv 2> /output/sender.log\necho $? > /output/sender.rc\n'
    launch += '/bin/busybox touch /output/release\nwait "$receiver"\necho $? > /output/receiver.rc\n'
    launch += '/bin/busybox rmmod rt_socket_observer\necho $? > /output/observer-close.rc\n'
    guest(work/'native', native, a.image.resolve(), {'socket-workload': client, 'rt_socket_observer.ko': observer/'rt_socket_observer.ko'}, launch, 'native', memory_mib=512, timeout_seconds=120)
    result = report(out); (out/'report.json').write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
