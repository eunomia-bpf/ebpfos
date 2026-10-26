"""Observe unnamed inode creation, rights transfer and later name publication."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess

from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units
from runtime.process.inode_check import observer
from tools.kvm_guest import guest

ROOTS = ['simple_setattr', 'simple_getattr']
LABELS = ['global', 'keep', 'revoke']


def report(raw):
    def read(path): return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    def table(path): return list(csv.DictReader(io.StringIO(read(path))))
    output = raw/'session/object-link'; native = raw/'native/native'
    for phase in ['observer', 'mount', 'listening', 'cached', 'receiver', 'global', 'keep', 'revoke', 'reopen-global', 'reopen-keep', 'reopen-revoke', 'remove', 'umount', 'observer-close']:
        if read(native/(phase+'.rc')).strip() != '0': raise ValueError('native tmpfile operation failed: '+phase)
    observations = []; references = []
    names = ['global', 'keep', 'revoke', 'receiver', 'reopen-global', 'reopen-keep', 'reopen-revoke']
    counts = [3, 3, 3, 33, 1, 1, 1]
    for name, count in zip(names, counts):
        values = table(output/(name+'.csv')); reference = table(native/(name+'.csv'))
        if len(values) != count or len(reference) != count: raise ValueError('incomplete tmpfile lifecycle: '+name)
        for row, original in zip(values, reference):
            if any(row[k] != original[k] for k in row if k not in ['setattr_method', 'getattr_method', 'inode', 'ino']):
                raise ValueError('native tmpfile state differs: '+name)
            if any(row[k] != v for k, v in dict(size='31', setattr_calls='64', getattr_calls='64', errors='0', has_mm='0').items()):
                raise ValueError('tmpfile worker did not use real inode state')
            observations.append(dict(actor=name, **row)); references.append(dict(actor=name, **original))
    metadata = json.loads(read(raw/'targets.json'))
    addresses = {}
    for label in LABELS:
        created = [row for row in observations if row['actor'] == label]
        for row in created:
            key = (label, row['index']); addresses[key] = (row['inode'], row['ino'])
        expected = [metadata['original'] if label == 'global' else metadata[label]]
        if any((row['setattr_method'], row['getattr_method']) != tuple(expected[0]) for row in created):
            raise ValueError('creation binding differs')
    if len(set(addresses.values())) != 9: raise ValueError('unnamed inodes alias')
    for row in observations:
        key = (row['label'], row['index'])
        if (row['inode'], row['ino']) != addresses[key]: raise ValueError('inode changed across descriptor or name publication')
        before = row['stage'] in ['created', 'received']
        expected = metadata['original'] if row['label'] == 'global' or (row['label'] == 'revoke' and not before) else metadata[row['label']]
        if [row['setattr_method'], row['getattr_method']] != expected: raise ValueError('method changed across descriptor or name publication')
        linked = row['stage'] in ['published', 'reopened', 'duplicate', 'inherited', 'cached-reopen']
        if row['nlink'] != ('1' if linked else '0') or row['link_errno'] != ('2' if row['stage'] == 'exclusive-refused' else '0'):
            raise ValueError('unnamed or exclusive inode state differs')
    events = [json.loads(line) for line in read(output/'object-session.jsonl').splitlines()]
    if any(e['errno'] for e in events): raise ValueError('tmpfile session failed')
    if [e['operations_tables'] for e in events if e['op'] == 'prepare'] != [1, 1]: raise ValueError('tmpfile table preparation differs')
    statuses = [e for e in events if e['op'] == 'status']
    if [e['code_units_alive'] for e in statuses] != [1, 1, 1, 1, 0, 0]: raise ValueError('unnamed/cached inode code lifetime differs')
    extract = raw/'extract'; extract.mkdir(exist_ok=True)
    for name, rows in [('inodes', observations), ('native', references), ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''), operations_tables=e.get('operations_tables', ''), code_units_alive=e.get('code_units_alive', '')) for e in events])]:
        with (extract/(name+'.csv')).open('w') as f:
            writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), created_inodes=9, transferred_descriptors=9,
                published_inodes=3, exclusive_refusals=3, inherited_checks=3,
                worker_calls=sum(int(r['setattr_calls'])+int(r['getattr_calls']) for r in observations),
                replacement_worker_calls=sum(int(r['setattr_calls'])+int(r['getattr_calls']) for r in observations if [r['setattr_method'], r['getattr_method']] != metadata['original']),
                native_observations=len(references), new_ebpf_admissions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'effects-reader', 'module', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    args = parser.parse_args(); source = args.source.resolve(); build = args.build.resolve(); work = args.work.resolve(); out = args.out.resolve()
    work.mkdir(exist_ok=True, parents=True); out.mkdir(exist_ok=True, parents=True)
    def run(label, argv, cwd=None):
        argv = list(map(str, argv)); q = subprocess.run(argv, cwd=cwd, capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
        if q.returncode: raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-3000:])
        return q.stdout
    for path in [Path(__file__), ROOT/'tests/inode-views/tmpfile.c', ROOT/'tests/inode-views/control.h', ROOT/'tests/inode-views/device.c']:
        (out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    observed = observer(source, build, work, out, run)
    libbpf = build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'; client = work/'tmpfile-workload'
    run('workload-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', ROOT/'tests/inode-views/tmpfile.c', '-o', client])
    versions = json.loads((args.module.parent/'versions.json').read_text())['versions']
    unit = versions[0]['translation_units'][0]
    text = Path(unit['source_file']).read_text()
    if any(Path(v['translation_units'][0]['source_file']).read_text() != text for v in versions): raise ValueError('diagnostic requires unchanged source versions')
    _, effects = compile_units(build=build, recipe=Path(unit['recipe']), units=[('original', text)], work=work, out=out, run=run)
    targets = [{e['source']: e['target'] for e in version['entries']} for version in versions]
    original = ROOTS; keep = [targets[0][root] for root in ROOTS]; revoke = [targets[1][root] for root in ROOTS]
    s = Session()
    for root in ROOTS: s.baseline(root, effects[0])
    s.execute(['/bin/busybox', 'insmod', '/rt_ramfs_versions.ko']).execute(['/bin/busybox', 'insmod', '/rt_inode_observer.ko']).execute(['/tmpfile-workload', 'mount'])
    s.spawn('receiver', ['/tmpfile-workload', 'receive', *original, *keep, *revoke, *original], ready=True, stdout='/output/receiver.csv')
    s.execute(['/tmpfile-workload', 'send', 'global', *original], stdout='/output/global.csv')
    for label, index in [('keep', 0), ('revoke', 1)]:
        bindings = [dict(function=root, replacement=targets[index][root], source=str(effects[0]), source_function=root) for root in ROOTS]
        s.link(label, bindings, backend='native', module='rt_ramfs_versions')
        s.execute(['/tmpfile-workload', 'send', label, *[targets[index][root] for root in ROOTS]], view=label, stdout='/output/'+label+'.csv')
    s.unlink('keep').revoke('revoke').unlink('revoke').status('keep').status('revoke').execute(['/tmpfile-workload', 'pinned'])
    s.execute(['/bin/busybox', 'touch', '/output/tmpfile.release'])
    s.execute(['/tmpfile-workload', 'wait', 'cached'])
    for label, methods in [('global', original), ('keep', keep), ('revoke', original)]:
        s.execute(['/tmpfile-workload', 'reopen', label, *methods], stdout='/output/reopen-'+label+'.csv')
    s.execute(['/tmpfile-workload', 'remove', 'global', 'revoke']).execute(['/tmpfile-workload', 'pinned']).status('keep').status('revoke')
    s.execute(['/tmpfile-workload', 'remove', 'keep']).execute(['/tmpfile-workload', 'unload']).status('keep', release_wait_ms=5000).status('revoke', release_wait_ms=5000)
    s.execute(['/bin/busybox', 'touch', '/output/tmpfile.finish']).join('receiver').execute(['/tmpfile-workload', 'umount']).execute(['/bin/busybox', 'rmmod', 'rt_inode_observer'])
    files = ['tmpfile-workload='+str(client), 'rt_ramfs_versions.ko='+str(args.module.resolve()), 'rt_inode_observer.ko='+str(observed)]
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
    launch = '/bin/busybox insmod /rt_inode_observer.ko\necho $? > /output/observer.rc\n/tmpfile-workload mount\necho $? > /output/mount.rc\n'
    launch += '/tmpfile-workload receive '+(' '.join(original*4))+' > /output/receiver.csv 2> /output/receiver.log &\nrt_receiver_pid=$!\n/tmpfile-workload wait listening\necho $? > /output/listening.rc\n'
    for label in LABELS:
        launch += '/tmpfile-workload send '+label+' '+(' '.join(original))+' > /output/'+label+'.csv 2> /output/'+label+'.log\necho $? > /output/'+label+'.rc\n'
    launch += '/bin/busybox touch /output/tmpfile.release\n/tmpfile-workload wait cached\necho $? > /output/cached.rc\n'
    for label in LABELS: launch += '/tmpfile-workload reopen '+label+' '+(' '.join(original))+' > /output/reopen-'+label+'.csv 2> /output/reopen-'+label+'.log\necho $? > /output/reopen-'+label+'.rc\n'
    launch += '/tmpfile-workload remove global revoke keep\necho $? > /output/remove.rc\n/bin/busybox touch /output/tmpfile.finish\nwait "$rt_receiver_pid"\necho $? > /output/receiver.rc\n/tmpfile-workload umount\necho $? > /output/umount.rc\n/bin/busybox rmmod rt_inode_observer\necho $? > /output/observer-close.rc\n'
    guest(work/'native', native, args.image.resolve(), {'tmpfile-workload': client, 'rt_inode_observer.ko': observed}, launch, 'native', memory_mib=512, timeout_seconds=600)
    # Compare actual addresses from the guest's original/replacement records.
    output = out/'session/object-link'
    addresses = {}
    for label in LABELS:
        row = next(csv.DictReader(io.StringIO(gzip.decompress((output/(label+'.csv.gz')).read_bytes()).decode())))
        addresses['original' if label == 'global' else label] = [row['setattr_method'], row['getattr_method']]
    if len({tuple(v) for v in addresses.values()}) != 3: raise ValueError('native source generations alias')
    (out/'targets.json.gz').write_bytes(gzip.compress(json.dumps(addresses).encode()))
    result = report(out); (out/'report.json').write_text(json.dumps(result, indent=2)+'\n'); print(json.dumps(result), flush=True)


if __name__ == '__main__': main()
