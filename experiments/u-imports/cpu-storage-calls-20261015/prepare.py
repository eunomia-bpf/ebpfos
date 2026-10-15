"""Reuse the previous final seventeen units; compile each once per candidate."""
from pathlib import Path
import gzip,hashlib,json,os,subprocess,tarfile
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-cpu-storage-calls-20261015';R=ROOT/'results/u-cpu-storage-calls-20261015';OLD=ROOT/'results/u-native-forwarding-20261015'
env=dict(os.environ,EBPFOS_TYPE_BTF=str(ROOT/'.build/p-native-next-layer-bulk-20261014/image/vmlinux'),EBPFOS_NATIVE_SET=str(ROOT/'experiments/p-asm-files/native-next-layer-bulk-20261014.def'))
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p.stdout.decode()
if __name__=='__main__':
 header=Path('tools/componentizer/native_set/cpu_storage_calls.h');(B/'source'/header).write_bytes(header.read_bytes())
 run('lower-build',['clang++-18','-O0',*subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split(),'-std=c++17','-I'+str(B/'source'),'-Ikernel/tools/lib','-Ikernel/tools/include',ROOT/'experiments/u-imports/cpu-storage-calls-20261015/lower.cpp',ROOT/'.build/p-native-next-layer-bulk-20261014/image/tools/bpf/resolve_btfids/libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',B/'lower'])
 previous=json.load(gzip.open(OLD/'objects.json.gz','rt'));rows=[x for x in previous if x['arm']=='after'];assert len(rows)==17
 objects=[]
 with tarfile.open(OLD/'final-derived-artifacts.tar.gz') as archive:
  for row in rows:
   id=str(row['id']);d=B/id;d.mkdir(exist_ok=True)
   for suffix in ['o','fields']:
    data=archive.extractfile(id+'/after.'+suffix).read();(d/('before.'+suffix)).write_bytes(data)
   assert hashlib.sha256((d/'before.o').read_bytes()).hexdigest()==row['object_sha256']
   (d/'before.bc').write_bytes(gzip.decompress((OLD/(id+'-after.bc.gz')).read_bytes()))
   report=run(id+'-lower',[B/'lower',d/'before.bc',d/'after.bc'])
   run(id+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'after.bc','-o',d/'after.o'])
   (d/'after.fields').write_bytes((d/'before.fields').read_bytes())
   for arm in ['before','after']:
    objects.append(dict(row,arm=arm,object_sha256=hashlib.sha256((d/(arm+'.o')).read_bytes()).hexdigest(),lower=report.strip()))
    bc=d/(arm+'.bc');(R/(id+'-'+arm+'.bc.gz')).write_bytes(gzip.compress(bc.read_bytes()));bc.unlink()
   print(id,row['function'],report.strip(),flush=True)
 (B/'objects.json').write_text(json.dumps(objects));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(objects).encode()));(R/'membership.json.gz').write_bytes((OLD/'membership.json.gz').read_bytes())
