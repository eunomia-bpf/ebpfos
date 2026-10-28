"""Entry programs call private global or static members in a real guest."""
import csv
import ctypes as C
import errno
import json
from pathlib import Path
import subprocess
import sys

from runtime.link.api import Components, ComponentVersion
from runtime.tests.component_guest import Observer, probe, CASES


def main():
    catalog = Components.open('/inputs/catalog.json.gz')
    component = catalog.list()[0]
    checks, observations, counters = [], [], []
    def check(name, value):
        checks.append(dict(check=name, passed=int(bool(value))))
        if not value: raise AssertionError(name)
    def observe(phase, step):
        for a, b in CASES:
            values = probe(a,b)
            observations.append(dict(phase=phase,a=a,b=b,first=values[0],second=values[1]))
            check(phase,values==(a+step,b+step+1))
    def command(*args):
        p = subprocess.run([sys.executable,'/repo/tools/rt.py','components',*map(str,args)],capture_output=True,text=True)
        with Path('/output/commands.jsonl').open('a') as f:f.write(json.dumps(dict(argv=list(map(str,args)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr))+'\n')
        check('command',p.returncode==0)
        return json.loads(p.stdout)
    try:
        observe('native',1)
        with ComponentVersion(component,'/inputs/native.o') as native:
            native.load().pin('/sys/fs/bpf/native')
            check('native_entry_programs',len(native.programs())==2)
            check('native_members_counted',native.verification()['native_members']==3)
            with ComponentVersion(component,'/sys/fs/bpf/native',pinned=True) as reopened:
                check('native_modes_reopened',reopened.verification()==native.verification())
            native.unpin('/sys/fs/bpf/native')
        compatibility=dict(component,members=component['entry_points'])
        with ComponentVersion(compatibility,'/inputs/compat.o') as old:
            old.load().pin('/sys/fs/bpf/compat')
            Path('/sys/fs/bpf/compat/members').unlink()
            with ComponentVersion(compatibility,'/sys/fs/bpf/compat',pinned=True) as reopened:
                check('old_pin_global_count',reopened.verification()['global_members']==2)
                check('old_pin_static_count',reopened.verification()['static_members']==0)
            lib=C.CDLL('/libcomponent.so')
            lib.bpf_map_create.argtypes=[C.c_int,C.c_char_p,C.c_uint32,C.c_uint32,C.c_uint32,C.c_void_p]
            lib.bpf_obj_pin.argtypes=[C.c_int,C.c_char_p]
            fd=lib.bpf_map_create(2,b'wrong_modes',4,8,2,None)
            check('wrong_metadata_created',fd>=0)
            try:check('wrong_metadata_pinned',lib.bpf_obj_pin(fd,b'/sys/fs/bpf/compat/members')==0)
            finally: __import__('os').close(fd)
            try:ComponentVersion(compatibility,'/sys/fs/bpf/compat',pinned=True)
            except OSError as error:check('wrong_metadata_size_refused',error.errno==errno.EINVAL)
            else:raise AssertionError('wrong-sized metadata accepted')
            old.unpin('/sys/fs/bpf/compat')
        try:ComponentVersion(component,'/inputs/legacy.o')
        except OSError as error:check('program_per_member_refused',error.errno==errno.E2BIG)
        else:raise AssertionError('legacy object accepted')
        with ComponentVersion(component,'/inputs/global.o') as first, \
             ComponentVersion(component,'/inputs/changed.o') as second, \
             ComponentVersion(component,'/inputs/static.o') as fallback:
            for name,version in [('global',first),('changed',second),('static',fallback)]:
                version.load(logs='/output/'+name+'-logs')
                counts=version.verification();counters.append(dict(version=name,**counts))
                check(name+'_entries',len(version.programs())==2 and counts['members']==3)
                check(name+'_static_count',counts['static_members']==int(name=='static'))
                check(name+'_global_count',counts['global_members']==3-int(name=='static'))
            first.pin('/sys/fs/bpf/version')
            with ComponentVersion(component,'/sys/fs/bpf/version',pinned=True) as reopened:
                check('reopened_modes',reopened.verification()==first.verification())
                check('reopened_programs',[p['id']for p in reopened.programs()]==[p['id']for p in first.programs()])
            one,two=Observer(first,'first'),Observer(second,'second')
            try:
                with first.link(module='component_fixture') as link:
                    check('entry_count',link.info()['count']==2)
                    observe('first',1)
                    link.update(second,expected=first);observe('changed',11)
                    check('first_jit',one.counts()==[5,5]);check('changed_jit',two.counts()==[5,5])
                    link.update(fallback,expected=second);observe('static_fallback',1)
                observe('detached',1)
                Path('/output/jit-hits.json').write_text(json.dumps([one.counts(),two.counts()])+'\n')
            finally:one.close();two.close()
            first.unpin('/sys/fs/bpf/version')
        common=['--catalog','/inputs/catalog.json.gz','--component',component['id']]
        loaded=command('load',*common,'--object','/inputs/changed.o','--pin','/sys/fs/bpf/cli')
        check('cli_program_count',len(loaded['programs'])==2)
        check('cli_static_count',loaded['verification']['static_members']==0)
        listed=command('list',*common,'--version-pin','/sys/fs/bpf/cli')
        check('cli_modes_reopen',loaded['verification']==listed['verification'])
        command('link',*common,'--version-pin','/sys/fs/bpf/cli','--module','component_fixture','--pin','/sys/fs/bpf/link')
        observe('command',11)
        command('unlink','--link-pin','/sys/fs/bpf/link');observe('command_detached',1)
        command('unload',*common,'--version-pin','/sys/fs/bpf/cli')
        check('pins_removed',not list(Path('/sys/fs/bpf').iterdir()))
    finally:
        for name,rows,fields in [('checks.csv',checks,['check','passed']),
                                ('observations.csv',observations,['phase','a','b','first','second'])]:
            with(Path('/output')/name).open('w',newline='')as f:
                w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
        Path('/output/verification.json').write_text(json.dumps(counters,indent=2)+'\n')


main()
