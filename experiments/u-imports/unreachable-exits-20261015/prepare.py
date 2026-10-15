"""Reproduce both measured objects and lower only their unreachable exits."""
from pathlib import Path
import gzip,hashlib,json,subprocess,sys,os
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-unreachable-exits-20261015';R=ROOT/'results/u-unreachable-exits-20261015';C=ROOT/'results/wk-cache';W=ROOT/'results/wk-busybox-open-scope-20261014T200028Z'
def run(label,args):
 args=list(map(str,args));env={**os.environ,'EBPFOS_NATIVE_SET':str(ROOT/'experiments/p-asm-files/native-next-layer-bulk-20261014.def')};p=subprocess.run(args,capture_output=True,env=env);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode,native_set=env['EBPFOS_NATIVE_SET'])).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
rows=json.load(gzip.open(R/'rows.json.gz','rt'));recipes=json.load(gzip.open(R/'recipes.json.gz','rt'));audit={r['id']:r['object_sha256']for r in json.load(gzip.open(W/'physical-object-audit.json.gz','rt'))['objects']}
authority=gzip.decompress((W/'field-authority.tsv.gz').read_bytes());header=b'function\tbtf_id\toffset\tsize\n';records=[]
for row in rows:
 id=row['id'];d=B/str(id);d.mkdir(exist_ok=True);recipe=recipes[str(id)];blob=recipe['recipe']['inputs']['unit'];data=gzip.decompress((C/'blobs'/blob[:2]/(blob+'.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==blob;(d/'before.bc').write_bytes(data)
 run(str(id)+'-before-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'before.bc','-o',d/'before.o']);before=hashlib.sha256((d/'before.o').read_bytes()).hexdigest();assert before==audit[id],(id,before,audit[id])
 lowered=run(str(id)+'-lower',[B/'lower',d/'before.bc',d/'after.bc']);print(row['function'],lowered.strip(),flush=True)
 run(str(id)+'-after-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'after.bc','-o',d/'after.o'])
 names=btf_strings((d/'before.o').read_bytes());fields={l for l in authority.splitlines()if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)};(d/'fields').write_bytes(header+b''.join(l+b'\n'for l in sorted(fields)))
 for arm in ['before','after']:
  run(str(id)+'-'+arm+'-ir',['llvm-dis-18',d/(arm+'.bc'),'-o','-']);run(str(id)+'-'+arm+'-asm',['llvm-objdump-18','-d',d/(arm+'.o')])
 records.append(dict(id=id,function=row['function'],before_sha256=before,after_sha256=hashlib.sha256((d/'after.o').read_bytes()).hexdigest(),authority_sha256=hashlib.sha256((d/'fields').read_bytes()).hexdigest(),lowered=lowered.strip()))
(B/'pairs.json').write_text(json.dumps(records));(R/'pairs.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
