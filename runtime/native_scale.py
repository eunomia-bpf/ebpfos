"""Build and measure large native journal transactions through shared RT tools."""
import argparse,csv,gzip,io,json,statistics,subprocess,sys
from collections import defaultdict
from pathlib import Path
from runtime.pipeline import ROOT


def main(arguments=None):
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['base','source','pahole','libbpf','work','out','csv']:
  p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--count',type=int,default=20965)
 p.add_argument('--rounds',type=int,default=1)
 p.add_argument('--paired-stop-rounds',type=int,default=2)
 p.add_argument('--kernel-revision',default='91f9296423e3dcafacfb03f3cb4b9347f45d45b0')
 p.add_argument('--resume',action='store_true')
 a=p.parse_args(arguments)
 if a.count<1 or a.rounds<1 or a.paired_stop_rounds<0:p.error('positive count/rounds and nonnegative paired rounds required')
 w=a.work.resolve();out=a.out.resolve();w.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
 def run(label,argv,cwd=ROOT):
  argv=list(map(str,argv));q=subprocess.run(argv,cwd=cwd,capture_output=True)
  (out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr))
  print(label,q.returncode,flush=True)
  if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])
 fixture=w/'fixture'
 run('fixture',[sys.executable,ROOT/'tests/native-source/journal_fixture.py','--count',a.count,'--out',fixture])
 from runtime.native_build import compiler_command
 command=compiler_command(a.base.resolve()/'kernel/ebpfos/.native_set.o.cmd')
 if not a.resume or not (fixture/'fixture.o').exists():
  run('fixture-object',[*command,'-fno-lto','-c',fixture/'fixture.c','-o',fixture/'fixture.o'],cwd=a.base.resolve())
 image=w/'image-build/image/arch/x86/boot/bzImage'
 if not a.resume or not image.exists():
  run('image',[sys.executable,ROOT/'tools/rt.py','image','--work',w/'image-build','--out',out/'image-build',
    '--base',a.base.resolve(),'--native-set',a.source.resolve()/'include/linux/ebpfos_native_set.def',
    '--pahole',a.pahole.resolve(),'--kernel-revision',a.kernel_revision,'--native-object',fixture/'fixture.o',
    *(['--resume'] if a.resume and (w/'image-build').exists() else [])])
 run('workload',['cc','-static','-O2',ROOT/'tests/native-source/scale_workload.c','-o',w/'scale-workload'])
 run('scale',[sys.executable,ROOT/'tools/rt.py','native-link','--mode','native-comparison',
   '--sdk',ROOT/'kernel','--libbpf',a.libbpf.resolve(),'--manifest',fixture/'functions.tsv','--setup',fixture/'setup.tsv',
   '--image',image,'--work',w/'run','--out',out/'run','--workload',ROOT/'tests/native-source/scale_workload.sh',
   '--file','scale-workload='+str(w/'scale-workload'),'--rounds',a.rounds,'--paired-stop-rounds',a.paired_stop_rounds])
 report(out/'run',a.csv)


def report(directory,destination):
 root=Path(directory)/'native-link'
 def raw(name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 assert raw('controller.rc').strip()=='0' and raw('clock-before').strip()==raw('clock-after').strip()=='tsc'
 operations=list(csv.DictReader(io.StringIO(raw('transactions.csv'))))
 switches=[r for r in operations if r['step'].startswith(('switch-','paired-'))]
 assert switches and all(int(r['result'])==0 for r in switches) and int(switches[-1]['state'])==0
 assert [int(r['result']) for r in operations if r['step']=='invalid-last-member']==[-91]
 assert all(int(r['result'])==-116 and int(r['state'])==1 for r in operations if r['step']=='stale-from')
 assert [int(r['result']) for r in operations if r['step']=='close']==[0]
 checks=list(csv.DictReader(io.StringIO(raw('entry-bytes.csv'))))
 baseline={r['function']:r['actual'] for r in checks if int(r['round'])==-1};count=len(baseline)
 assert len(checks)==count*(len(switches)+1)
 for r in checks:
  assert int(r['matched'])==1
  if not int(r['generation']):assert r['actual']==baseline[r['function']]
  else:
   b=bytes.fromhex(r['actual']);assert b[0]==0xe9
   assert int(r['site'],16)+5+int.from_bytes(b[1:],'little',signed=True)==int(r['expected_target'],16)
 receipts=[json.loads(r) for r in raw('workloads.jsonl').splitlines()]
 assert len(receipts)==len(switches)+1 and all(not r.get('errno') for r in receipts)
 for window,generation in enumerate([0,*[int(r['to']) for r in switches]]):
  fields=raw('workload'+str(window)+'.stdout').strip().split(',')
  expected=count*(30007+generation*10000)+count*(count-1)//2
  assert fields==['generation',str(generation),'count',str(count),'checksum',str(expected)]
 costs=defaultdict(list)
 for generation,n,sample,calls,ns in csv.reader(io.StringIO(raw('native-cost.csv'))):
  generation,n,sample,calls,ns=map(int,[generation,n,sample,calls,ns]);assert n==count and calls==count*256 and ns>0
  costs[generation].append(ns/calls)
 assert set(costs)=={0,1,2}
 assert sum(map(len,costs.values()))==8*len(receipts)
 rows=[]
 def add(metric,value,unit,scope):rows.append([metric,value,unit,scope])
 add('canonical_image_functions',20965,'functions','original kernel denominator; fixture entries excluded')
 add('cumulative_source_unit_originals_executed',9,'functions','previous Linux source-unit runs; this scale fixture adds zero originals')
 add('whole_image_relinkable','','functions','unmeasured; fixture size is not kernel coverage')
 add('transaction_entries',count,'entries','generated native fixture; all entries checked after every switch/restore')
 add('journal_switches',len(switches),'transactions','initial and alternating paired controls; complete restoration')
 add('entry_bytes_checked',len(checks),'entries','exact native baseline and decoded direct JMP target')
 add('workload_receipts',len(receipts),'receipts','complete-unit checksum plus eight timed batches per window')
 add('benchmark_calls',count*256*sum(map(len,costs.values())),'calls','all timed batches; same per-entry checksum checked separately in every window')
 for mode in [0,1]:
  paired=[r for r in switches if r['step'].startswith('paired-')]
  durations=[int(r['end_ns'])-int(r['begin_ns']) for r in (paired or switches) if int(r['extra_stop_machine'])==mode]
  if not durations:continue
  add('switch_samples_extra_stop_'+str(mode),len(durations),'transactions','same entry count; kernel elapsed')
  add('switch_p50_extra_stop_'+str(mode),statistics.median(durations),'ns','stock batch text update; optional extra stop_machine')
  add('switch_max_extra_stop_'+str(mode),max(durations),'ns','observed sample maximum')
 for generation,values in sorted(costs.items()):
  add('call_p50_generation_'+str(generation),statistics.median(values),'ns/call','batch mean includes indirect fixture dispatch, loop and code placement; not isolated entry overhead')
  add('call_batches_generation_'+str(generation),len(values),'batches','256 passes through every entry')
 with Path(destination).open('w') as f:
  writer=csv.writer(f,lineterminator='\n');writer.writerow(['metric','value','unit','scope']);writer.writerows(rows)
 print(json.dumps(dict(entries=count,switches=len(switches),checks=len(checks))))


if __name__=='__main__':main()
