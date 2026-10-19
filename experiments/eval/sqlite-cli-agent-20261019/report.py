"""Read every completed CLI job, fixed decision and separately timed call loop."""
from pathlib import Path
import csv,gzip,importlib.util,io,json,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measurement import report as common,rows,table,table_rows

def report(raw,out,view):
 out.mkdir(parents=True,exist_ok=True);view.mkdir(parents=True,exist_ok=True);(view/'kvm').mkdir(exist_ok=True)
 source=raw/'measurement'
 for p in list((view/'kvm').iterdir()):assert p.is_symlink();p.unlink()
 archive=view/'consumed-inputs.zip'
 if not archive.exists():archive.symlink_to((source/'consumed-inputs.zip').resolve())
 with zipfile.ZipFile(source/'consumed-inputs.zip')as z:
  plan=json.loads(z.read('build/plan.json'));expected={n:z.read('build/'+n+'.sql')for n in ['scan','lookup']}
  db_hash=__import__('hashlib').sha256(z.read('build/shared.db')).hexdigest()
 assert plan['scope']=='global'and plan['evolution']['future_jobs']==5000
 for boot in sorted((source/'kvm').iterdir()):
  if not boot.is_dir()or not(boot/'controller.rc.gz').exists():continue
  assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0',boot
  (view/'kvm'/boot.name).symlink_to(boot.resolve())
 result=common(view,out);jobs=table_rows(out,'measurement-jobs');summaries=[];calls=[];pairs=[];application=[];future=[];loads=[];counts=[]
 expected_scan=('1073741824\n'+str(17*16384*16383//2+3*16384)+'|57344000\n')*8
 expected_lookup='1073741824\n'+''.join(str(((i*7919+37)%16384)*17+3)+'|3500\n'for i in range(100))
 wanted={'sqlite-scan':expected_scan.encode(),'sqlite-lookup':expected_lookup.encode()}
 for name in sorted({j['arm']for j in jobs}):
  boot=source/'kvm'/name;local=[j for j in jobs if j['arm']==name];assert len(local)==5540
  loop={};scan_count=lookup_count=ordinary_count=0
  for j in local:
   value=gzip.decompress((boot/('job-'+j['job']+'.log.gz')).read_bytes())
   if j['workload']in wanted:
    assert value==wanted[j['workload']],(name,j['job'],value[:300]);scan_count+=j['workload']=='sqlite-scan';lookup_count+=j['workload']=='sqlite-lookup'
   else:
    assert j['workload']=='ordinary-mmap';rr=list(csv.DictReader(io.StringIO(value.decode())));assert len(rr)==1;c=rr[0]
    assert c['calls']=='128'and c['checksum']=='10624'and c['clock']==plan['clock']and int(c['elapsed_ns'])>0
    loop[j['job']]=int(c['elapsed_ns'])/128;ordinary_count+=1;calls.append(dict(arm=name,job=j['job'],round=j['round'],variant=j['variant'],mapping_cycles=128,syscalls=256,ns_per_mapping_cycle=loop[j['job']],raw_calls_unit='one mmap/read/munmap cycle',**c))
  assert(scan_count,lookup_count,ordinary_count)==(5180,180,180)
  summaries.append(dict(arm=name,jobs=5540,scan_CLI_jobs=scan_count,scan_connections=8*scan_count,indexed_CLI_jobs=lookup_count,indexed_queries=100*lookup_count,ordinary_jobs=ordinary_count,ordinary_mapping_cycles=128*ordinary_count,ordinary_syscalls=256*ordinary_count,all_stdout_exact=1,database_sha256=db_hash))
  for workload in plan['workloads']:
   label=workload['name'];contrasts=[]
   for round in range(plan['rounds']):
    groups={v:[j for j in local if j['round']==str(round)and j['workload']==label and j['variant']==v and j['warmup']=='0']for v in ['native','original','proposal']}
    for i,p in enumerate(groups['proposal']):
     elapsed=lambda j:loop[j['job']]if label=='ordinary-mmap'else int(j['elapsed_ns'])
     native=min(elapsed(j)for j in groups['native'][i::plan['samples']]);original=elapsed(groups['original'][i]);proposal=elapsed(p)
     row=dict(arm=name,workload=label,round=round,sample=i,native_ns=native,original_ns=original,proposal_ns=proposal,original_over_native=original/native,proposal_over_native=proposal/native,conservative_gain=1-proposal/min(native,original),scope='128-mapping-cycle loop ns/cycle incl mmap/read/munmap/user loop/clock;256syscalls;not binding-only'if label=='ordinary-mmap'else'complete controlled CLI subprocess wall;faster matched native andunchanged body references')
     contrasts.append(row);pairs.append(row)
   assert len(contrasts)==32
   application.append(dict(arm=name,workload=label,pairs=32,original_over_native=statistics.median(c['original_over_native']for c in contrasts),proposal_over_native=statistics.median(c['proposal_over_native']for c in contrasts),conservative_gain_percent=100*statistics.median(c['conservative_gain']for c in contrasts),qualifying_wins=sum(c['conservative_gain']>=.05 for c in contrasts),scope=contrasts[0]['scope']))
  f=[j for j in local if j['round']==str(plan['rounds'])];assert len(f)==5000
  decision=next(d for d in table_rows(out,'measurement-decisions')if d['arm']==name)
  expected_variant='proposal'if decision['keep']=='1'else'native';assert all(j['workload']=='sqlite-scan'and j['variant']==expected_variant for j in f)
  future.append(dict(arm=name,keep=decision['keep'],actual_future_jobs=5000,variant=expected_variant,full_scan_connections=40000,scope='actual output-checked global selection;no per-process claim orper-job execution counter'))
  if name.startswith('native'):continue
  for p in sorted((boot/'server').glob('candidate*.load-attempts.csv.gz')):
   for row in rows(p):assert row['load_rc']=='0';loads.append(dict(arm=name,file=p.name,**row))
  p=boot/'server/call-counts.csv.gz'
  if name=='counted':
   assert p.exists();cc=rows(p);assert sum(int(c['calls'])for c in cc)>0
   counts.extend(dict(arm=name,scope='global aggregate removable counter;includes non-application entries;not individual job/PID lifetime attribution',**c)for c in cc)
 for label,data in [('functional',summaries),('call-samples',calls),('matched-pairs',pairs),('application-summary',application),('future',future),('loads',loads),('global-counts',counts)]:
  if data:table(out,label,data)
 with zipfile.ZipFile(source/'consumed-inputs.zip')as z:known=int(z.read('build/known-cost.ns'))
 guest=sum(int(r['round_ns'])for r in table_rows(out,'measurement-runs'))
 table(out,'study-cost',[dict(known_preparation_ns=known,all_primary_guest_round_ns=guest,total_measured_lower_bound_ns=known+guest,clock=plan['clock'],scope='actual recorded preparation/pilot/source command walls plusall primary controller rounds;reasoning/prior infrastructure andprimary outer VMtransport excluded unamortized')])
 return dict(**result,scan_CLI_jobs=sum(s['scan_CLI_jobs']for s in summaries),scan_connections=sum(s['scan_connections']for s in summaries),lookup_queries=sum(s['indexed_queries']for s in summaries),ordinary_mapping_cycles=sum(s['ordinary_mapping_cycles']for s in summaries),ordinary_syscalls=sum(s['ordinary_syscalls']for s in summaries))

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--view',type=Path,required=True);a=p.parse_args();print(json.dumps(report(a.raw,a.out,a.view)),flush=True)
