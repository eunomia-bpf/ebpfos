#!/usr/bin/env python3
"""Consume newly source-admitted cached entries through the common cold linker."""
from pathlib import Path
import argparse,csv,datetime,gzip,json,shutil,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BASE=ROOT/'results/wk-ready-entry-round2-20261017T180225Z';IMAGE=ROOT/'results/rt-cpu-arrivals-20261017-01/execution-image'
STATE=ROOT/'.build/wk-whole-kernel/ready-entry-round3-current.json'
RUN_PREFIX=None
def packed(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(v,mtime=0))
def runtime_failure_index(raw,committed=None):
 # Use the existing exact-object filter for observed execution failures.
 # Its committed extract survives retirement of the producer's raw tree.
 committed=committed or ROOT/'archive/experiments/rt-live/image-intake-data/runtime-failures.csv'
 path=raw/'runtime-failures.json.gz'
 with committed.open()as source:rows=list(csv.DictReader(source))
 if path.exists():rows.extend(json.loads(gzip.decompress(path.read_bytes())))
 unique={(r['function'],r.get('object',r.get('id'))):r for r in rows}
 packed(path,json.dumps(list(unique.values())).encode());return path
def command(raw,label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,cwd=ROOT,capture_output=True);packed(raw/(label+'.json.gz'),json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(q.stderr.decode(errors='replace')[-2000:])
 return q

def parent_raw(preferred=None):
 # The preceding full raw may retire;the latest retained replay has the same
 # small compiler closure and a saved command template for the next cut.
 preferred=preferred or BASE
 if (preferred/'replay-inputs.zip').is_file():return preferred
 if STATE.exists():
  prior=Path(json.loads(STATE.read_text())['raw'])
  if (prior/'replay-inputs.zip').is_file():return prior
 raise FileNotFoundError('a retained derived-input replay is required')

def prepare(selection):
 parent=parent_raw()
 if RUN_PREFIX:
  name=RUN_PREFIX+'-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ');w=ROOT/'.build'/name;raw=ROOT/'results'/name
 else:
  owner=json.loads((ROOT/'.build/wk-whole-kernel/scheduler-bulk-bindings-current.json').read_text());w=Path(owner['build'])/'entry-round3';raw=Path(owner['raw'])/'entry-round3'
 w.mkdir();raw.mkdir();HERE.mkdir(exist_ok=True)
 pin=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();s=dict(build=str(w),raw=str(raw),phase='host preparation',runtime_revision=pin);STATE.write_text(json.dumps(s))
 rows=json.loads(selection.read_text());packed(raw/'selection.json.gz',json.dumps(rows).encode())
 with(HERE/'candidates.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=['id','function','source','BusyBox','pointer_arguments','prototype'],extrasaction='ignore',lineterminator='\n');q.writeheader();q.writerows(rows)
 with(w/'offers.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=['id','function','complete_load_admitted','unit','object','load_object','fields'],extrasaction='ignore',lineterminator='\n');q.writeheader();q.writerows(dict(r,**{k:str((ROOT/r[k]).resolve())for k in ['unit','object','load_object','fields']})for r in rows)
 with zipfile.ZipFile(parent/'replay-inputs.zip')as z:
  for n in z.namelist():
   if n.startswith('build/source/')or n in ['build/compiled-imports','build/providers.json.gz']:
    p=w/n.removeprefix('build/');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
 (w/'compiled-imports').chmod(0o755)
 # A committed tree,not foreign dirty runtime work,defines this measurement.
 paths=subprocess.check_output(['git','ls-tree','-r','--name-only',pin,'--','archive/experiments/rt-live'],cwd=ROOT,text=True).splitlines()
 for path in paths:
  if Path(path).suffix not in ['.py','.cpp','.h','.c','.sh']:continue
  p=w/'source'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',pin+':'+path],cwd=ROOT))
 p=w/'source'/HERE.relative_to(ROOT)/'run.py';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(Path(__file__).read_bytes())
 template=parent/'prepare-template.json.gz'
 if not template.exists():template=parent/'prepare-command.json.gz'
 (raw/'prepare-template.json.gz').write_bytes(template.read_bytes())
 finish_preparation(s)

def finish_preparation(s):
 w=Path(s['build']);raw=Path(s['raw']);rows=json.loads(gzip.decompress((raw/'selection.json.gz').read_bytes()))
 path='tools/eval/whole_image/pipeline.py';dest=w/'source'/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(['git','show',s['runtime_revision']+':'+path],cwd=ROOT))
 sys.path.insert(0,str(w/'source/experiments/rt-live'));from ondemand_intake import intake_offers
 intake_offers([w/'offers.csv'],IMAGE/'vmlinux',w/'intake')
 attempt=0;prepare_work=w/'prepare'
 while prepare_work.exists():
  attempt+=1;prepare_work=w/('prepare-retry'+str(attempt))
 cmd=json.loads(gzip.decompress((raw/'prepare-template.json.gz').read_bytes()));cmd[1]=str(w/'source/experiments/rt-live/ondemand_prepare.py')
 for k,v in {'--manifest':w/'intake/manifest.json.gz','--units':w/'intake/units','--image':IMAGE/'vmlinux','--compiled-imports':w/'compiled-imports','--provider-manifest':w/'providers.json.gz','--work':prepare_work,'--out':raw/'prepare'}.items():cmd[cmd.index(k)+1]=str(v)
 packed(raw/'prepare-command.json.gz',json.dumps(cmd).encode());command(raw,'prepare-result',cmd)
 prepared=json.loads((prepare_work/'functions.json').read_text())
 with(HERE/'preparation.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=['function','module','status','stage','reason','diagnostic'],extrasaction='ignore',lineterminator='\n');q.writeheader();q.writerows(dict(r,diagnostic=json.dumps(r.get('diagnostic',{}),sort_keys=True))for r in prepared)
 linked=(ROOT/'experiments/wk-whole-kernel/linked-coverage/functions.csv').read_bytes();packed(raw/'prior-linked-functions.csv.gz',linked);old={r['function']for r in csv.DictReader(linked.decode().splitlines())}
 ready=[r for r in prepared if r['status']=='emitted'and r['function']not in old];(w/'ready.json').write_text(json.dumps(ready));(w/'baseline.json').write_text('[]')
 with(HERE/'runtime-selection.csv').open('w')as f:
  q=csv.DictWriter(f,fieldnames=['function','status','already_linked','offered'],lineterminator='\n');q.writeheader();q.writerows(dict(function=r['function'],status=r['status'],already_linked=r['function']in old,offered=r in ready)for r in prepared)
 s.update(prepare_work=str(prepare_work),phase='prepared; zero new guest verdicts',selected=len(rows),emitted=sum(r['status']=='emitted'for r in prepared),offered=len(ready));STATE.write_text(json.dumps(s));print(json.dumps(s),flush=True)

def run(s):
 w=Path(s['build']);raw=Path(s['raw']);sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07'
 inputs=dict(sdk=str(sdk/'kernel-source'),libbpf=str(sdk/'libbpf/libbpf.a'),authority=str(sdk/'tools/field_authority.o'),authority_load=str(sdk/'tools/field_authority_load.o'),source=str(w/'source/experiments/rt-live'));(w/'runtime-inputs.json').write_text(json.dumps(inputs))
 argv=[sys.executable,w/'source/experiments/rt-live/ondemand_run.py','--work',w/'runtime','--out',raw/'runtime','--native-image',IMAGE/'bzImage','--image',IMAGE/'bzImage','--scheduler-load',sdk/'scheduler-load','--build-inputs',w/'runtime-inputs.json','--snapshot',w/'ready.json','--batch-size',str(s['offered']),'--sample-size','4','--sample-new','--count-only','--retire-staging','--runtime-failures',runtime_failure_index(raw)]
 command(raw,'runtime-result',argv);s['phase']='three KVM arms complete; collection pending';STATE.write_text(json.dumps(s))

def collect(s):
 w=Path(s['build']);raw=Path(s['raw']);(raw/'kvm').symlink_to('runtime',target_is_directory=True)
 bb=ROOT/'experiments/m2-busybox-set/canonical-executed.tsv'
 with(w/'busybox.csv').open('w')as f:
  q=csv.writer(f,lineterminator='\n');q.writerow(['function']);q.writerows([r['function']]for r in csv.DictReader(bb.open(),delimiter='\t'))
 cmd=[sys.executable,w/'source/experiments/rt-live/ondemand_collect.py','--run',raw,'--out',HERE/'live','--baseline',w/'baseline.json','--prepared',w/'ready.json','--candidates',w/'intake/manifest.json.gz','--busybox',w/'busybox.csv'];command(raw,'collector-result',cmd)
 s['phase']='three KVM arms checked; publication pending';STATE.write_text(json.dumps(s))

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepare',type=Path);p.add_argument('--run',action='store_true');p.add_argument('--collect',action='store_true');p.add_argument('--resume-preparation',action='store_true');a=p.parse_args()
 if a.prepare:prepare(a.prepare);return
 s=json.loads(STATE.read_text())
 if a.resume_preparation:finish_preparation(s)
 elif a.run:run(s)
 elif a.collect:collect(s)
 else:p.error('choose --prepare, --run or --collect')
if __name__=='__main__':main()
