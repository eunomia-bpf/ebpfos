#!/usr/bin/env python3
"""Link the next untried source-admitted originals through the shared entry path."""
from pathlib import Path
import argparse,csv,gzip,json,subprocess,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/entry-inline-source-current.json'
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
 w.mkdir();raw.mkdir(exist_ok=True);pin=s['runtime_source_pin'];s['entry_source_pin']=pin
 paths=subprocess.check_output(['git','ls-tree','-r','--name-only',pin,'--','archive/experiments/rt-live','tools/eval/whole_image/pipeline.py','tools/kvm_guest.py','tools/componentizer/idioms/field_authority.h'],text=True).splitlines()
 for path in paths:
  if Path(path).suffix not in ['.py','.cpp','.h','.c','.sh']:continue
  p=w/'source'/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(subprocess.check_output(['git','show',pin+':'+path]))
 path='experiments/rt-live/ondemand_prepare.py'
 (w/'source'/path).write_bytes(subprocess.check_output(['git','show',s['prepare_source_pin']+':'+path],cwd=ROOT))
 tools=w/'tools';tools.mkdir();support=w/'support';support.mkdir()
 with zipfile.ZipFile(BASE)as z:
  for name in z.namelist():
   prefix='published-producer-tools/'if name.startswith('published-producer-tools/')else'frozen-support/'if name.startswith('frozen-support/')else None
   if prefix:
    p=(tools if prefix.startswith('published')else support)/name.removeprefix(prefix);p.write_bytes(z.read(name));p.chmod(0o755)
  cmd=json.loads(gzip.decompress(z.read('recipes/prepare-command.json.gz')))
 # Reuse the source-preserving census load driver and field analyzer.
 # The ordinary entry emission still checks each source interface.
 (tools/'component-driver-current').unlink();(tools/'component-driver-current').symlink_to(str(ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T032107Z/driver'))
 (tools/'field-tool-published').unlink();(tools/'field-tool-published').symlink_to(ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T032107Z/field-tool')
 # A later machine image can add entry slots without changing the producer
 # of terminal units. Carry the real source BTF through ordinary relocation.
 if s.get('entry_site_tool_archive'):
  with zipfile.ZipFile(s['entry_site_tool_archive'])as z:
   p=tools/'entry-points-emitted';p.unlink();p.write_bytes(z.read(s['entry_site_tool_member']));p.chmod(0o755)
 source_btf=Path(s.get('source_btf',str(IMAGE/'vmlinux')))
 sys.path.insert(0,str(w/'source/experiments/rt-live'));from ondemand_intake import intake_offers
 selected=json.loads(gzip.decompress((Path(s['raw'])/'selection.json.gz').read_bytes()))
 offers=[];base=Path(s['source_run'])
 global_data=gzip.decompress((base/'field-authority.tsv.gz').read_bytes())
 for r in selected:
  i=r['id'];fields=w/(str(i)+'-fields.tsv.gz')
  local=gzip.decompress((base/'batches'/f"{r['batch']:04d}"/'link'/str(i)/'field-authority.tsv.gz').read_bytes()).partition(b'\n')[2]
  pack(fields,global_data+local)
  offers.append(dict(id=i,function=r['function'],complete_load_admitted='1',unit=str(base/'units'/f'{i}.bc.gz'),object=str(base/'objects'/f'{i}.o.gz'),load_object=str(base/'batches'/f"{r['batch']:04d}"/'load-objects'/f'{i}.o.gz'),fields=str(fields)))
 assert offers,'no new named function to offer'
 table('entry-offers',offers);intake_offers([HERE/'entry-offers.csv'],source_btf,w/'intake')
 cmd[1]=str(w/'source/experiments/rt-live/ondemand_prepare.py')
 replacements={'--manifest':w/'intake/manifest.json.gz','--units':w/'intake/units','--source-btf':source_btf,'--image':IMAGE/'vmlinux','--native-set':support/'native.def','--source-authority':support/'fields.tsv','--tools':tools,'--native-pass':support/'native-fixed.so','--storage-pass':tools/'wk-storage.so','--null-pass':tools/'null.so','--global-bounds-pass':tools/'global-bounds.so','--percpu-bounds-pass':tools/'percpu-bounds.so','--register-entry':tools/'register-entry-next','--compiled-imports':tools/'compiled-imports','--provider-manifest':support/'candidate-providers.json.gz','--work':w/'prepared','--out':raw/'preparation'}
 for key,value in replacements.items():cmd[cmd.index(key)+1]=str(value)
 if '--discard-intermediates'not in cmd:cmd.append('--discard-intermediates')
 cmd.extend(['--native-inline-ir',s['native_inline_ir']])
 pack(raw/'prepare-command.json.gz',cmd);command(raw,'prepare-result',cmd)
 prepared=json.loads((w/'prepared/functions.json').read_text());table('preparation',[dict(function=r['function'],status=r['status'],stage=r.get('stage',''),reason=r.get('reason',''),diagnostic=json.dumps(r.get('diagnostic',{}),sort_keys=True))for r in prepared]);ready=[r for r in prepared if r['status']=='emitted'];(w/'ready.json').write_text(json.dumps(ready));(w/'baseline.json').write_text('[]')
 s.update(entry_phase='native entry prepared; actual KVM pending',entry_offers=len(ready));STATE.write_text(json.dumps(s));print(json.dumps(s))

def runtime(s,w,raw):
 assert s['entry_offers']
 machine_image=Path(s.get('machine_image',str(IMAGE/'arch/x86/boot/bzImage')))
 source=w/'source/experiments/rt-live'
 support=w/'runtime-support';support.mkdir(exist_ok=True)
 # The former borrowed SDK was retired by its owner. Build this scope's
 # minimal generic loader inputs from its committed runtime source pin.
 sdk=ROOT/'kernel';libbpf=ROOT/'.build/kernel-x86_64/tools/bpf/resolve_btfids/libbpf/libbpf.a'
 for name in ['field_authority.c','field_authority_load.c','field_authority.h']:
  path='tools/componentizer/idioms/'+name
  (support/name).write_bytes(subprocess.check_output(['git','show',s['entry_source_pin']+':'+path],cwd=ROOT))
 for name in ['field_authority','field_authority_load']:
  command(raw,name+'-support-build',['clang-18','-O2','-I'+str(sdk/'tools/lib'),'-I'+str(sdk/'tools/include'),'-I'+str(sdk/'tools/include/uapi'),'-c',support/(name+'.c'),'-o',support/(name+'.o')])
 command(raw,'scheduler-support-build',['clang-18','-static','-O2',source/'scheduler_load.c','-o',support/'scheduler-load'])
 (w/'runtime-inputs.json').write_text(json.dumps(dict(sdk=str(sdk),libbpf=str(libbpf),authority=str(support/'field_authority.o'),authority_load=str(support/'field_authority_load.o'),source=str(source))))
 pack(raw/'runtime-failures.json.gz',list(csv.DictReader((ROOT/'archive/experiments/rt-live/image-intake-data/runtime-failures.csv').open())))
 command(raw,'runtime-result',['python3',source/'ondemand_run.py','--work',w/'runtime','--out',raw/'runtime','--native-image',machine_image,'--image',machine_image,'--scheduler-load',support/'scheduler-load','--build-inputs',w/'runtime-inputs.json','--snapshot',w/'ready.json','--batch-size',str(s['entry_offers']),'--sample-size','4','--sample-new','--count-only','--retire-staging','--runtime-failures',raw/'runtime-failures.json.gz'])
 s['entry_phase']='shared native/compiled/forced-failure arms complete';STATE.write_text(json.dumps(s))

def collect(s,w,raw):
 if not(raw/'kvm').exists():(raw/'kvm').symlink_to('runtime',target_is_directory=True)
 with(w/'busybox.csv').open('w')as f:q=csv.writer(f,lineterminator='\n');q.writerow(['function']);q.writerows([r['function']]for r in csv.DictReader((ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t'))
 command(raw,'collect-result',['python3',w/'source/experiments/rt-live/ondemand_collect.py','--run',raw,'--out',HERE/'live','--baseline',w/'baseline.json','--prepared',w/'ready.json','--candidates',w/'intake/manifest.json.gz','--busybox',w/'busybox.csv'])
 s['entry_phase']='actual shared entry receipts collected';STATE.write_text(json.dumps(s))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','run','collect']);a=p.parse_args();s=json.loads(STATE.read_text());w=Path(s['build'])/s.get('work_stage','entry');raw=Path(s['raw'])/s.get('work_stage','entry')
 {'prepare':prepare,'run':runtime,'collect':collect}[a.step](s,w,raw)
