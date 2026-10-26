"""Exercise real ramfs inode state, aliases and cached-object code lifetime."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import subprocess
from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.sdk import sdk_includes
from runtime.link.source_module import build_versions
from runtime.process.inode_check import observer
from tools.kvm_guest import guest

ACTORS = {'global':6, 'cache':6, 'cached':2, 'first':6, 'cross':2, 'second':6, 'retained':2, 'revoked':2}


def native_reference(work,out,image,client,manager,observed):
    launch='/bin/busybox insmod /rt_inode_observer.ko\necho $? > /output/observer.rc\n/ramfs-workload mount\necho $? > /output/mount.rc\n'
    for actor,action,label in [('global','create','G'),('cache','create','C'),('cached','reopen','C'),('first','create','A'),('cross','reopen','A'),('second','create','B'),('retained','reopen','A'),('revoked','reopen','B')]:
        launch+=f'/ramfs-workload {action} {label} simple_setattr simple_getattr > /output/{actor}.csv 2> /output/{actor}.log\necho $? > /output/{actor}.rc\n'
        if actor=='cached':launch+='/ramfs-workload remove C\necho $? > /output/remove.rc\n'
    launch+='/ramfs-workload umount\necho $? > /output/umount.rc\n/bin/busybox rmmod rt_inode_observer\necho $? > /output/observer-close.rc\n'
    guest(work,out,image,{'ramfs-workload':client,'manager.o':manager,'rt_inode_observer.ko':observed},launch,'native',memory_mib=512,timeout_seconds=120)


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name+'.gz').read_bytes()).decode()
    for phase in ['observer','mount','remove','umount','observer-close']:
        if read(raw/'native/native'/(phase+'.rc')).strip()!='0':raise ValueError('native ramfs setup/cleanup failed: '+phase)
    rows=[];native_rows=[];inodes={}
    for actor,count in ACTORS.items():
        values=list(csv.DictReader(io.StringIO(read(raw/'session/object-link'/(actor+'.csv')))))
        native=list(csv.DictReader(io.StringIO(read(raw/'native/native'/(actor+'.csv')))))
        if len(values)!=count or len(native)!=count or read(raw/'native/native'/(actor+'.rc')).strip()!='0':
            raise ValueError('incomplete ramfs observation: '+actor)
        for row,original in zip(values,native):
            if any(row[key]!=expected for key,expected in [('size','31'),('setattr_calls','64'),('getattr_calls','64'),('errors','0'),('has_mm','0')]):
                raise ValueError('ramfs worker result differs: '+actor)
            keys=[key for key in original if key not in ('setattr_method','getattr_method','inode')]
            if any(row[key]!=original[key] for key in keys):raise ValueError('native ramfs comparison differs: '+actor)
            rows.append(dict(actor=actor,**row));native_rows.append(dict(actor=actor,**original))
        if len({row['inode'] for row in values})!=1:raise ValueError('alias inode identity differs: '+actor)
        inodes[actor]=values[0]['inode']
    if inodes['cache']!=inodes['cached'] or len({inodes[k] for k in ['first','cross','retained']})!=1 or inodes['second']!=inodes['revoked']:
        raise ValueError('cached inode changed after reopening')
    if len({inodes[k] for k in ['global','first','second']})!=3:raise ValueError('distinct live files share an inode')
    events=[json.loads(line) for line in read(raw/'session/object-link/object-session.jsonl').splitlines()]
    prepared=[event for event in events if event['op']=='prepare']
    if len(prepared)!=3 or any(event['errno'] or event['operations_tables']!=1 for event in prepared):
        raise ValueError('ramfs table was not prepared for each view')
    statuses=[event for event in events if event['op']=='status']
    if [event['code_units_alive'] for event in statuses]!=[1,0,1,1,0,0]:raise ValueError('ramfs code lifetime differs')
    out=raw/'extract';out.mkdir(exist_ok=True)
    for name,values in [('inodes',rows),('native',native_rows),('sessions',[dict(step=e['step'],op=e['op'],errno=e['errno'],operations_tables=e.get('operations_tables',''),code_units_alive=e.get('code_units_alive',''),compared_versions=e.get('compared_versions','')) for e in events])]:
        with (out/(name+'.csv')).open('w') as f:
            writer=csv.DictWriter(f,fieldnames=values[0],lineterminator='\n');writer.writeheader();writer.writerows(values)
    return dict(operations=len(events),observations=len(rows),worker_calls=sum(int(r['setattr_calls'])+int(r['getattr_calls']) for r in rows),native_observations=len(native_rows),native_replacement_bodies=4)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['source','build','image','native-image','native-observer','binding-ir','work','out','effects-reader']:
        p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args();source=args.source.resolve();build=args.build.resolve()
    work=args.work.resolve();out=args.out.resolve();work.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    def run(label,argv,cwd=None):
        argv=list(map(str,argv));r=subprocess.run(argv,cwd=cwd,capture_output=True)
        (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
        if r.returncode:raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-2500:])
        return r.stdout
    for path in [Path(__file__),*(ROOT/'tests/inode-views').iterdir()]:
        if path.is_file():(out/(path.name+'.gz')).write_bytes(gzip.compress(path.read_bytes()))
    observed=observer(source,build,work,out,run)
    includes=sdk_includes(source,work,run);libbpf=build/'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    run('workload-build',['clang-18','-O2','-static','-I'+str(ROOT),*includes,ROOT/'tests/inode-views/ramfs.c',libbpf,'-lelf','-lz','-lzstd','-o',work/'ramfs-workload'])
    text=(source/'fs/libfs.c').read_text();roots=['simple_setattr','simple_getattr']
    module,versions,effects=build_versions(source_tree=source,build=build,recipe=build/'fs/.libfs.o.cmd',root=roots,module='rt_ramfs_versions',units=[('linux-first',text),('linux-second',text)],work=work,out=out,run=run,pahole='pahole')
    targets=[{entry['source']:entry['target'] for entry in version['entries']} for version in versions]
    def bindings(index):
        return [dict(function=root,replacement=targets[index][root],source=str(effects[index]),source_function=root) for root in roots]
    original=['simple_setattr','simple_getattr'];first=[targets[0][root] for root in roots];second=[targets[1][root] for root in roots]
    s=Session()
    for root in roots:s.baseline(root,effects[0])
    s.execute(['/bin/busybox','insmod','/rt_ramfs_versions.ko']).execute(['/bin/busybox','insmod','/rt_inode_observer.ko'])
    s.execute(['/ramfs-workload','mount']).execute(['/ramfs-workload','create','G',*original],stdout='/output/global.csv')
    s.link('cache',bindings(0),backend='native',module='rt_ramfs_versions').select('cache')
    s.execute(['/ramfs-workload','create','C',*first],stdout='/output/cache.csv').select().unlink('cache').status('cache')
    s.execute(['/ramfs-workload','pinned']).execute(['/ramfs-workload','reopen','C',*first],stdout='/output/cached.csv')
    s.execute(['/ramfs-workload','remove','C']).execute(['/ramfs-workload','unload']).status('cache',release_wait_ms=5000)
    s.execute(['/bin/busybox','insmod','/rt_ramfs_versions.ko'])
    s.link('first',bindings(0),backend='native',module='rt_ramfs_versions').link('second',bindings(1),backend='native',module='rt_ramfs_versions')
    s.select('first').execute(['/ramfs-workload','create','A',*first],stdout='/output/first.csv')
    s.select('second').execute(['/ramfs-workload','reopen','A',*first],stdout='/output/cross.csv')
    s.execute(['/ramfs-workload','create','B',*second],stdout='/output/second.csv').select()
    s.unlink('first').revoke('second').unlink('second').status('first').status('second').execute(['/ramfs-workload','pinned'])
    s.execute(['/ramfs-workload','reopen','A',*first],stdout='/output/retained.csv')
    s.execute(['/ramfs-workload','reopen','B',*original],stdout='/output/revoked.csv')
    s.execute(['/ramfs-workload','umount']).execute(['/ramfs-workload','unload']).status('first',release_wait_ms=5000).status('second',release_wait_ms=5000)
    s.execute(['/bin/busybox','rmmod','rt_inode_observer'])
    s.run(work=work/'session',out=out/'session',sdk=source,image=args.image.resolve(),libbpf=libbpf,binding_ir=args.binding_ir.resolve(),effects_reader=args.effects_reader.resolve(),differential_effects=True,mode='native-comparison',file=['ramfs-workload='+str(work/'ramfs-workload'),'rt_ramfs_versions.ko='+str(module/'rt_ramfs_versions.ko'),'rt_inode_observer.ko='+str(observed)])
    native=out/'native';native.mkdir(exist_ok=True)
    native_reference(work/'native',native,args.native_image.resolve(),work/'ramfs-workload',work/'session/manager.o',args.native_observer.resolve())
    print(json.dumps(report(out)))


if __name__=='__main__':main()
