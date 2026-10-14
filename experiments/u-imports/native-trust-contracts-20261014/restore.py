from pathlib import Path
import gzip,json,zipfile,re,subprocess,os
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-trust-contracts-20261014';R=ROOT/'results/u-native-trust-contracts-20261014';CACHE=ROOT/'results/wk-cache'
selected=json.load(gzip.open(R/'selection.json.gz','rt'));by_id={str(x['id']):x for x in selected};manifest=json.load(gzip.open(CACHE/'manifests/wk-busybox-open-scope-20261014.json.gz','rt'));found={}
def blob(h):return gzip.decompress((CACHE/'blobs'/h[:2]/(h+'.gz')).read_bytes())
for h in manifest['records']:
 with zipfile.ZipFile(CACHE/'records'/h[:2]/(h+'.zip')) as z:
  rec=json.loads(z.read('record.json'));recipe=rec.get('recipe',{})
  if recipe.get('kind') not in {'lower/types','link/codegen'}:continue
  cmd=json.loads(gzip.decompress(z.read('log.gz')).split(b'\n',1)[0])
  match=re.search(r'/loads/(\d+)/'+('types.bc' if recipe['kind']=='lower/types' else 'program.o')+r'$',cmd['argv'][-1])
  if not match or match[1] not in by_id:continue
  ident=match[1];path=B/ident/'refine.bc';data=blob(recipe['inputs']['unit']);path.write_bytes(data);found[ident]=dict(record=h,input=recipe['inputs']['unit'],output=rec['outputs'].get('unit',rec['outputs'].get('object')),standalone=recipe['kind']=='link/codegen');print('restored',by_id[ident]['function'],flush=True)
for ident,row in by_id.items():
 if ident in found:continue
 h=row['compilation_cache_key']
 with zipfile.ZipFile(CACHE/'records'/h[:2]/(h+'.zip')) as z:rec=json.loads(z.read('record.json'))
 unit=B/ident/'original-unit.bc';unit.write_bytes(blob(rec['outputs']['unit']))
 env={**os.environ,'EBPFOS_TYPE_BTF':str(ROOT/'.build/p-busybox-open-20261014/image/vmlinux')}
 args=[str(ROOT/'.build/wk-busybox-open-scope-20261014/driver'),'--input',str(unit),'--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',str(B/ident/'refine.bc')]
 p=subprocess.run(args,env=env,capture_output=True);(R/(ident+'-restore-driver.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
 found[ident]=dict(record=h,input=rec['outputs']['unit'],standalone=True,recreated_driver=True)
assert len(found)==29,len(found)
(R/'prefixes.json.gz').write_bytes(gzip.compress(json.dumps(found).encode()))
