"""One five-pair real build cohort; each pair's two arms share a guest and cgroup."""
import argparse,gzip,json,re,shutil,statistics,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT));HERE=Path(__file__).resolve().parent
from experiments.perf.attribution.applications import SETUP,python_runtime_files,runtime_dependencies
from experiments.perf.attribution.compilation import DISK_SETUP,stage_files,disk_args
from experiments.perf.realtime.run import execute
from runtime.measure.host_contention import contention_metrics
from tools.toolchain import HOME
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--disk',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)

def read(out,name):
 f=out/'run'/(name+'.gz');return gzip.decompress(f.read_bytes()).decode()if f.exists()else None

def one(pair):
 out=a.out/f'pair-{pair:02d}';out.mkdir(exist_ok=True);files=stage_files();files.update(python_runtime_files());files.update({'build-guest.py':HERE/'build-guest.py','w2_bpf.py':HERE/'guest.py','usr/local/bin/image-link':HOME/'llvm-bpf/bin/image-link'});files.update(runtime_dependencies({'usr/local/bin/image-link':files['usr/local/bin/image-link']},()))
 files.update({'switch/'+k:Path(v)for k,v in json.loads((a.package/'files.json').read_text()).items()})
 script=SETUP+DISK_SETUP+"""
set -eu
bb=/bin/busybox
$bb mkdir -p /sys/fs/cgroup /sys/fs/bpf /guestroot/build
$bb mount -t cgroup2 none /sys/fs/cgroup
$bb mount -t bpf bpf /sys/fs/bpf
$bb mkdir -p /sys/fs/cgroup/agent-build
set +e
/usr/bin/python3.12 /build-guest.py pair PAIR > /output/controller.stdout 2>/output/controller.stderr
status=$?
echo "$status" > /output/controller.rc
$bb dmesg > /output/dmesg
echo "$status" > /output/complete
exit "$status"
""";script=script.replace('pair PAIR','pair '+str(pair));subprocess.run(['sh','-n'],input=script,text=True,check=True);(out/'launch.sh').write_text(script)
 (out/'prepared.json').write_text(json.dumps(dict(pair=pair,package=str(a.package),disk=str(a.disk),disk_readonly=True,guest_memory_mib=2048,host_cpus=[0,1,2,3],cgroup='/sys/fs/cgroup/agent-build',same_guest=True,files={k:str(v)for k,v in files.items()}),indent=2)+'\n')
 if a.prepare_only:return dict(pair=pair,prepared=True)
 events=[];pending=bytearray()
 def serial(process,data):
  pending.extend(data)
  while b'\n'in pending:
   line,_,rest=pending.partition(b'\n');pending[:]=rest
   match=re.search(rb'W2_BUILD_(START|END) (ebpfos|overlay) (\d+)',line)
   if match:
    events.append(dict(event=match[1].decode(),condition=match[2].decode(),guest_monotonic_ns=int(match[3]),host_monotonic_ns=time.monotonic_ns(),host_wall_ns=time.time_ns()))
 row=dict(pair=pair,out=str(out),arms={})
 try:execute(a.tree,out,'native',dict(host_cpus=[0,1,2,3],threads=4,guest_memory_mib=2048,extra_qemu_args=disk_args(a.disk)),30,files,script,timeout_seconds=1200,serial_observer=serial)
 except Exception as error:row['execution_error']=repr(error)
 (out/'arm-boundaries.json').write_text(json.dumps(events,indent=2)+'\n')
 data=read(out,'workspace-build-pair.json');row['guest']=json.loads(data)if data else None;row['controller_rc']=read(out,'controller.rc')
 hostfile=out/'host-contention.jsonl';host=[json.loads(line)for line in hostfile.read_text().splitlines()]if hostfile.exists()else[]

 for condition in ['ebpfos','overlay']:
  armhost=out/condition;armhost.mkdir(exist_ok=True);bounds={x['event']:x for x in events if x['condition']==condition};brackets={}
  if 'START'in bounds and'END'in bounds and host:
   start=bounds['START']['host_monotonic_ns'];end=bounds['END']['host_monotonic_ns'];known=[(i,x['monotonic_ns'])for i,x in enumerate(host)if'monotonic_ns'in x]
   before=[i for i,t in known if t<=start];after=[i for i,t in known if t>=end]
   lo=before[-1]if before else 0;hi=after[0]if after else len(host)-1;selected=host[lo:hi+1]
   (armhost/'host-contention.jsonl').write_text(''.join(json.dumps(x)+'\n'for x in selected));brackets=dict(start=bounds['START'],end=bounds['END'],has_sample_before_start=bool(before),has_sample_after_end=bool(after))
   observed=[x['monotonic_ns']for x in selected if'monotonic_ns'in x]
   if observed:brackets.update(first_sample_minus_start_ns=observed[0]-start,last_sample_minus_end_ns=observed[-1]-end)
  metrics=contention_metrics(armhost,run=out/'run'/condition);metrics['scope']='host-received arm boundaries bracketed by original observer samples; build invocation includes ELF validation';metrics['boundaries']=brackets;(armhost/'contention.json').write_text(json.dumps(metrics,indent=2)+'\n')
  arm=dict(host=metrics)
  for key,name in [('build','build-metrics.json'),('worker','worker.json'),('lifecycle','arm-result.json'),('lease','lease-result.json'),('publication','publication.json')]:
   text=read(out,condition+'/'+name);arm[key]=json.loads(text)if text else None
  row['arms'][condition]=arm
 e,o=row['arms']['ebpfos'],row['arms']['overlay'];eb,ob=e['build'],o['build']
 if eb and ob and isinstance(eb.get('wall_ns'),int)and isinstance(ob.get('wall_ns'),int):row['delta_ns']=eb['wall_ns']-ob['wall_ns']
 success=(row.get('controller_rc')or'').strip()=='0'
 for condition,arm in row['arms'].items():
  b,w,l,c=arm['build'],arm['worker'],arm['lifecycle'],arm['lease']
  success=success and bool(b and w and l and c)and b.get('returncode')==0 and b.get('validation_returncode')==0 and w.get('returncode')==0 and w.get('inside_before',{}).get('pass_')and w.get('inside_after',{}).get('pass_')and not l.get('errors')and not l.get('remaining_build_cgroup_pids')and not c.get('errors')
 if e['publication']:
  pub=e['publication'];success=success and pub.get('returncode')==0 and pub.get('linked_entries')==2 and pub.get('restored_entries')==2 and pub.get('publication_error')==0 and pub.get('restoration_error')==0
 else:success=False
 if row['guest']:
  success=success and len(row['guest']['rows'])==2 and all(x['lower_before']==x['lower_after']for x in row['guest']['rows'])
 else:success=False
 if e['worker']and o['worker']:success=success and e['worker']['cgroup']==o['worker']['cgroup']and'/agent-build'in e['worker']['cgroup']
 row['required_outcomes_passed']=bool(success);(out/'result.json').write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(dict(pair=pair,delta_ns=row.get('delta_ns'),required_outcomes_passed=bool(success))),flush=True);return row

rows=[]
for pair in range(5):
 rows.append(one(pair))
 if a.prepare_only:continue
 differences=[x['delta_ns']for x in rows if'delta_ns'in x];complete=len(rows)==5 and len(differences)==5;median=statistics.median(differences)if differences else None
 decision='KEEP'if complete and all(x['required_outcomes_passed']for x in rows)and median<0 else'WITHDRAW'if complete else'INCOMPLETE'
 (a.out/'result.json').write_text(json.dumps(dict(protocol='five pairs, two arms same guest and exact cgroup; fixed alternating order; original libbpf command',rows=rows,paired_differences_ns=differences,median_difference_ns=median,complete=complete,decision=decision),indent=2)+'\n')
