"""Exercise inode creation, descriptor sharing and RCU code lifetime in KVM."""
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


def observer(source, build, work, out, run):
    module = work/'observer';module.mkdir(exist_ok=True)
    for name in ['device.c', 'control.h']:
        shutil.copyfile(ROOT/'tests/inode-views'/name, module/name)
    (module/'Makefile').write_text('obj-m := rt_inode_observer.o\nrt_inode_observer-y := device.o\n')
    run('observer-build', ['make', '-s', '-C', source, 'O='+str(build), 'M='+str(module), 'LLVM=-18', '-j2', 'modules'])
    artifact = module/'rt_inode_observer.ko'
    (out/'observer.ko.gz').write_bytes(gzip.compress(artifact.read_bytes()))
    return artifact


def report(raw):
    native = list(csv.DictReader(io.StringIO(read(raw/'native/native', 'inodes.csv'))))
    if read(raw/'native/native', 'inodes.rc').strip() != '0' or len(native) != 7:
        raise ValueError('native inode workload failed')
    rows = []
    for actor in ['global', 'first', 'keep', 'revoke', 'rcu']:
        values = list(csv.DictReader(io.StringIO(read(raw/'session/object-link', actor+'.csv'))))
        if len(values) != (2 if actor == 'rcu' else 7):
            raise ValueError('incomplete inode observations: '+actor)
        for row in values:
            if row['errno'] != '95' or row['worker_calls'] != '64' or row['worker_errors'] != '0' or row['worker_has_mm'] != '0':
                raise ValueError('incorrect inode observation: '+actor)
            rows.append(dict(actor=actor, **row))
        if actor != 'rcu' and [(r['stage'], r['errno']) for r in values] != [(r['stage'], r['errno']) for r in native]:
            raise ValueError('native inode differential mismatch: '+actor)
    after = next(csv.reader(io.StringIO(read(raw/'session/object-link', 'rcu-end.csv'))))
    if after[:5] != ['rcu-after-close', '95', '64', '0', '0']:
        raise ValueError('retained RCU callback failed')
    rows.append(dict(actor='rcu', **dict(zip(native[0].keys(), after))))
    events = [json.loads(line) for line in read(raw/'session/object-link', 'object-session.jsonl').splitlines()]
    if any(event['errno'] for event in events):
        raise ValueError('inode session operation failed')
    if [e['operations_tables'] for e in events if e['op'] == 'prepare'] != [1]*4:
        raise ValueError('inode table preparation differs')
    if [e['code_units_alive'] for e in events if e['op'] == 'status'] != [1, 1, 0, 0, 1, 0]:
        raise ValueError('inode code lifetime differs')
    destination = raw/'extract';destination.mkdir(exist_ok=True)
    for name, records in [('inodes', rows), ('session', [dict(step=e['step'], op=e['op'], errno=e['errno'],
              operations_tables=e.get('operations_tables', ''), code_units_alive=e.get('code_units_alive', '')) for e in events])]:
        with (destination/(name+'.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=records[0], lineterminator='\n')
            writer.writeheader();writer.writerows(records)
    return dict(observations=len(rows), worker_calls=sum(int(row['worker_calls']) for row in rows),
                native_observations=len(native), session_steps=len(events))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    for name in ['image', 'native-image', 'binding-ir', 'native-observer', 'libbpf', 'effects-reader']:
        parser.add_argument('--'+name, type=Path)
    parser.add_argument('--native-observer-only', action='store_true')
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
    for path in [Path(__file__), *(ROOT/'tests/inode-views').iterdir()]:
        if path.is_file():
            (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    observer_module = observer(source, build, work, out, run)
    if args.native_observer_only:
        return
    if any(getattr(args, name) is None for name in ['image', 'native_image', 'binding_ir', 'native_observer']):
        parser.error('execution requires both images, the original binding IR and native observer')
    libbpf = args.libbpf.resolve() if args.libbpf else build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    includes = sdk_includes(source, work, run)
    run('workload-build', ['clang-18', '-O2', '-static', '-I'+str(ROOT), *includes,
                          ROOT/'tests/inode-views/workload.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', work/'inode-workload'])
    text = (source/'fs/anon_inodes.c').read_text()
    module, versions, effects = build_versions(source_tree=source, build=build,
        recipe=build/'fs/.anon_inodes.o.cmd', root='anon_inode_setattr', module='rt_inode_versions',
        units=[('linux-first', text), ('linux-second', text)], work=work, out=out, run=run, pahole=args.pahole)
    targets = [version['entries'][0]['target'] for version in versions]
    session = Session().baseline('anon_inode_setattr', effects[0])
    session.execute(['/bin/busybox', 'insmod', '/rt_inode_versions.ko'])
    session.execute(['/bin/busybox', 'insmod', '/rt_inode_observer.ko'])
    session.execute(['/inode-workload', 'run'], stdout='/output/global.csv')
    for name, index in [('first', 0), ('keep', 1), ('revoke', 1)]:
        session.link(name, [dict(function='anon_inode_setattr', replacement=targets[index],
                    source=str(effects[index]), source_function='anon_inode_setattr')], backend='native', module='rt_inode_versions')
    session.select('first').execute(['/inode-workload', 'run', targets[0], 'first', targets[0]], stdout='/output/first.csv')
    session.select().unlink('first')
    for name in ['keep', 'revoke']:
        after = targets[1] if name == 'keep' else 'anon_inode_setattr'
        session.spawn(name, ['/inode-workload', 'hold', targets[1], name, after], view=name, ready=True, stdout='/output/'+name+'.csv')
    session.revoke('revoke').unlink('keep').unlink('revoke').status('keep').status('revoke')
    session.execute(['/inode-workload', 'pinned'])
    session.execute(['/bin/busybox', 'touch', '/output/release-inode-keep', '/output/release-inode-revoke'])
    session.join('keep').join('revoke').execute(['/inode-workload', 'unload'])
    session.status('keep', release_wait_ms=5000).status('revoke', release_wait_ms=5000)
    session.execute(['/bin/busybox', 'insmod', '/rt_inode_versions.ko'])
    session.link('rcu', [dict(function='anon_inode_setattr', replacement=targets[1], source=str(effects[1]),
                  source_function='anon_inode_setattr')], backend='native', module='rt_inode_versions')
    session.spawn('rcu', ['/inode-workload', 'rcu', targets[1]], view='rcu', ready=True, stdout='/output/rcu.csv')
    session.revoke('rcu').unlink('rcu').status('rcu').execute(['/inode-workload', 'pinned'])
    session.execute(['/inode-workload', 'release-rcu', targets[1]], stdout='/output/rcu-end.csv')
    session.execute(['/bin/busybox', 'touch', '/output/release-inode-rcu']).join('rcu')
    session.execute(['/inode-workload', 'unload']).status('rcu', release_wait_ms=5000)
    session.execute(['/bin/busybox', 'rmmod', 'rt_inode_observer'])
    session.run(work=work/'session', out=out/'session', sdk=source, image=args.image.resolve(), libbpf=libbpf,
        binding_ir=args.binding_ir.resolve(), effects_reader=args.effects_reader.resolve() if args.effects_reader else None,
        differential_effects=True, mode='native-comparison', file=['inode-workload='+str(work/'inode-workload'),
        'rt_inode_versions.ko='+str(module/'rt_inode_versions.ko'), 'rt_inode_observer.ko='+str(observer_module)])
    native_out = out/'native';native_out.mkdir(exist_ok=True)
    guest(work/'native', native_out, args.native_image.resolve(),
          {'inode-workload': work/'inode-workload', 'manager.o': work/'session/manager.o', 'rt_inode_observer.ko': args.native_observer.resolve()},
          '/bin/busybox insmod /rt_inode_observer.ko\n/inode-workload native > /output/inodes.csv 2> /output/inodes.log\necho $? > /output/inodes.rc\n',
          'native', memory_mib=512, timeout_seconds=120)
    print(json.dumps(report(out)))


if __name__ == '__main__':
    main()
