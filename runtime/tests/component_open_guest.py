"""File creation callbacks must use the table chosen for that creation."""
import csv
import errno
import json
import os
from pathlib import Path
import subprocess
import sys
from runtime.link.api import Components, ComponentVersion
from runtime.tests.component_guest import Observer


def main(mode):
    fixed = mode == 'candidate'
    checks, observations, hits, observers = [], [], [], []
    catalog = Components.open('/inputs/catalog.json')
    def check(name, value):
        checks.append(dict(check=name,passed=int(bool(value))))
        if not value: raise AssertionError(name)
    def opened(phase, name, original, selected=None):
        value, fd = 0, None
        try: fd=os.open('/mnt/open/'+name,os.O_RDONLY|os.O_CREAT,0o444)
        except OSError as error: value=error.errno
        expected = selected if fixed and selected is not None else original
        observations.append(dict(phase=phase,path=name,errno=value,desired=original if selected is None else selected,
                                 selected_method_used=int(selected is not None and value==selected)))
        check(phase,value==expected)
        return fd
    def probe(*args):
        fd=opened(*args)
        if fd is not None:os.close(fd)
    def command(*args):
        result=subprocess.run([sys.executable,'/repo/tools/rt.py','components',*map(str,args)],capture_output=True,text=True)
        with Path('/output/commands.jsonl').open('a')as f:f.write(json.dumps(dict(argv=list(map(str,args)),returncode=result.returncode,stdout=result.stdout,stderr=result.stderr))+'\n')
        check('command_status',result.returncode==0)
        return json.loads(result.stdout)
    try:
        for name,original in [('bad',errno.EIO),('leaf',errno.ENOMSG),('proxy',errno.ENOMSG)]:probe('original_'+name,name,original)
        component=catalog.get('operations:bad_file_ops')
        with ComponentVersion(component,'/inputs/linux.o')as first, ComponentVersion(component,'/inputs/linux-second.o')as second, ComponentVersion(component,'/inputs/linux-success.o')as success:
            for version in [first,second,success]:version.load()
            one,two=Observer(first,'linux-first'),Observer(second,'linux-second');observers += [one,two]
            with first.bind(scope='object')as link:
                check('linux_table_selected',link.info()['operations_ids']==[first.tables()[0]['id']])
                probe('linux_selected','bad',errno.EIO,errno.ENOSPC)
                link.update(second,expected=first)
                probe('linux_updated','bad',errno.EIO,errno.EROFS)
            probe('linux_detached','bad',errno.EIO)
            check('linux_actual_jit_calls',one.counts()==[int(fixed)] and two.counts()==[int(fixed)])
            hits += [dict(phase='linux_first',counts=one.counts()),dict(phase='linux_second',counts=two.counts())]
            one.close();two.close()
            with success.bind(scope='object')as link:
                held=opened('linux_success','bad',errno.EIO,0)
            if held is not None:os.close(held)
        leaf=catalog.get('operations:rt_open_leaf_ops');proxy=catalog.get('operations:rt_open_proxy_ops')
        common=['--catalog','/inputs/catalog.json','--component',leaf['id']]
        command('load',*common,'--object','/inputs/leaf.o','--module','component_open_fixture','--pin','/sys/fs/bpf/leaf')
        with ComponentVersion(leaf,'/sys/fs/bpf/leaf',pinned=True)as selected, ComponentVersion(proxy,'/inputs/proxy.o')as initial:
            initial.load(module='component_open_fixture')
            observer=Observer(selected,'leaf');observers.append(observer)
            group=Path('/sys/fs/cgroup/rt_open');group.mkdir()
            try:
                with initial.bind(scope='object'):
                    command('bind',*common,'--version-pin','/sys/fs/bpf/leaf','--scope','object','--cgroup',group,'--pin','/sys/fs/bpf/leaf_link')
                    (group/'cgroup.procs').write_text(str(os.getpid()))
                    probe('direct_selected','leaf',errno.ENOMSG,errno.ENOSPC)
                    probe('delegated_selected','proxy',errno.ENOMSG,errno.ENOSPC)
                    Path('/sys/fs/cgroup/cgroup.procs').write_text(str(os.getpid()))
                    probe('global_peer','leaf',errno.ENOMSG)
                    command('unlink','--link-pin','/sys/fs/bpf/leaf_link')
            finally:
                Path('/sys/fs/cgroup/cgroup.procs').write_text(str(os.getpid()));group.rmdir()
            check('direct_and_delegated_jit',observer.counts()==[2*int(fixed)])
            hits.append(dict(phase='direct_and_delegated',counts=observer.counts()));observer.close()
        command('unload',*common,'--version-pin','/sys/fs/bpf/leaf')
        check('pins_removed',not list(Path('/sys/fs/bpf').iterdir()))
    finally:
        for observer in observers:observer.close()
        for name,rows,fields in [('checks.csv',checks,['check','passed']),('observations.csv',observations,['phase','path','errno','desired','selected_method_used'])]:
            with(Path('/output')/name).open('w',newline='')as f:
                w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
        Path('/output/jit-hits.json').write_text(json.dumps(hits)+'\n')


main(sys.argv[1])
