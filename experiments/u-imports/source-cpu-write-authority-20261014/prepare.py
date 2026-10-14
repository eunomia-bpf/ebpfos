"""Recover only the seven affected WK units; preserve their exact ELF bytes."""
from pathlib import Path
import gzip,json,subprocess,hashlib,os,sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-open-obligations-20261014';R=ROOT/'results/u-open-obligations-20261014'
WK=ROOT/'results/wk-busybox-open-scope-20261014';IMAGE=ROOT/'.build/p-busybox-open-20261014/image'
rows=[x for x in json.load(gzip.open(R/'selection.json.gz','rt')) if x['normalized_cause'].startswith('field_authority:')]
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
protocol=json.load(gzip.open(WK/'verdict-cache-inputs.json.gz','rt'));full=gzip.decompress((WK/'field-authority.tsv.gz').read_bytes());header=b'function\tbtf_id\toffset\tsize\n';output=[]
for x in rows:
 d=B/str(x['id']);h=protocol['objects'][str(x['id'])];blob=ROOT/'results/wk-cache/blobs'/h[:2]/(h+'.gz');data=gzip.decompress(blob.read_bytes());assert hashlib.sha256(data).hexdigest()==h;(d/'original.o').write_bytes(data);names=btf_strings(data);assert names
 def named(z):return z and z!=header.strip() and (z.split()[0] in names or b'__wk_btf_'+z.split()[0].hex().encode() in names)
 old={z for z in full.splitlines() if named(z)};(d/'before.fields').write_bytes(header+b''.join(z+b'\n' for z in sorted(old)))
 for arm,tool in [('before',ROOT/'.build/wk-busybox-open-scope-20261014/field-tool'),('after',B/'field-tool')]:
  args=list(map(str,[tool,'--input',d/'early.bc','--btf',IMAGE/'vmlinux','--table',d/(arm+'.source.scalar'),'--load-table',d/(arm+'.source.fields'),'--report',d/(arm+'.source.sites')]))
  p=subprocess.run(args,capture_output=True);(R/(str(x['id'])+'-'+arm+'-source-fields.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
 new={z for z in (d/'after.source.fields').read_bytes().splitlines() if named(z)};previous={z for z in (d/'before.source.fields').read_bytes().splitlines() if named(z)}
 assert previous<=old,(x['function'],previous-old)
 (d/'after.fields').write_bytes(header+b''.join(z+b'\n' for z in sorted(old|new)))
 row=dict(function=x['function'],id=x['id'],object_sha256=h,before_rows=len(old),after_rows=len(old|new),added=[z.decode() for z in sorted(new-old)])
 output.append(row);print(row,flush=True)
(R/'authority-pairs.json.gz').write_bytes(gzip.compress(json.dumps(output).encode()))
