#!/usr/bin/env python3
"""Check exec unsharing of a signal-handler table under retained versions."""
import argparse,csv,gzip,importlib.util,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('sighand_report',Path(__file__).resolve().parents[1]/'shared-sighand-views-20261021/report.py')
previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous);base=previous.base

def report(raw,destination,additional_child_calls=(0,0),parent_extra_by_slot=((0,0),(0,0))):
 previous.report(raw,destination,grandchild_extra_calls=tuple(2+n for n in additional_child_calls),parent_extra_by_slot=parent_extra_by_slot)
 with destination.open()as stream:rows=list(csv.DictReader(stream))
 columns=list(rows[0]);transitions=checks_total=deliveries=0
 def add(**values):rows.append({key:values.get(key,'')for key in columns})
 for run in ('receipt-observed','priced-1','priced-2'):
  count=6 if run=='receipt-observed'else 161
  for arm in ('native','compiled'):
   table=lambda name:base.table(raw/run,arm,name)
   original={(int(v['sequence']),int(v['slot'])):v for v in table('shared-sighand.csv')if v['phase']=='child'}
   records=table('sighand-exec.csv');grouped={(int(v['sequence']),int(v['slot']),v['phase']):v for v in records};keys={(i,s,p)for i in range(count)for s in [0,1]for p in ['before','after']}
   assert len(records)==len(grouped)==len(keys)and set(grouped)==keys
   for sequence,slot in original:
    before=grouped[sequence,slot,'before'];after=grouped[sequence,slot,'after'];child=original[sequence,slot]
    assert before['checks']=='6'and after['checks']=='21'and before['errors']==after['errors']=='0'and before['handler_calls']==after['handler_calls']=='1'
    assert all(before[k]==after[k]==child[k]for k in ['pid','parent','pgrp','uid'])and after['pid']==after['pgrp']
   transitions+=2*count;checks_total+=54*count;deliveries+=2*count
   add(kind='exec after shared signal handlers',run=run,arm=arm,metric='parent_child_exec_transitions',value=2*count,detail='exec separates the shared handler table and resets caught dispositions; new image has fresh signal data and installs/changes/removes its own handler and stack, while parent retains the old caught handler and three pending payloads; assigned version and original UID survive')
   add(kind='exec after shared signal handlers',run=run,arm=arm,metric='new_checks',value=54*count)
   if arm=='compiled'and run=='receipt-observed':
    entries=[v for v in rows if v['metric']=='sighand_grandchild_entries'];assert len(entries)==1 and int(entries[0]['value'])==48+8*sum(additional_child_calls)+4*sum(map(sum,parent_extra_by_slot))
    add(kind='retained version calls',run=run,arm=arm,metric='sighand_exec_grandchild_entries',value=48+8*sum(additional_child_calls)+4*sum(map(sum,parent_extra_by_slot)),detail='eight selected children retain versions 3/4 and original UIDs across exec; three mmap and three munmap entries per PID cover old handler, new-image handler and private probe'if additional_child_calls==(0,0)else'eight selected children retain versions 3/4 and original UIDs across exec and subsequent child work; source calls include extra shared state')
  def normalized(arm):return sorted(tuple(v[k]for k in ['phase','sequence','slot','checks','errors','handler_calls'])for v in base.table(raw/run,arm,'sighand-exec.csv'))
  assert normalized('native')==normalized('compiled');add(kind='exec after shared signal handlers',run=run,metric='native_matching_exec_phase_records',value=4*count)
 for metric,number in [('sighand_exec_native_compiled_transitions',transitions),('sighand_exec_checks',checks_total),('sighand_exec_new_payload_deliveries',deliveries)]:add(kind='summary',metric=metric,value=number)
 receipt=json.loads(gzip.decompress((raw/'retained-sighand-report-command.json.gz').read_bytes()));assert receipt['rc']==0 and receipt['equal'];add(kind='fixture composition',metric='shared_sighand_default_report_bytes_equal',value=1)
 with destination.open('w')as stream:
  writer=csv.DictWriter(stream,columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,default=Path('results/rt-sighand-exec-views-20261021-01'));p.add_argument('--out',type=Path,default=Path(__file__).with_name('results.csv'));a=p.parse_args();report(a.raw,a.out)
