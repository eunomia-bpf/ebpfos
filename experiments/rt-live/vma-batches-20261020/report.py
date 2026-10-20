#!/usr/bin/env python3
"""Keep real mapping/query calls separate from admission and early coverage gaps."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path


def report(raw,destination):
    rows=[]
    def read(name):return gzip.decompress((raw/name).read_bytes()).decode()
    def table(name):return list(csv.DictReader(io.StringIO(read(name))))
    def add(check,value,unit,evidence):rows.append((check,value,unit,str(raw/evidence)))
    name='prepare-three/functions.json.gz';prepared=json.loads(read(name));assert len(prepared)==3
    targets={'vma_needs_dirty_tracking','vma_wants_writenotify'}
    for v in prepared:
        add(v['function'],v['status'],'preparation_status',name)
        if v['function']in targets:assert v['status']=='emitted'
        else:assert v['function']=='check_vma_flags'and v['reason']=='image-link: 7'
    name='prepare-three/11871/image-link.log.gz'
    assert 'unmatched source storage type 54422 task_struct'in read(name)
    add('check_vma_flags','source task_struct layout does not bind','refusal_before_verification',name)
    name='guest/compiled/session-0/call-counts.csv.gz';early=table(name)
    for function,expected in [('vma_needs_dirty_tracking',0),('vma_wants_writenotify',900)]:
        count=sum(int(v['calls'])for v in early if v['function']==function);assert count==expected
        add('mapping_only_'+function,count,'observed_published_entry_calls',name)
    name='guest-uptr/native/launch.rc.gz';assert read(name).strip()=='17'
    add('initial_user_pointer_fixture',17,'native_launch_rc_before_publication',name)
    name='guest-uptr/native-serial.log.gz';assert 'deny case 1 result -14 errno 14'in read(name)
    add('initial_user_pointer_fixture','-EFAULT (-14), errno EFAULT (14)','libbpf_result_not_raw_syscall_result',name)
    root='guest-uptr-fixed/'
    name=root+'compiled/session-0/commands.jsonl.gz';replies=[json.loads(line)for line in read(name).splitlines()]
    assert len(replies)==12 and all(v['errno']==0 for v in replies)
    assert [len(replies[i]['active'])for i in (0,2,6,7,11)]==[2,4,0,4,0]
    for i in (0,2,6,7,11):add('command_'+str(i)+'_'+replies[i]['op'],len(replies[i]['active']),'active_bindings',name)
    assert {v['function']for v in replies[2]['functions']}==targets
    assert all(v['applied']and v['stage']=='current_image_verified'for v in replies[2]['functions'])
    add('new_names_published',2,'functions',name)
    for i in (1,3,4,5,8,9,10):assert replies[i]['children_drained']and replies[i]['differential']['equal']
    name=root+'differential.json.gz';diffs=json.loads(read(name));assert len(diffs)==7 and all(v['equal']for v in diffs)
    add('separate_native_boot_differentials',7,'files',name)
    vmas=read(root+'native/vmas.csv.gz');cases=table(root+'native/vmas.csv.gz');assert len(cases)==80
    assert all(v['transfer']==v['denied']==v['write_fault']=='1'for v in cases)
    assert {v['offset']for v in cases}=={'0','4096'}
    uptr=read(root+'native/uptr.csv.gz');pins=table(root+'native/uptr.csv.gz');assert len(pins)==120
    assert sum(int(v['accepted'])for v in pins)==40 and sum(int(v['rejected'])for v in pins)==80
    assert {v['backing']for v in pins}=={'0','1','2','3','4'}
    for phase in ('first','restored'):
        name=root+'compiled/'+phase+'.csv.gz';assert read(name)==vmas
        add(phase,80,'mapping_permission_transfer_cases',name)
        add(phase,80,'expected_SIGSEGV_write_checks',name)
        name=root+'compiled/uptr-'+phase+'.csv.gz';assert read(name)==uptr
        add(phase,40,'successful_long_term_write_pins',name)
        add(phase,80,'expected_EFAULT_permission_refusals',name)
    name=root+'compiled/session-0/sample-attachments.csv.gz';assert len(table(name))==4 and all(v['rc']=='0'for v in table(name))
    name=root+'compiled/session-0/call-counts.csv.gz';counts=table(name)
    for function,expected in [('vma_needs_dirty_tracking',224),('vma_wants_writenotify',1150),('__x64_sys_getuid',771),('__x64_sys_geteuid',771)]:
        calls=sum(int(v['calls'])for v in counts if v['function']==function);assert calls==expected
        add(function,calls,'observed_published_entry_calls',name)
    name=root+'compiled/session-0/call-counts-pid.csv.gz';counts=table(name)
    for i,function,minimum in [(3,'vma_wants_writenotify',320),(8,'vma_wants_writenotify',320),(4,'vma_needs_dirty_tracking',32),(9,'vma_needs_dirty_tracking',32)]:
        calls=sum(int(v['calls'])for v in counts if v['function']==function and int(v['pid'])==replies[i]['pid'])
        assert calls>=minimum
        add('command_'+str(i)+'_'+function,calls,'actual_workload_process_calls',name)
    name=root+'compiled/session-0/link-journal.csv.gz';journal=table(name)
    assert all(v['transport_rc']==v['result']=='0'for v in journal)
    assert len([v for v in journal if v['step'].startswith('close-')])==4
    add('closed_component_descriptors',4,'descriptors',name)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with destination.open('w')as stream:
        writer=csv.writer(stream,lineterminator='\n');writer.writerow(('check','value','unit','evidence'));writer.writerows(rows)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--raw',type=Path,default=Path('results/rt-vma-batches-20261020-01'))
    p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'))
    a=p.parse_args();report(a.raw,a.out)
