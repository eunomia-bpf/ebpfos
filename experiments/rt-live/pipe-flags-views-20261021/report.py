#!/usr/bin/env python3
"""Check shared pipe status flags and private descriptor flags under retained versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('sighand_exec_report',Path(__file__).resolve().parents[1]/'sighand-exec-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,child_extra_calls=(0,0),parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,additional_child_calls=(1,1),parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);children_total=checks_total=words_total=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   parents={(int(v['sequence']),int(v['slot'])):v for v in table('sighand-exec.csv')if v['phase']=='after'}
   records=table('pipe-flags.csv');grouped={(int(v['sequence']),int(v['slot']),v['phase']):v for v in records};keys={(i,s,p)for i in range(count)for s in [0,1]for p in ['parent','child']}
   assert len(records)==len(grouped)==len(keys)and set(grouped)==keys
   for sequence,slot in parents:
    original=parents[sequence,slot];parent=grouped[sequence,slot,'parent'];child=grouped[sequence,slot,'child']
    assert parent['checks']=='24'and child['checks']=='18'and parent['errors']==child['errors']=='0'
    assert parent['pid']==parent['parent']==child['parent']==original['pid']and parent['pgrp']==original['pgrp']
    assert parent['child']==child['pid']==child['pgrp']and child['pid']!=parent['pid']and child['child']=='0'
    assert parent['uid']==child['uid']==original['uid']and int(parent['value'])==int(child['value'])==100000*(sequence+1)+slot+523000
   children_total+=2*count;checks_total+=84*count;words_total+=16*count
   add(kind='shared pipe status after exec',run=run,arm=arm,metric='fork_children_drained',value=2*count,detail='child sets shared O_NONBLOCK and private FD_CLOEXEC; parent observes EAGAIN on empty read but retains its descriptor flag; parent restores shared blocking status and child sees it while keeping FD_CLOEXEC; child closes preserve parent descriptors; ordered messages and shared mapping checked')
   add(kind='shared pipe status after exec',run=run,arm=arm,metric='new_checks',value=84*count)
   if arm=='compiled'and run=='receipt-observed':
    counts=table('session-0/call-counts-pid.csv');uids=table('uid-counts.csv');slots={v['slot']:(v['function'],int(v['version']))for v in table('session-0/sample-attachments.csv')if v['rc']=='0'}
    credentials={(int(v['sequence']),int(v['slot'])):v for v in table('concurrent-parents.csv')};policies={(v['pid'],int(v['sequence'])):int(v['version'])for g in range(2)for v in table(f'applications-{g}.csv')};selected=entries=0
    for sequence,slot in parents:
     ancestor=credentials[sequence,slot];child=grouped[sequence,slot,'child'];wanted={0:0,1:3,2:4}[policies.get((ancestor['pgrp'],sequence),0)];actual=[v for v in counts if v['pid']==child['pid']];uid_actual=[v for v in uids if v['pid']==child['pid']]
     if not wanted:assert not actual and not uid_actual;continue
     assert {int(v['version'])for v in actual}=={wanted}and all(v['tgid']==child['pid']for v in actual)
     assert {slots[v['slot']]for v in uid_actual}=={('__x64_sys_mmap',wanted),('__x64_sys_munmap',wanted)}and all(v['tgid']==child['pid']and v['uid']==child['uid']for v in uid_actual)
     for function,extra in zip(['__x64_sys_mmap','__x64_sys_munmap'],child_extra_calls):
      calls=sum(int(v['calls'])for v in actual if v['function']==function);assert calls==1+extra and calls==sum(int(v['calls'])for v in uid_actual if slots[v['slot']]==(function,wanted));entries+=calls
     selected+=1
    assert selected==8 and entries==16+8*sum(child_extra_calls)
    add(kind='retained version calls',run=run,arm=arm,metric='pipe_flags_selected_children',value=selected)
    add(kind='retained version calls',run=run,arm=arm,metric='pipe_flags_child_entries',value=entries,detail='new process groups retain versions 3/4 and original UIDs; exactly one mmap and one munmap per selected child'if child_extra_calls==(0,0)else'new process groups retain versions 3/4 and original UIDs through additional child work; entries include both address spaces')
  def normalized(arm):return sorted(tuple(v[k]for k in ['phase','sequence','slot','checks','errors','value'])for v in base.table(raw/run,arm,'pipe-flags.csv'))
  assert normalized('native')==normalized('compiled');add(kind='shared pipe status after exec',run=run,metric='native_matching_pipe_flag_phase_records',value=4*count)
 for metric,number in [('pipe_flags_native_compiled_children',children_total),('pipe_flags_checks',checks_total),('pipe_flags_ordered_words',words_total)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-sighandexec-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='sighand_exec_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-pipe-flags-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
