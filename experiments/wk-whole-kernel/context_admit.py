"""Use the shared source pipeline to distinguish body admission from entry refusal."""
from pathlib import Path
import csv,gzip,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
from context_readmission import retained_image

def main():
 state=json.loads((ROOT/'.build/wk-whole-kernel/context-readmission-current.json').read_text());raw=Path(state['raw']);work=Path(state['build']);out=Path(state['out'])
 rows=list(csv.DictReader((out/'preparation.csv').open()));source_rows={r['function']:r for r in csv.DictReader((out/'selected-sources.csv').open())}
 selected=[r for r in rows if r['reason']=='native-entry: emitted_native_contract_context_contract'];assert len(selected)==22
 attempt=1+len(list(raw.glob('body-command*.json.gz')))
 destination=raw/('body-admission-'+str(attempt));destination.mkdir();body_work=work/('body-admission-'+str(attempt))
 manifest=[];compiled=[]
 for row in selected:
  ident=int(source_rows[row['function']]['id']);component=work/'prepared'/str(ident)/'component'
  source=component/'component-final.bc';obj=component/'component.o';fields=component/'fields.tsv'
  # These are actual completed shared compiler artifacts, before its entry
  # eligibility refusal. Reuse that phase; do not recompile unchanged bodies.
  assert all(p.is_file()for p in [source,obj,fields])
  record=dict(id=ident,function=row['function'],source=str(source))
  manifest.append(record)
  compiled.append(dict(record,ready=True,stage='compiled body; entry refused',object=str(obj),fields=str(fields),
                       elf_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),authority_sha256=hashlib.sha256(fields.read_bytes()).hexdigest()))
 path=work/'body-manifest.json.gz';path.write_bytes(gzip.compress(json.dumps(manifest).encode(),mtime=0))
 (destination/'compiled.json.gz').write_bytes(gzip.compress(json.dumps(compiled).encode(),mtime=0))
 image,retained=retained_image()
 (raw/'retained-image.csv.gz').write_bytes(gzip.compress(retained.read_bytes(),mtime=0))
 compiler=ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T152115Z'
 argv=[sys.executable,str(ROOT/'tools/rt.py'),'source','--manifest',str(path),'--compiler-tools',str(compiler),'--runtime-tools',str(work/'runtime-tools'),'--btf',str(image/'vmlinux'),'--image',str(image/'arch/x86/boot/bzImage'),'--source-btf',str(image/'vmlinux'),'--native-set','/workspaces/canonical/wk-live-20261017/runtime358/selected-compiler-v2.def','--work',str(body_work),'--out',str(destination),'--from-phase','verify','--through','verify','--jobs','2','--memory-mib','4096']
 (raw/('body-admit-source-'+str(attempt)+'.py.gz')).write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0));begin=time.monotonic_ns();p=subprocess.run(argv,cwd=ROOT,capture_output=True)
 (raw/('body-command-'+str(attempt)+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode,elapsed_ns=time.monotonic_ns()-begin)).encode()+b'\n'+p.stdout+p.stderr,mtime=0))
 print(json.dumps(dict(rc=p.returncode,raw=str(raw))),flush=True)
 if p.returncode:print((p.stdout+p.stderr).decode(errors='replace')[-2500:]);raise SystemExit(p.returncode)

if __name__=='__main__':main()
