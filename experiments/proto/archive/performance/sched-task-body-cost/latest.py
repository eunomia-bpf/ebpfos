#!/usr/bin/env python3
"""Reconcile a newly completed WK cohort without relabelling earlier timings."""
from pathlib import Path
import argparse,csv,gzip,json,subprocess,zipfile
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);a=p.parse_args();out=a.out;w=out/'work';units=w/'units-current';units.mkdir(exist_ok=True);raw=out/'latest';raw.mkdir(exist_ok=True)
 def command(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
 with zipfile.ZipFile(a.archive) as archive:
  manifest=json.loads(archive.read('manifest.json'))
  for row in manifest:(units/(str(row['id'])+'.bc')).write_bytes(gzip.decompress(archive.read(row['member'])))
 (out/'latest-manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest).encode()));(w/'selection-current.txt').write_text(''.join(str(r['id'])+' '+r['function']+'\n' for r in manifest));(out/'latest-inventory.csv.gz').write_bytes(gzip.compress(command('inventory',[w/'inspect',units,w/'selection-current.txt'])))
 earlier=json.loads(gzip.decompress((out/'manifest.json.gz').read_bytes()));old={r['function']:r for r in earlier};new={r['function']:r for r in manifest}
 rows=[dict(function=name,previous_admitted=int(name in old),latest_admitted=int(name in new),previous_source_sha256=old.get(name,{}).get('ir_sha256',''),latest_source_sha256=new.get(name,{}).get('ir_sha256','')) for name in sorted(set(old)|set(new))]
 with (HERE/'cohort-drift.csv').open('w') as f:writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 controls=[]
 for uid,name in [('4709','task_prio'),('4421','task_can_attach'),('4358','sched_task_on_rq'),('4740','select_task_rq_idle'),('4927','select_task_rq_stop')]:
  assert name in new
  for mode in ['base','trusted-guard','trusted','trusted-null']:
   stem=uid+'-short-'+mode;command(stem+'-shape',[w/'shape',units/(uid+'.bc'),name,mode,ROOT/'.build/u-scheduler-image-storage-20261015/image/vmlinux',raw/(stem+'.bc')]);command(stem+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',raw/(stem+'.bc'),'-o',raw/(stem+'.o')]);body=(raw/(stem+'.o')).read_bytes();original=gzip.decompress((out/(stem+'.o.gz')).read_bytes());controls.append(dict(function=name,mode=mode,whole_elf_identical=int(body==original)));(raw/(stem+'.o.gz')).write_bytes(gzip.compress(body));(raw/(stem+'.o')).unlink();(raw/(stem+'.bc.gz')).write_bytes(gzip.compress((raw/(stem+'.bc')).read_bytes()));(raw/(stem+'.bc')).unlink()
 with (HERE/'latest-code.csv').open('w') as f:writer=csv.DictWriter(f,fieldnames=list(controls[0]),lineterminator='\n');writer.writeheader();writer.writerows(controls)
 print('Latest cohort',len(manifest),'objects identical',sum(r['whole_elf_identical'] for r in controls),'/',len(controls),flush=True)
if __name__=='__main__':main()
