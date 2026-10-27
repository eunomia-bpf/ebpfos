"""Native and verified members share one component object and entry link."""
import csv
import errno
import json
from pathlib import Path
import subprocess
import sys
from runtime.link.api import Components, ComponentVersion, ComponentLink
from runtime.tests.component_guest import Observer, probe, CASES


def main(mode):
    observations, checks, observers, calls = [], [], [], []
    def check(name, condition):
        checks.append(dict(check=name, passed=int(bool(condition))))
        if not condition:raise AssertionError(name)
    def observe(phase):
        for a,b in CASES:
            x,y = probe(a,b)
            observations.append(dict(phase=phase,a=a,b=b,first=x,second=y))
            check(phase, (x,y) == (a+1,b+2))
    def command(*args):
        process = subprocess.run([sys.executable,'/repo/tools/rt.py','components',*map(str,args)],capture_output=True,text=True)
        with Path('/output/commands.jsonl').open('a')as f:f.write(json.dumps(dict(argv=list(map(str,args)),returncode=process.returncode,stdout=process.stdout,stderr=process.stderr))+'\n')
        check('command_status', process.returncode == 0)
        return json.loads(process.stdout)
    try:
        observe('native_original')
        if mode == 'oracle':return
        component = Components.open('/inputs/catalog.json.gz').get('operations:rt_component_operations')
        with ComponentVersion(component,'/inputs/native.o')as native, \
             ComponentVersion(component,'/inputs/mixed.o')as mixed, \
             ComponentVersion(component,'/inputs/same.o')as verified:
            native.load().pin('/sys/fs/bpf/native_version')
            mixed.load(logs='/output/mixed-logs').pin('/sys/fs/bpf/mixed_version')
            verified.load(logs='/output/verified-logs')
            check('native_types', all(p['type_name']=='native' and p['staged'] for p in native.programs()))
            check('mixed_types', [p['staged']for p in mixed.programs()]==[True,False])
            check('verified_types', all(p['type_name']=='tracing' and not p['staged']for p in verified.programs()))
            listing = subprocess.run(['/bpftool','-j','prog','show'],capture_output=True,text=True)
            Path('/output/active-programs.json').write_text(listing.stdout)
            check('listed_native_staged', listing.returncode == 0 and sum(p.get('staged',False) for p in json.loads(listing.stdout)) == 3)
            first = Observer(native,'resident-native',native_module='component_native_fixture')
            second = Observer(mixed,'mixed',native_module='component_native_fixture')
            third = Observer(verified,'verified')
            observers += [first,second,third]
            check('unlinked_not_called', first.counts()==second.counts()==third.counts()==[0,0])
            observe('loaded_unselected')
            with native.link(module='component_fixture')as link:
                observe('linked_native')
                check('native_actual_calls', first.counts()==[5,5])
                check('native_ids', [m['program_id']for m in link.info()['members']]==[p['id']for p in native.programs()])
                link.update(mixed,expected=native)
                observe('linked_mixed')
                check('native_b_stopped', first.counts()==[10,5])
                check('mixed_actual_calls', second.counts()==[10,5])
                try:link.update(native,expected=native)
                except OSError as error:check('stale_errno',error.errno==errno.EPERM)
                else:raise AssertionError('stale update succeeded')
                link.update(verified,expected=mixed)
                observe('linked_verified')
                check('native_stopped',first.counts()==[10,5])
                check('verified_actual_calls',third.counts()==[5,5])
            observe('final_close_restored')
            check('native_not_reentered',first.counts()==[10,5])
            calls += [dict(phase='native_provider',counts=first.counts()),dict(phase='mixed_bpf',counts=[second.counts()[1]]),dict(phase='verified_bpf',counts=third.counts())]
            for observer in observers:observer.close()
            common=['--catalog','/inputs/catalog.json.gz','--component','operations:rt_component_operations']
            command('load',*common,'--object','/inputs/native.o','--pin','/sys/fs/bpf/cli_native')
            listed=command('list',*common,'--version-pin','/sys/fs/bpf/cli_native')
            check('command_counts_staged',sum(p['staged']for p in listed['programs'])==listed['staged_native']==2)
            check('command_native_types',all(p['type_name']=='native'for p in listed['programs']))
            with ComponentVersion(component,'/sys/fs/bpf/cli_native',pinned=True)as reopened:
                measured=Observer(reopened,'command-native',native_module='component_native_fixture');observers.append(measured)
                command('link',*common,'--version-pin','/sys/fs/bpf/cli_native','--pin','/sys/fs/bpf/cli_link','--module','component_fixture')
                observe('command_native')
                command('update',*common,'--version-pin','/sys/fs/bpf/mixed_version','--link-pin','/sys/fs/bpf/cli_link','--expected-version-pin','/sys/fs/bpf/cli_native')
                observe('command_mixed')
                check('command_native_calls',measured.counts()==[10,5])
                command('unlink','--link-pin','/sys/fs/bpf/cli_link')
                observe('command_restored')
                check('command_native_stopped',measured.counts()==[10,5])
                calls.append(dict(phase='command_native_provider',counts=measured.counts()));measured.close()
            for pin in ['native_version','mixed_version','cli_native']:command('unload',*common,'--version-pin','/sys/fs/bpf/'+pin)
        check('pins_removed', not list(Path('/sys/fs/bpf').iterdir()))
        process=subprocess.run(['/bpftool','-j','prog','show'],capture_output=True,text=True)
        Path('/output/programs.json').write_text(process.stdout)
        Path('/output/bpftool.stderr').write_text(process.stderr)
        check('bpftool_status', process.returncode==0)
    finally:
        for observer in observers:observer.close()
        for name,fields,rows in [('checks.csv',['check','passed'],checks),('observations.csv',['phase','a','b','first','second'],observations)]:
            with (Path('/output')/name).open('w',newline='')as f:
                writer=csv.DictWriter(f,fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
        Path('/output/call-hits.json').write_text(json.dumps(calls)+'\n')


main(sys.argv[1])
