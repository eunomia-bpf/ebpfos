"""Check socket code ownership by unread, peeked and discarded SCM_RIGHTS."""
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
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest

CASES = ['receive', 'truncate', 'discard']
ACTORS = ['keep', 'revoke']


def report(raw):
    def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    def table(path): return list(csv.DictReader(io.StringIO(read(path))))
    output = raw/'session/object-link'; native = raw/'native/native'
    if read(native/'observer.rc').strip() != '0' or read(native/'observer-close.rc').strip() != '0': raise ValueError('native queue observer failed')
    observations = []; references = []; queues = []; identities = []
    for case in CASES:
        for actor in ACTORS:
            name = case+'-'+actor
            for role, count in [('sender', 6), ('receiver', 14 if case == 'receive' else 4 if case == 'truncate' else 2)]:
                if read(native/(name+'-'+role+'.rc')).strip() != '0': raise ValueError('native queue workload failed: '+name+' '+role)
                values = table(output/(name+'-'+role+'.csv')); reference = table(native/(name+'-'+role+'.csv'))
                if len(values) != count or len(reference) != count: raise ValueError('incomplete queue observations: '+name)
                for row, original in zip(values, reference):
                    if any(row[key] != original[key] for key in row if key not in ['method', 'object']): raise ValueError('native queue result differs: '+name)
                    if any(row[key] != value for key, value in dict(mmap_errno='19', worker_calls='64', worker_errors='0', worker_has_mm='0', cloexec='1').items()): raise ValueError('queue worker observation differs')
                    observations.append(dict(case=case, actor=actor, role=role, **row)); references.append(dict(case=case, actor=actor, role=role, **original))
            sent = [row for row in observations if row['case'] == case and row['actor'] == actor and row['role'] == 'sender']
            received = [row for row in observations if row['case'] == case and row['actor'] == actor and row['role'] == 'receiver']
            selected = {row['method'] for row in sent}; originals = {row['method'] for row in received if row['stage'] == 'global'}
            if len(selected) != 1 or len(originals) != 1 or selected == originals: raise ValueError('queue source versions alias originals')
            if len({row['object'] for row in sent+received[:2]}) != 8: raise ValueError('queued or global socket identities alias')
            expected = selected if actor == 'keep' else originals
            for row in received:
                if row['stage'] == 'global': continue
                original = sent[int(row['index'])]
                if row['object'] != original['object'] or row['method'] not in expected: raise ValueError('queued object identity or binding changed')
                identities.append(dict(case=case, actor=actor, stage=row['stage'], index=row['index'], sender_object=original['object'], receiver_object=row['object'], method=row['method']))
            summary, = table(output/(name+'.queue.csv')); native_summary, = table(native/(name+'.queue.csv'))
            expected_summary = dict(case=case, sent='6', peeked='6' if case == 'receive' else '0', received='6' if case == 'receive' else '2' if case == 'truncate' else '0', undelivered='0' if case == 'receive' else '4' if case == 'truncate' else '6', control_truncated='1' if case == 'truncate' else '0')
            if summary != expected_summary or native_summary != expected_summary: raise ValueError('queued rights delivery differs')
            queues.append(dict(actor=actor, **summary))
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    if any(event['errno'] for event in events): raise ValueError('socket queue session failed')
    if [e['operations_tables'] for e in events if e['op'] == 'prepare'] != [4]*6: raise ValueError('queue tables were not prepared')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1,1,1,1,0,0]+[1,1,0,0]*2: raise ValueError('queue code ownership differs')
    creators = []
    for event in events:
        if event['op'] == 'exec' and event.get('stdout', '').endswith('-sender.csv'):
            if not event['children_drained'] or event['wait_status']: raise ValueError('socket creator did not exit')
            creators.append(dict(step=event['step'], stdout=event['stdout'], owner_pid=event['owner_pid'], pid=event['pid'], children_drained=event['children_drained'], wait_status=event['wait_status']))
    if len(creators) != 6: raise ValueError('socket creator records missing')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('sockets', observations), ('native', references), ('queues', queues), ('identity', identities), ('creators', creators),
                       ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''), operations_tables=e.get('operations_tables', ''), code_units_alive=e.get('code_units_alive', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), explicit_worker_calls=sum(int(row['worker_calls']) for row in observations),
                queued_sockets=36, peeked_descriptors=12, received_descriptors=16, undelivered_descriptors=20,
                native_observations=len(references), creator_exits=len(creators), new_ebpf_admissions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'effects-reader', 'module', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    args = parser.parse_args(); source = args.source.resolve(); build = args.build.resolve(); work = args.work.resolve(); out = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
    def run(label, argv, cwd=None):
        argv = list(map(str, argv)); q = subprocess.run(argv, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode: raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout
    fixture = ROOT/'tests/socket-views'
    for path in [Path(__file__), *[fixture/name for name in ['queued.c', 'device.c', 'control.h']]]: (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    libbpf = build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'; includes = sdk_includes(source, work, run); client = work/'socket-queue-workload'
    run('workload-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-D__EXPORTED_HEADERS__', '-static', '-I'+str(ROOT), *includes, fixture/'queued.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', client])
    observer = work/'observer'; observer.mkdir(exist_ok=True)
    for name in ['device.c', 'control.h']: shutil.copyfile(fixture/name, observer/name)
    (observer/'Makefile').write_text('obj-m := rt_socket_observer.o\nrt_socket_observer-y := device.o\n')
    run('observer-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(observer), 'LLVM=-18', 'modules'])
    versions = json.loads((args.module.parent/'versions.json').read_text())['versions']; unit = versions[0]
    text = Path(unit['source_file']).read_text()
    if any(Path(v['source_file']).read_text() != text for v in versions): raise ValueError('diagnostic uses identical Linux source versions')
    _, effects = compile_units(build=build, recipe=Path(unit['recipe']), units=[('original', text)], work=work, out=out, run=run)
    targets = [version['entries'][0]['target'] for version in versions]
    s = Session().baseline('sock_no_mmap', effects[0]).execute(['/bin/busybox', 'insmod', '/rt_socket_observer.ko'])
    for case in CASES:
        s.execute(['/bin/busybox', 'insmod', '/rt_socket_versions.ko'])
        for index, actor in enumerate(ACTORS):
            name = case+'-'+actor; prefix = '/output/'+name; target = targets[index]; after = target if actor == 'keep' else 'sock_no_mmap'
            s.spawn(name, ['/socket-queue-workload', 'receive', prefix, case, after], ready=True, stdout=prefix+'-receiver.csv')
            s.link(name, [dict(function='sock_no_mmap', replacement=target, source=str(effects[0]), source_function='sock_no_mmap')], backend='native', module='rt_socket_versions')
            s.execute(['/socket-queue-workload', 'send', prefix, target], view=name, stdout=prefix+'-sender.csv')
        keep, revoke = case+'-keep', case+'-revoke'
        s.unlink(keep).revoke(revoke).unlink(revoke).status(keep).status(revoke).execute(['/socket-queue-workload', 'pinned'])
        s.execute(['/bin/busybox', 'touch', *['/output/'+case+'-'+actor+'.release' for actor in ACTORS]])
        if case == 'receive':
            for actor in ACTORS: s.execute(['/socket-queue-workload', 'wait', '/output/'+case+'-'+actor, 'peeked'])
            s.execute(['/socket-queue-workload', 'pinned']).status(keep).status(revoke)
            s.execute(['/bin/busybox', 'touch', *['/output/'+case+'-'+actor+'.consume' for actor in ACTORS]])
        for actor in ACTORS: s.execute(['/socket-queue-workload', 'wait', '/output/'+case+'-'+actor, 'done'])
        s.execute(['/socket-queue-workload', 'unload']).status(keep, release_wait_ms=5000).status(revoke, release_wait_ms=5000)
        s.execute(['/bin/busybox', 'touch', *['/output/'+case+'-'+actor+'.finish' for actor in ACTORS]])
        for actor in ACTORS: s.join(case+'-'+actor)
    s.execute(['/bin/busybox', 'rmmod', 'rt_socket_observer'])
    files = ['socket-queue-workload='+str(client), 'rt_socket_versions.ko='+str(args.module.resolve()), 'rt_socket_observer.ko='+str(observer/'rt_socket_observer.ko')]
    configuration = dict(sdk=source, libbpf=libbpf, image=args.image.resolve(), binding_ir=args.binding_ir.resolve(), effects_reader=args.effects_reader.resolve(), differential_effects=True, mode='native-comparison', memory_mib=2048, timeout_seconds=1800, file=files)
    if args.interface == 'library': s.run(work=work/'session', out=out/'session', **configuration)
    else:
        plan = s.write(work/'plan.json'); command = ['python3', '-B', ROOT/'tools/rt.py', 'session', '--plan', plan, '--work', work/'session', '--out', out/'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value: command += ['--file', item]
            elif value is True: command += ['--'+key.replace('_', '-')]
            else: command += ['--'+key.replace('_', '-'), str(value)]
        run('command', command)
    native = out/'native'; native.mkdir(exist_ok=True)
    launch = '/bin/busybox insmod /rt_socket_observer.ko\necho $? > /output/observer.rc\n'
    for case in CASES:
        for actor in ACTORS:
            name = case+'-'+actor; prefix = '/output/'+name; variable = 'rt_queue_'+actor
            launch += '/socket-queue-workload receive '+prefix+' '+case+' sock_no_mmap > '+prefix+'-receiver.csv 2> '+prefix+'-receiver.log &\n'+variable+'=$!\n/socket-queue-workload wait '+prefix+' listening\n/socket-queue-workload send '+prefix+' sock_no_mmap > '+prefix+'-sender.csv 2> '+prefix+'-sender.log\necho $? > '+prefix+'-sender.rc\n'
        launch += '/bin/busybox touch '+(' '.join('/output/'+case+'-'+actor+'.release' for actor in ACTORS))+'\n'
        if case == 'receive':
            for actor in ACTORS: launch += '/socket-queue-workload wait /output/'+case+'-'+actor+' peeked\n'
            launch += '/bin/busybox touch '+(' '.join('/output/'+case+'-'+actor+'.consume' for actor in ACTORS))+'\n'
        for actor in ACTORS: launch += '/socket-queue-workload wait /output/'+case+'-'+actor+' done\n'
        launch += '/bin/busybox touch '+(' '.join('/output/'+case+'-'+actor+'.finish' for actor in ACTORS))+'\n'
        for actor in ACTORS: launch += 'wait "$rt_queue_'+actor+'"\necho $? > /output/'+case+'-'+actor+'-receiver.rc\n'
    launch += '/bin/busybox rmmod rt_socket_observer\necho $? > /output/observer-close.rc\n'
    guest(work/'native', native, args.image.resolve(), {'socket-queue-workload': client, 'rt_socket_observer.ko': observer/'rt_socket_observer.ko', 'manager.o': work/'session/manager.o'}, launch, 'native', memory_mib=512, timeout_seconds=600)
    result = report(out); (out/'report.json').write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result), flush=True)


if __name__ == '__main__': main()
