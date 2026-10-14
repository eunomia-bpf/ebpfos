"""Check final source-tool output against every table used in final KVM loads."""
from pathlib import Path
import gzip,json,subprocess,sys,hashlib
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-source-write-completion-20261014';R=ROOT/'results/u-source-write-completion-20261014';C=ROOT/'results/wk-cache';I=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
prefixes=json.load(gzip.open(R/'prefixes.json.gz','rt'));header=b'function\tbtf_id\toffset\tsize\n';checked=[]
for x in json.loads((B/'pairs.json').read_text()):
 id=x['id'];d=B/str(id);h=prefixes[str(id)]['blob'];data=gzip.decompress((C/'blobs'/h[:2]/(h+'.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==h;(d/'readback.bc').write_bytes(data);del data
 args=list(map(str,[B/'field-tool-verified','--input',d/'readback.bc','--btf',I/'vmlinux','--table',d/'readback.scalar','--load-table',d/'readback.fields','--report',d/'readback.sites']));p=subprocess.run(args,capture_output=True);(R/(str(id)+'-final-source-readback.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
 names=btf_strings((d/'original.o').read_bytes());old=set((d/'before.fields').read_bytes().splitlines())-{header.strip()};new={l for l in(d/'readback.fields').read_bytes().splitlines()if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)}
 assert header+b''.join(l+b'\n'for l in sorted(old|new))==(d/'after.fields').read_bytes(),id
 for n in ['readback.bc','readback.scalar','readback.fields','readback.sites']:(d/n).unlink()
 checked.append(id)
(R/'final-authority-readback.json.gz').write_bytes(gzip.compress(json.dumps(dict(functions=checked,tables_equal=True)).encode()));print('10 exact final authority tables')
