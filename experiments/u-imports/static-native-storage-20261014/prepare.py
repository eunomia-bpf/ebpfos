"""Build each paired scoped object once and discard checked intermediates."""
from pathlib import Path
import concurrent.futures,gzip,hashlib,json,os,resource,subprocess,sys
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-static-native-storage-20261014';R=ROOT/'results/u-static-native-storage-20261014';IMAGE=ROOT/'.build/p-native-next-layer-bulk-20261014/image'
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'));from verdict_protocol import btf_strings
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
rows=json.loads((B/'rows.json').read_text());prefixes=json.loads((B/'prefixes.json').read_text());assert len(rows)==137
original=gzip.decompress((ROOT/'results/wk-busybox-open-scope-20261014T200028Z/field-authority.tsv.gz').read_bytes())
env={k:v for k,v in os.environ.items()if k not in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR')};env['EBPFOS_TYPE_BTF']=str(IMAGE/'vmlinux')
def run(label,argv):
 argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,env=env);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
def prepare(row):
 id=str(row['id']);d=B/id;d.mkdir(exist_ok=True);prefix=prefixes[id];blob=prefix['blob'];data=gzip.decompress((ROOT/'results/wk-cache/blobs'/blob[:2]/(blob+'.gz')).read_bytes());assert hashlib.sha256(data).hexdigest()==blob
 (d/'with-entry.bc').write_bytes(data);del data
 run(id+'-strip',[B/'strip',d/'with-entry.bc',d/'source.bc']);(d/'with-entry.bc').unlink();result=[]
 for arm,binary in (('before','driver-final'),('after','driver-final-corrected')):
  report=run(id+'-'+arm+'-driver',[B/binary,'--input',d/'source.bc','--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',d/(arm+'.bc')])
  run(id+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')]);(d/(arm+'.bc')).unlink()
  header=b'function\tbtf_id\toffset\tsize\n';names=btf_strings((d/(arm+'.o')).read_bytes());fields={l for l in original.splitlines()if l and l!=header.strip()and(l.split()[0]in names or b'__wk_btf_'+l.split()[0].hex().encode()in names)}
  # New debug types can contain field names equal to unrelated functions.
  # The original executable functions are unchanged: use the baseline's
  # same source authority table in both arms, not extra BTF string matches.
  table=header+b''.join(l+b'\n'for l in sorted(fields)) if arm=='before'else(d/'before.fields').read_bytes()
  (d/(arm+'.fields')).write_bytes(table)
  result.append(dict(id=row['id'],function=row['function'],group=('ownership19'if row['owner']=='U'else'storage118'),arm=arm,sha256=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest(),compiled=True,storage_inputs=report.splitlines()))
 (d/'source.bc').unlink();print(id,row['function'],result[-1]['storage_inputs'],flush=True);return result
records=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as pool:
 for result in pool.map(prepare,rows):records.extend(result)
assert len(records)==274
(B/'objects.json').write_text(json.dumps(records));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));print('prepared 274 paired objects',flush=True)
