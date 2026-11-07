#!/usr/bin/env python3
"""Read the stopped application baseline; refuse any paired performance credit."""
from pathlib import Path
import argparse,csv,gzip,io,json,tarfile
HERE=Path(__file__).resolve().parent
PLANNED=['native-before','compiled-forward','compiled-reverse','native-after','counted']
def rows(b):return list(csv.DictReader(io.StringIO(b.decode())))
def table(out,name,data):
 with(out/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
 assert(out/(name+'.csv')).stat().st_size<=1000000

def extract(raw,out):
 out.mkdir(parents=True,exist_ok=True);jobs=[];selections=[];arms=[];admitted=[];failures=[];image=None
 for arm in PLANNED:
  archive=raw/'kvm'/(arm+'-output.tar.gz')
  if not archive.exists():
   arms.append(dict(arm=arm,ran=False,controller_rc='',jobs=0,failed_jobs=0,complete=False,graph_admissions=0,graph_release_checks=0,pricing=False));continue
  with tarfile.open(archive)as t:data={m.name.removeprefix('./'):t.extractfile(m).read()for m in t if m.isfile()}
  for name,b in data.items():assert gzip.decompress((raw/'kvm'/arm/(name+'.gz')).read_bytes())==b
  assert data['clock-before'].strip()==data['clock-after'].strip()==b'tsc'
  command=json.loads(gzip.decompress((raw/'kvm'/(arm+'-command.json.gz')).read_bytes()));argv=command['argv'];assert '-enable-kvm'in argv and argv[argv.index('-m')+1]=='2048'and argv[argv.index('-smp')+1]=='4'
  if image is None:image=command['argv'][command['argv'].index('-kernel')+1]
  assert image==command['argv'][command['argv'].index('-kernel')+1]
  j=sum([rows(data[f'jobs-g{g}.csv'])for g in range(2)],[]);s=sum([rows(data[f'selection-g{g}.csv'])for g in range(2)],[]);ads=rows(data.get('admission.csv',b''));released=rows(data.get('released.csv',b''))
  rc=int(data['controller.rc']);bad=[r for r in j if r['result']!='0'or r['output_equal']!='1'];complete=rc==0 and len(j)==90
  for row in j:
   begin,end,dt=map(int,[row['begin_ns'],row['end_ns'],row['elapsed_ns']]);assert 0<begin<end and dt==end-begin
   kind=['file','pipe','exec'].index(row['kind']);name=f"g{row['group']}-p{row['phase']}-k{kind}-r{row['repeat']}.log";equal=data[name]==(row['kind']+'-ok\n').encode();assert equal==(row['output_equal']=='1')
   jobs.append(dict(arm=arm,pricing=False,**row))
  selections.extend(dict(arm=arm,**row)for row in s)
  for a in ads:
   log=data[f"v{a['version']}-f{int(a['slot'])%16}.verifier"]
   assert a['load_rc']=='0'and min(int(a[k])for k in ['compiled_id','native_id','target'])>0
   assert ("('"+a['function']+"') is safe for any args that match its prototype").encode()in log and b'limit 1000000'in log
   admitted.append(dict(arm=arm,**a,actual_entry_witness='unmeasured',release_checked=False))
  if arm=='native-before':assert rc==0 and len(j)==90 and not bad and not ads
  if arm=='compiled-forward':
   assert rc==7 and len(ads)==20 and len(bad)==1 and not released,'failure scope changed'
   assert b'sort['in data['kernel.log']and b'segfault at 0'in data['kernel.log'],'actual sort fault absent'
   failed=bad[0];assert failed['kind']=='pipe'and failed['phase']=='0'and failed['copy']=='-1','failure was not in the native phase'
   later=[int(x['begin_ns'])for x in s if int(x['copy'])>=0];assert later and int(failed['end_ns'])<min(later),'failure followed a compiled selection'
   failures.append(dict(arm=arm,group=failed['group'],pid=failed['pid'],phase=0,selected_copy=-1,kind='pipe',repeat=failed['repeat'],result=failed['result'],output_equal=False,diagnostic='BusyBox sort user segfault at 0; root cause unknown',before_first_compiled_selection=True,compiler_rejection=False,matched_pricing=False))
  arms.append(dict(arm=arm,ran=True,controller_rc=rc,jobs=len(j),failed_jobs=len(bad),complete=complete,graph_admissions=len(ads),graph_release_checks=len(released),pricing=False))
 assert len(failures)==1 and len(admitted)==20
 for name,data in [('arms',arms),('jobs',jobs),('selections',selections),('admissions',admitted),('failures',failures)]:table(out,name,data)
 metrics=dict(planned_boots=5,actual_boots=2,initial_setup_failed_boots=1,native_complete_jobs=90,resident_boot_saved_jobs=sum(r['arm']=='compiled-forward'for r in jobs),failed_jobs=1,admitted_graphs=20,entry_witnesses='unmeasured',new_linked_names=0,matched_cost_comparisons=0,acceptance='failed; native-path workload fault')
 table(out,'summary',[dict(metric=k,value=v)for k,v in metrics.items()]);return metrics
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();print(json.dumps(extract(a.raw,a.out)))
