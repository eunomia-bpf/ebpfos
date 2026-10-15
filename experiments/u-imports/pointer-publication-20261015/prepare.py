"""Two storage failures plus all seventeen ownership regression controls."""
from pathlib import Path
import gzip,hashlib,json,os,subprocess,tarfile
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-pointer-publication-20261015';R=ROOT/'results/u-pointer-publication-20261015'
OLD=ROOT/'results/u-cpu-call-attributes-20261015';CPU=ROOT/'results/u-cpu-pointer-compare-20261015'
IMAGES={'ownership':ROOT/'.build/p-native-next-layer-bulk-20261014/image','publication':ROOT/'.build/p-native-binding-bulk-20261014/erased-pointers/image'}
DEFS={'ownership':ROOT/'experiments/p-asm-files/native-next-layer-bulk-20261014.def','publication':ROOT/'experiments/p-asm-files/native-erased-pointers-20261015.def'}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(label,args,env):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env,timeout=120)
 (R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();return p
if __name__=='__main__':
 previous=[r for r in json.load(gzip.open(OLD/'objects.json.gz','rt'))if r['arm']=='after'];assert len(previous)==17
 work=[dict(r,group='ownership')for r in previous]+[dict(id=i,function=n,group='publication')for i,n in [(2718,'try_release_thread_stack_to_cache'),(2739,'dup_task_struct')]]
 rows=[]
 with tarfile.open(OLD/'final-derived-artifacts.tar.gz')as a,tarfile.open(CPU/'final-derived.tar.gz')as c:
  for row in work:
   id=str(row['id']);image=IMAGES[row['group']];d=B/id;d.mkdir(exist_ok=True)
   if row['group']=='ownership':
    source=gzip.decompress((OLD/(id+'-after-product.bc.gz')).read_bytes());table=a.extractfile(id+'/after.fields').read()
   else:
    source=(B/(id+'-refine.bc')).read_bytes();table=c.extractfile(id+'/after/fields.tsv').read()
   (d/'source.bc').write_bytes(source)
   env=dict(os.environ,EBPFOS_TYPE_BTF=str(image/'vmlinux'),EBPFOS_NATIVE_SET=str(DEFS[row['group']]))
   for arm in ['before','after']:
    plugin=B/('types-'+arm+'.so');args=['opt-18','-load-pass-plugin='+str(plugin)]
    if row['group']=='publication':
     args += ['-load-pass-plugin='+str(B/'binaries'/(n+'.so'))for n in ['abi','arg-packets','subprograms','fences','wide-integers']]
     passes='ebpfos-bpf-fences,ebpfos-wide-integers,ebpfos-btf-object-types,ebpfos-abi-debug,ebpfos-scalar-arg-packets,ebpfos-component-subprograms,verify'
    else:passes='ebpfos-btf-object-types,verify'
    run(id+'-'+arm+'-types',[*args,'-passes='+passes,d/'source.bc','-o',d/(arm+'-product.bc')],env)
    run(id+'-'+arm+'-driver',[B/('driver-'+arm),'--input',d/(arm+'-product.bc'),'--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',d/(arm+'.bc')],env)
    run(id+'-'+arm+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')],env)
    (d/(arm+'.fields')).write_bytes(table)
    if row['group']=='publication':
     run(id+'-'+arm+'-fields',[B/'binaries/field-tool','--input',d/(arm+'-product.bc'),'--btf',image/'vmlinux','--table',d/(arm+'-scalar.tsv'),'--load-table',d/(arm+'-fields.tsv'),'--report',d/(arm+'-sites.tsv')],env)
     assert(d/(arm+'-fields.tsv')).read_bytes()==table
    rows.append(dict(id=row['id'],function=row['function'],group=row['group'],arm=arm,object_sha256=digest(d/(arm+'.o')),authority_sha256=digest(d/(arm+'.fields')),prior_object_equal=int(row['group']=='ownership'and digest(d/(arm+'.o'))==row['object_sha256'])))
    for suffix in ['.bc','-product.bc']:
     p=d/(arm+suffix);(R/(id+'-'+arm+suffix+'.gz')).write_bytes(gzip.compress(p.read_bytes()));p.unlink()
   (R/(id+'-source.bc.gz')).write_bytes(gzip.compress(source));(d/'source.bc').unlink();print(id,row['function'],'complete',flush=True)
 (B/'objects.json').write_text(json.dumps(rows));(R/'objects.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
