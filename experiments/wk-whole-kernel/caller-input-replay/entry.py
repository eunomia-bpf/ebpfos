#!/usr/bin/env python3
"""Send the newly admitted complete source units through the shared linker."""
from pathlib import Path
import argparse,csv,gzip,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/caller-input-current.json'
RT=ROOT/'.build/rt-whole-scheduler-20261016-01/image-intake'
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')

def packed(p,value):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(value if isinstance(value,bytes)else json.dumps(value).encode(),mtime=0))
def command(raw,label,cmd):
 q=subprocess.run(list(map(str,cmd)),cwd=ROOT,capture_output=True)
 packed(raw/(label+'.json.gz'),json.dumps(dict(argv=list(map(str,cmd)),rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr)
 if q.returncode:raise RuntimeError(label+': '+q.stderr.decode(errors='replace')[-2500:])
def table(name,rows):
 p=HERE/(name+'.csv')
 with p.open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1000000

def prepare(s,w,raw):
 w.mkdir();raw.mkdir();pin=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
 s['entry_source_pin']=pin;STATE.write_text(json.dumps(s))
 # Only committed runtime sources enter this scoped run. The compiler tools
 # are the retained published RT tool suite, borrowed in place.
 paths=subprocess.check_output(['git','ls-tree','-r','--name-only',pin,'--','archive/experiments/rt-live','tools/eval/whole_image/pipeline.py','tools/kvm_guest.py','tools/componentizer/idioms/field_authority.h'],text=True).splitlines()
 for path in paths:
  if Path(path).suffix not in ['.py','.cpp','.h','.c','.sh']:continue
  p=w/'source'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',pin+':'+path]))
 sys.path.insert(0,str(w/'source/experiments/rt-live'))
 from ondemand_intake import intake_offers
 offers=list(csv.DictReader((HERE/'rt-admitted.csv').open()))
 for r in offers:
  for k in ['unit','object','load_object','fields']:r[k]=str((ROOT/r[k]).resolve())
 with(w/'offers.csv').open('w')as f:q=csv.DictWriter(f,fieldnames=list(offers[0]),lineterminator='\n');q.writeheader();q.writerows(offers)
 intake_offers([w/'offers.csv'],IMAGE/'vmlinux',w/'intake')
 with zipfile.ZipFile(ROOT/'results/rt-image-intake-20261017-01/batch-35/inputs.zip')as z:cmd=json.loads(gzip.decompress(z.read('recipes/prepare-command.json.gz')))
 tools=RT/'application-37/tools';cmd[1]=str(w/'source/experiments/rt-live/ondemand_prepare.py')
 replacements={'--manifest':w/'intake/manifest.json.gz','--units':w/'intake/units','--source-btf':IMAGE/'vmlinux','--image':IMAGE/'vmlinux','--native-set':RT/'native.def','--source-authority':RT/'fields.tsv','--tools':tools,'--native-pass':RT/'tools/native-fixed.so','--storage-pass':tools/'wk-storage.so','--null-pass':tools/'null.so','--global-bounds-pass':tools/'global-bounds.so','--percpu-bounds-pass':tools/'percpu-bounds.so','--register-entry':tools/'register-entry-next','--compiled-imports':tools/'compiled-imports','--provider-manifest':RT/'candidate-providers.json.gz','--work':w/'prepared','--out':raw/'preparation'}
 for key,value in replacements.items():cmd[cmd.index(key)+1]=str(value)
 packed(raw/'prepare-command.json.gz',cmd);command(raw,'prepare-result',cmd)
 summarize(s,w)

def summarize(s,w):
 rows=json.loads((w/'prepared/functions.json').read_text())
 table('entry-preparation',[dict(function=r['function'],status=r['status'],stage=r.get('stage',''),reason=r.get('reason',''),diagnostic=json.dumps(r.get('diagnostic',{}),sort_keys=True))for r in rows])
 ready=[r for r in rows if r['status']=='emitted'];(w/'ready.json').write_text(json.dumps(ready));(w/'baseline.json').write_text('[]')
 s.update(entry_phase='prepared; no entry-context KVM verdict yet',entry_offers=len(ready));STATE.write_text(json.dumps(s));print(json.dumps(s),flush=True)

def retry_source(s,w,raw):
 # Keep the zero-KVM host attempt; supply its missing committed sibling
 # module in the same frozen source layout, then repeat ordinary preparation.
 old=raw/'host-attempt-0';old.mkdir()
 for name in ['preparation','prepare-command.json.gz','prepare-result.json.gz']:
  (raw/name).rename(old/name)
 (w/'prepared').rename(w/'prepared-host-attempt-0')
 packed(old/'entry-preparation.csv.gz',(HERE/'entry-preparation.csv').read_bytes())
 path='tools/eval/whole_image/pipeline.py';p=w/'source'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',s['entry_source_pin']+':'+path]))
 cmd=json.loads(gzip.decompress((old/'prepare-command.json.gz').read_bytes()));packed(raw/'prepare-command.json.gz',cmd);command(raw,'prepare-result',cmd);summarize(s,w)

def retry_driver(s,w,raw):
 # The borrowed component-driver is another build of the same common caller
 # source. Apply our verified product fix in an owned toolkit, leaving the
 # other task's live tools untouched. Keep both actual failed KVM arms.
 (raw/'runtime').rename(raw/'runtime-before-driver')
 (raw/'runtime-result.json.gz').rename(raw/'runtime-before-driver-result.json.gz')
 (w/'runtime').rename(w/'runtime-before-driver')
 (raw/'preparation').rename(raw/'preparation-before-driver')
 with zipfile.ZipFile(raw/'objects-before-driver.zip','w',zipfile.ZIP_DEFLATED)as z:
  for p in (w/'prepared').rglob('*'):
   if p.is_file()and p.name in ['component.o','component-final.bc','fields.tsv','entry-sites.json']:z.write(p,str(p.relative_to(w)))
 (w/'prepared').rename(w/'prepared-before-driver')
 packed(raw/'preparation-before-driver.csv.gz',(HERE/'entry-preparation.csv').read_bytes())
 tools=w/'tools';tools.mkdir()
 for p in (RT/'application-37/tools').iterdir():
  target=Path(s['build'])/'driver'if p.name=='component-driver-current'else p
  (tools/p.name).symlink_to(target.resolve(),target_is_directory=target.is_dir())
 cmd=json.loads(gzip.decompress((raw/'prepare-command.json.gz').read_bytes()));cmd[cmd.index('--tools')+1]=str(tools)
 packed(raw/'prepare-command.json.gz',cmd);command(raw,'prepare-result',cmd);summarize(s,w)

def runtime(s,w,raw):
 if not s['entry_offers']:raise RuntimeError('No prepared entry object; preserve refusals')
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07';source=w/'source/experiments/rt-live'
 inputs=dict(sdk=str(sdk/'kernel-source'),libbpf=str(sdk/'libbpf/libbpf.a'),authority=str(sdk/'tools/field_authority.o'),authority_load=str(sdk/'tools/field_authority_load.o'),source=str(source))
 (w/'runtime-inputs.json').write_text(json.dumps(inputs))
 failures=list(csv.DictReader((ROOT/'archive/experiments/rt-live/image-intake-data/runtime-failures.csv').open()));packed(raw/'runtime-failures.json.gz',failures)
 cmd=[sys.executable,source/'ondemand_run.py','--work',w/'runtime','--out',raw/'runtime','--native-image',IMAGE/'arch/x86/boot/bzImage','--image',IMAGE/'arch/x86/boot/bzImage','--scheduler-load',sdk/'scheduler-load','--build-inputs',w/'runtime-inputs.json','--snapshot',w/'ready.json','--batch-size',str(s['entry_offers']),'--sample-size','4','--sample-new','--count-only','--retire-staging','--runtime-failures',raw/'runtime-failures.json.gz']
 command(raw,'runtime-result',cmd);s['entry_phase']='three shared-runner arms complete; collection pending';STATE.write_text(json.dumps(s))

def collect(s,w,raw):
 (raw/'kvm').symlink_to('runtime',target_is_directory=True)
 with(w/'busybox.csv').open('w')as f:q=csv.writer(f,lineterminator='\n');q.writerow(['function']);q.writerows([r['function']]for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t'))
 cmd=[sys.executable,w/'source/experiments/rt-live/ondemand_collect.py','--run',raw,'--out',HERE/'live','--baseline',w/'baseline.json','--prepared',w/'ready.json','--candidates',w/'intake/manifest.json.gz','--busybox',w/'busybox.csv']
 command(raw,'collect-result',cmd);s['entry_phase']='checked shared entry receipts; publication pending';STATE.write_text(json.dumps(s))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','retry-source','retry-driver','run','collect']);a=p.parse_args();s=json.loads(STATE.read_text());w=Path(s['build'])/'entry';raw=Path(s['raw'])/'entry'
 {'prepare':prepare,'retry-source':retry_source,'retry-driver':retry_driver,'run':runtime,'collect':collect}[a.step](s,w,raw)
