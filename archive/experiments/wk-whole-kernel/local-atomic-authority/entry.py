#!/usr/bin/env python3
"""Take the newly admitted original through the existing cold entry linker."""
from pathlib import Path
import argparse,csv,gzip,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/local-atomic-authority-current.json'
IMAGE=Path('/workspaces/canonical/wk-live-20261017/runtime358/image')
BASE=ROOT/'results/rt-image-intake-20261017-01/batch-35/inputs.zip'
def pack(p,data):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(gzip.compress(data if isinstance(data,bytes)else json.dumps(data).encode(),mtime=0))
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def command(raw,label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,cwd=ROOT);pack(raw/(label+'.gz'),json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout

def prepare(s,w,raw):
 w.mkdir();raw.mkdir();pin=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();s['entry_source_pin']=pin
 paths=subprocess.check_output(['git','ls-tree','-r','--name-only',pin,'--','archive/experiments/rt-live','tools/eval/whole_image/pipeline.py','tools/kvm_guest.py','tools/componentizer/idioms/field_authority.h'],text=True).splitlines()
 for path in paths:
  if Path(path).suffix not in ['.py','.cpp','.h','.c','.sh']:continue
  p=w/'source'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',pin+':'+path]))
 tools=w/'tools';tools.mkdir();support=w/'support';support.mkdir()
 with zipfile.ZipFile(BASE)as z:
  for name in z.namelist():
   prefix='published-producer-tools/'if name.startswith('published-producer-tools/')else'frozen-support/'if name.startswith('frozen-support/')else None
   if prefix:
    p=(tools if prefix.startswith('published')else support)/name.removeprefix(prefix);p.write_bytes(z.read(name));p.chmod(0o755)
  cmd=json.loads(gzip.decompress(z.read('recipes/prepare-command.json.gz')))
 # Use the already verified shared load driver and corrected source write
 # analyzer, preserving source interfaces; do not edit another lane's toolkit.
 (tools/'component-driver-current').unlink();(tools/'component-driver-current').symlink_to(s['build']+'/../wk-whole-kernel/wk-open-image-20261018T032107Z/driver')
 (tools/'field-tool-published').unlink();(tools/'field-tool-published').symlink_to(Path(s['build'])/'field-tool')
 sys.path.insert(0,str(w/'source/experiments/rt-live'));from ondemand_intake import intake_offers
 linked={r['function']for r in csv.DictReader((HERE.parent/'linked-coverage/functions.csv').open())}
 controls={int(r['load_id']):r for r in csv.DictReader((HERE/'host-controls.csv').open())};rows=list(map(json.loads,gzip.open(Path(s['raw'])/'per-function.jsonl.gz','rt')))
 offers=[]
 for r in rows:
  if r['arm']!='after'or r['own_body_verdict']!='admitted'or r['function']in linked:continue
  m=controls[r['id']];i=r['source_id'];base=ROOT/'results/wk-open-image-20261018T032107Z'
  fields=w/(str(i)+'-fields.tsv.gz');global_data=gzip.decompress((Path(s['raw'])/'field-authority.tsv.gz').read_bytes());local=gzip.decompress((Path(s['raw'])/'link'/str(r['id'])/'field-authority.tsv.gz').read_bytes()).partition(b'\n')[2];pack(fields,global_data+local)
  offers.append(dict(id=i,function=r['function'],complete_load_admitted='1',unit=str(base/'units'/f'{i}.bc.gz'),object=str(base/'objects'/f'{i}.o.gz'),load_object=str(Path(s['raw'])/'load-objects'/f"{r['id']}.o.gz"),fields=str(fields)))
 assert offers,'no new named function to offer'
 table('entry-offers',offers);intake_offers([HERE/'entry-offers.csv'],IMAGE/'vmlinux',w/'intake')
 cmd[1]=str(w/'source/experiments/rt-live/ondemand_prepare.py')
 replacements={'--manifest':w/'intake/manifest.json.gz','--units':w/'intake/units','--source-btf':IMAGE/'vmlinux','--image':IMAGE/'vmlinux','--native-set':support/'native.def','--source-authority':support/'fields.tsv','--tools':tools,'--native-pass':support/'native-fixed.so','--storage-pass':tools/'wk-storage.so','--null-pass':tools/'null.so','--global-bounds-pass':tools/'global-bounds.so','--percpu-bounds-pass':tools/'percpu-bounds.so','--register-entry':tools/'register-entry-next','--compiled-imports':tools/'compiled-imports','--provider-manifest':support/'candidate-providers.json.gz','--work':w/'prepared','--out':raw/'preparation'}
 for key,value in replacements.items():cmd[cmd.index(key)+1]=str(value)
 pack(raw/'prepare-command.json.gz',cmd);command(raw,'prepare-result',cmd)
 prepared=json.loads((w/'prepared/functions.json').read_text());table('entry-preparation',[dict(function=r['function'],status=r['status'],stage=r.get('stage',''),reason=r.get('reason',''),diagnostic=json.dumps(r.get('diagnostic',{}),sort_keys=True))for r in prepared]);ready=[r for r in prepared if r['status']=='emitted'];(w/'ready.json').write_text(json.dumps(ready));(w/'baseline.json').write_text('[]')
 s.update(entry_phase='native entry prepared; actual KVM pending',entry_offers=len(ready));STATE.write_text(json.dumps(s));print(json.dumps(s))

def runtime(s,w,raw):
 assert s['entry_offers']
 sdk=ROOT/'.build/rt-scheduler-frontier-20261015-07';source=w/'source/experiments/rt-live'
 (w/'runtime-inputs.json').write_text(json.dumps(dict(sdk=str(sdk/'kernel-source'),libbpf=str(sdk/'libbpf/libbpf.a'),authority=str(sdk/'tools/field_authority.o'),authority_load=str(sdk/'tools/field_authority_load.o'),source=str(source))))
 pack(raw/'runtime-failures.json.gz',list(csv.DictReader((ROOT/'archive/experiments/rt-live/image-intake-data/runtime-failures.csv').open())))
 command(raw,'runtime-result',['python3',source/'ondemand_run.py','--work',w/'runtime','--out',raw/'runtime','--native-image',IMAGE/'arch/x86/boot/bzImage','--image',IMAGE/'arch/x86/boot/bzImage','--scheduler-load',sdk/'scheduler-load','--build-inputs',w/'runtime-inputs.json','--snapshot',w/'ready.json','--batch-size',str(s['entry_offers']),'--sample-size','4','--sample-new','--count-only','--retire-staging','--runtime-failures',raw/'runtime-failures.json.gz'])
 s['entry_phase']='shared native/compiled/forced-failure arms complete';STATE.write_text(json.dumps(s))

def collect(s,w,raw):
 if not(raw/'kvm').exists():(raw/'kvm').symlink_to('runtime',target_is_directory=True)
 with(w/'busybox.csv').open('w')as f:q=csv.writer(f,lineterminator='\n');q.writerow(['function']);q.writerows([r['function']]for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t'))
 command(raw,'collect-result',['python3',w/'source/experiments/rt-live/ondemand_collect.py','--run',raw,'--out',HERE/'live','--baseline',w/'baseline.json','--prepared',w/'ready.json','--candidates',w/'intake/manifest.json.gz','--busybox',w/'busybox.csv'])
 s['entry_phase']='actual shared entry receipts collected';STATE.write_text(json.dumps(s))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','run','collect']);a=p.parse_args();s=json.loads(STATE.read_text());w=Path(s['build'])/'entry';raw=Path(s['raw'])/'entry'
 {'prepare':prepare,'run':runtime,'collect':collect}[a.step](s,w,raw)
