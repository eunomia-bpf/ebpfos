"""One retained ten-repetition alternating cohort for the available view conditions."""
import argparse,collections,gzip,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tree',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--ebpfos-userspace',type=Path,required=True);p.add_argument('--overlay-userspace',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
rows=[];commands=[]
for repetition in range(10):
 order=['ebpfos','overlay']if repetition%2==0 else['overlay','ebpfos']
 for condition in order:
  out=a.out/(f'{repetition:02d}-'+condition)
  cmd=[sys.executable,str(HERE/('trace-run.py'if condition=='ebpfos'else'overlay-run.py')),'--tree',str(a.tree),'--out',str(out),'--userspace',str(a.ebpfos_userspace if condition=='ebpfos'else a.overlay_userspace),'--mode','rq2']
  if condition=='ebpfos':cmd+=['--package',str(a.package)]
  commands.append(dict(repetition=repetition,condition=condition,out=str(out),command=cmd))
(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
for item in commands:
 out=Path(item['out']);out.mkdir(parents=True,exist_ok=True);start=time.time()
 with(out/'host-controller.log').open('w')as log:rc=subprocess.run(item['command'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
 row=dict(repetition=item['repetition'],condition=item['condition'],out=str(out),returncode=rc,host_started=start,host_ended=time.time())
 f=out/'run/observations.jsonl.gz'
 if f.exists():
  observations=[json.loads(l)for l in gzip.decompress(f.read_bytes()).splitlines()]
  row.update(observation_rows=len(observations),failures=[x for x in observations if x.get('pass')is False],not_applicable=sum(x.get('status')=='not_applicable'for x in observations),sample_counts=dict(collections.Counter(x['metric']for x in observations if x['event']in ['agent-workspace-sample','agent-workspace-lifecycle-sample'])))
 f=out/'run/publication.json.gz'
 if f.exists():
  d=json.loads(gzip.decompress(f.read_bytes()));row['publication']={k:d.get(k)for k in ['returncode','loaded_programs','linked_entries','restored_entries','publication_error','restoration_error']}
 (out/'result.json').write_text(json.dumps(row,indent=2)+'\n');rows.append(row)
 (a.out/'result.json').write_text(json.dumps(dict(protocol='retained ten alternating repetitions, 1000 samples per metric',fuse_available=False,complete_four_way_comparison=False,performance_keep_decision=None,rows=rows),indent=2)+'\n')
 print(json.dumps({k:row.get(k)for k in ['repetition','condition','returncode','observation_rows']}),flush=True)
