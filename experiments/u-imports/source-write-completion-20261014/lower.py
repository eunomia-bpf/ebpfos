"""Apply field-width retention to the exact ten measured codegen inputs."""
from pathlib import Path
import gzip,hashlib,json,os,subprocess,tarfile,zipfile
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-source-write-completion-20261014';R=ROOT/'results/u-source-write-completion-20261014';C=ROOT/'results/wk-cache';W=ROOT/'results/wk-busybox-open-scope-20261014T200028Z';IMAGE=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
rows=json.loads((B/'pairs.json').read_text());wanted={x['id']for x in rows};prefixes=json.load(gzip.open(ROOT/'results/u-static-native-storage-20261014/prefixes.json.gz','rt'))
audit={x['id']:x['object_sha256']for x in json.load(gzip.open(W/'physical-object-audit.json.gz','rt'))['objects']if x['id']in wanted}
missing=wanted-{int(x)for x in prefixes};by_hash={audit[id]:id for id in missing}
for key in json.load(gzip.open(C/'manifests'/(W.name+'.json.gz'),'rt'))['records']:
 with zipfile.ZipFile(C/'records'/key[:2]/(key+'.zip'))as a:
  record=json.loads(a.read('record.json'));recipe=record.get('recipe',{})
  if recipe.get('kind')not in ('lower/codegen','link/codegen'):continue
  sha=record.get('outputs',{}).get('object')
  if sha in by_hash:prefixes[str(by_hash[sha])]=dict(record=key,blob=recipe['inputs']['unit'],recipe=recipe)
assert all(str(id)in prefixes for id in wanted)
with tarfile.open(ROOT/'results/u-static-native-storage-20261014/execution-artifacts.tar.gz')as a:a.extract('strip',B,filter='data')
# The unsuccessful joined-span run is withdrawn; retain the source-layout
# writer table. The compiler now keeps original field-width accesses.
with tarfile.open(R/'source-layout-scope.tar.gz')as a:
 for id in wanted:a.extract(str(id)+'/after.fields',B,filter='data')
env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux')}
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for row in rows:
 id=row['id'];d=B/str(id);h=prefixes[str(id)]['blob'];data=gzip.decompress((C/'blobs'/h[:2]/(h+'.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==h;(d/'post.bc').write_bytes(data);del data
 plain=d/'post.bc'
 if (B/'previous'/str(id)/'after.o').exists():
  run(str(id)+'-strip',[B/'strip',plain,d/'no-entry.bc'])
  run(str(id)+'-driver',[B/'driver-final-corrected','--input',d/'no-entry.bc','--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',d/'plain.bc']);plain=d/'plain.bc'
 run(str(id)+'-baseline-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',plain,'-o',d/'check.o']);assert sha(d/'check.o')==row['object_sha256'],(id,'baseline mismatch')
 report=run(str(id)+'-widths',[B/'widths',plain,IMAGE/'vmlinux',d/'widths.bc']);row['retained_stores']=int(report.split()[-1])
 run(str(id)+'-after-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'widths.bc','-o',d/'after.o']);row['after_object_sha256']=sha(d/'after.o')
 if not row['retained_stores']:assert row['object_sha256']==row['after_object_sha256'],id
 before=run(str(id)+'-before-ir',['llvm-dis-18',plain,'-o','-']);after=run(str(id)+'-after-ir',['llvm-dis-18',d/'widths.bc','-o','-'])
 def normalize(s):return '\n'.join(l for l in s.splitlines()if not l.startswith('; ModuleID')).replace('store volatile ','store ')
 assert normalize(before)==normalize(after),(id,'changed operation')
 for name in ['post.bc','plain.bc','widths.bc','no-entry.bc','check.o']:(d/name).unlink(missing_ok=True)
 old=set((d/'before.fields').read_text().splitlines()[1:]);new=set((d/'after.fields').read_text().splitlines()[1:]);row.update(before=len(old),after=len(new),added=sorted(new-old))
 print(id,row['function'],report.strip(),flush=True)
(B/'pairs.json').write_text(json.dumps(rows));(R/'pairs.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));(R/'codegen-prefixes.json.gz').write_bytes(gzip.compress(json.dumps({str(id):prefixes[str(id)]for id in wanted}).encode()))
