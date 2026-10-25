"""Reprepare the measured context-repair cut through the ordinary shared compiler."""
from pathlib import Path
from datetime import datetime,timezone
import csv,gzip,hashlib,json,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import table

def retained_image():
 retained=ROOT/'experiments/p-asm-files/context-transfer-20261018/retained.csv'
 records=list(csv.DictReader(retained.open()))
 elf=next(r for r in records if r['role']=='produced_image'and r['path'].endswith('/vmlinux'))
 image=ROOT/elf['path']
 assert hashlib.sha256(image.read_bytes()).hexdigest()==elf['sha256']
 return image.parent,retained

def main():
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 raw=ROOT/'results'/('wk-context-readmission-'+stamp);work=ROOT/'.build/wk-whole-kernel'/raw.name
 out=ROOT/'experiments/wk-whole-kernel/context-readmission'/raw.name
 for p in [raw,work,out]:p.mkdir(parents=True)
 state=dict(raw=str(raw),build=str(work),out=str(out),phase='preparation; no new execution claim')
 (ROOT/'.build/wk-whole-kernel/context-readmission-current.json').write_text(json.dumps(state))
 (raw/'source.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
 impact=ROOT/'experiments/p-asm-files/context-transfer-20261018/historical-link-impact.csv'
 selected={r['function']for r in csv.DictReader(impact.open())};assert len(selected)==46
 (raw/'prior-impact.csv.gz').write_bytes(gzip.compress(impact.read_bytes(),mtime=0))
 current=ROOT/'results/wk-open-image-20261018T152115Z';parent=ROOT/'results/wk-agent-evolution-memory-20261018T212833Z'
 original=json.loads(gzip.decompress((parent/'prepare-v0.json.gz').read_bytes()).split(b'\n',1)[0])['argv']
 image,retained=retained_image()
 (raw/'retained-image.csv.gz').write_bytes(gzip.compress(retained.read_bytes(),mtime=0))
 tools=ROOT/'.build/p-native-binding-bulk-20261014/context-transfer-20261018/after-runtime-tools'
 owned_tools=work/'runtime-tools';shutil.copytree(tools,owned_tools)
 with gzip.open(current/'functions.tsv.gz','rt')as f:inventory={r['function']:r for r in csv.DictReader(f,delimiter='\t')}
 manifests=[];source_rows=[]
 for name in sorted(selected):
  number=int(inventory[name]['id']);source=current/'units'/f'{number}.bc.gz'
  body=gzip.decompress(source.read_bytes());(work/f'{number}.bc').write_bytes(body)
  manifests.append(dict(id=number,function=name,module='context-readmission',status='retained',ir_sha256=hashlib.sha256(body).hexdigest()))
  source_rows.append(dict(function=name,id=number,source=str(source.relative_to(ROOT)),canonical_copies=0))
 (work/'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifests).encode(),mtime=0))
 table(out,'selected-sources',source_rows)
 (out/'analysis.md').write_text('# Context-transfer readmission cut\n\nRaw: `'+str(raw.relative_to(ROOT))+'/`. The46 historical names identified by P\'s measured context repair are re-prepared through the shared compiler against its repaired c1c7a8cd5 image. Actual original per-function IR and real bodies are retained;source BTF remains canonical runtime358,then normal image relocation checks the new image. No canonical IR/BTF/image is copied. Preparation is pending;no new rejection,admission or loss is inferred from the selection.\n')
 identities=[]
 for role,p in [('target-image',image/'arch/x86/boot/bzImage'),('target-BTF',image/'vmlinux'),*[(q.name,q)for q in sorted(owned_tools.iterdir())if q.is_file()]]:
  identities.append(dict(role=role,path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=p.stat().st_size))
 table(out,'identities',identities)
 argv=list(original)
 for flag,value in [('--manifest',work/'manifest.json.gz'),('--units',work),('--image',image/'vmlinux'),('--tools',owned_tools),('--compiled-imports',owned_tools/'compiled-imports'),('--register-entry',owned_tools/'register-entry-tested'),('--work',work/'prepared'),('--out',raw/'prepared'),('--jobs','2')]:argv[argv.index(flag)+1]=str(value)
 begin=time.monotonic_ns();p=subprocess.run(argv,cwd=ROOT,capture_output=True);elapsed=time.monotonic_ns()-begin
 (raw/'prepare-command.json.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=elapsed)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 ready=work/'prepared/functions.json';assert ready.exists(),(p.returncode,p.stderr.decode()[-2000:])
 results=json.loads(ready.read_text());assert len(results)==46
 table(out,'preparation',[dict(function=r['function'],status=r['status'],stage=r.get('stage','emitted'),reason=r.get('reason',''),diagnostic=json.dumps(r.get('diagnostic',{}),sort_keys=True),KVM_calls=0,body_admission='not measured by host preparation')for r in results])
 table(out,'counts',[dict(selected=46,emitted=sum(r['status']=='emitted'for r in results),refused=sum(r['status']!='emitted'for r in results),compiler_command_rc=p.returncode,elapsed_ns=elapsed,KVM_calls=0)])
 state['phase']='host preparation complete; actual KVM required for admission/execution';(ROOT/'.build/wk-whole-kernel/context-readmission-current.json').write_text(json.dumps(state))
 print(json.dumps(state),flush=True)

if __name__=='__main__':main()
