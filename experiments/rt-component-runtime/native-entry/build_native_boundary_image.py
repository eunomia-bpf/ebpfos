#!/usr/bin/env python3
"""Scoped native L1 rebuild; no whole-image eBPF compilation or execution."""
from pathlib import Path
import argparse,subprocess,gzip,json,tarfile,shlex,hashlib,traceback
R=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser(description='Relink the retained native image with the component native-call context registration.')
p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
B=a.build.resolve();O=a.out.resolve();BASE=Path('/var/tmp/sc-native-inline-cr4-20261012/image');S=B/'source';B.mkdir(parents=True);O.mkdir();S.mkdir()
def run(n,args,**kw):
 p=subprocess.run(list(map(str,args)),capture_output=True,**kw);(O/(n+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));print(n,p.returncode,flush=True);p.check_returncode();return p.stdout
try:
 pin=run('kernel-pin',['git','-C',R/'kernel','rev-parse','HEAD']).decode().strip()
 archive=run('kernel-source',['git','-C',R/'kernel','archive',pin,'include','arch/x86/include','kernel/ebpfos','tools/bpf/resolve_btfids','tools/lib/bpf','tools/include','scripts'])
 subprocess.run(['tar','-xf','-','-C',str(S)],input=archive,check=True)
 # Preserve the committed kernel snapshot; overlay only this lane's files.
 name='kernel/ebpfos/native_set.c';original=run('retained-native-set-source',['git','-C',R/'kernel','show','948cc21f6:'+name]);(S/name).write_bytes((R/'kernel'/name).read_bytes());(O/'native_set.c.gz').write_bytes(gzip.compress((S/name).read_bytes()));(O/'kernel-patch.diff.gz').write_bytes(gzip.compress(run('kernel-diff',['git','-C',R/'kernel','diff','--',name])))
 args=shlex.split((BASE/'kernel/ebpfos/.native_set.o.cmd').read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'));args=[x.replace('/var/tmp/sc-native-inline-cr4-20261012/source',str(S)) for x in args if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,'))];args.insert(1,'-I'+str(R/'.build/rt-native-entry-20261014-01/image-final/native-list'));args[args.index('-o')+1]=str(B/'native_set.o');args[-1]=str(S/name);run('native-set-current-headers',args,cwd=BASE)
 # These existing instruction filters share tracing's hook. Scope each to
 # its IDs; its allowed contexts and memory proof remain unchanged.
 overlays=[name];replacements=['kernel/ebpfos/native_set.o='+str(B/'native_set.o')]
 for stem in ['percpu_stores','percpu_arithmetic']:
  item='kernel/ebpfos/'+stem+'.c';overlays.append(item);(S/item).write_bytes((R/'kernel'/item).read_bytes());(O/(stem+'.c.gz')).write_bytes(gzip.compress((S/item).read_bytes()))
  args=shlex.split((BASE/('kernel/ebpfos/.'+stem+'.o.cmd')).read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'));args=[x.replace('/var/tmp/sc-native-inline-cr4-20261012/source',str(S)) for x in args if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,'))];args[args.index('-o')+1]=str(B/(stem+'.o'));args[-1]=str(S/item);run(stem,args,cwd=BASE);replacements+=['kernel/ebpfos/'+stem+'.o='+str(B/(stem+'.o'))]
 (O/'kernel-patch.diff.gz').write_bytes(gzip.compress(run('kernel-diff-all',['git','-C',R/'kernel','diff','--',*overlays])))
 # Restore exact retained native inputs instead of rebuilding or guessing them.
 old=R/'results/rt-pending-entry-image-20261015-01';index=json.loads(gzip.decompress((old/'recovered-archive-index.json.gz').read_bytes()));recovered={}
 with tarfile.open(old/'recovered-native-inputs.tar.gz') as t:
  for row in index:
   p=B/row['member'];p.parent.mkdir(exist_ok=True);data=t.extractfile(row['member']).read();assert hashlib.sha256(data).hexdigest()==row['sha256'];p.write_bytes(data);recovered[row['original']]=str(p)
 members=run('retained-members',['llvm-ar-18','t',R/'.build/rt-native-entry-20261014-01/image-final/vmlinux.a']).decode().splitlines();members=[recovered.get(p,p) for p in members];assert all(Path(p).is_file() for p in members)
 run('restored-archive',['llvm-ar-18','cDPrST',B/'recovered.a',*members])
 # The native linker can reuse a supplied object. Its temporary native_set
 # compilation uses the original source and is replaced before Linux links.
 (S/name).write_bytes(original)
 helper=R/'.build/rt-native-entry-20261014-01/native_set/relink_registered_image.py'
 # Keep the existing replacement substrate's byte operation on this relink.
 source='kernel/ebpfos/locked_bits.c';(S/source).write_bytes((R/'kernel'/source).read_bytes());args=shlex.split((BASE/'kernel/ebpfos/.locked_bits.o.cmd').read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'));args=[x.replace('/var/tmp/sc-native-inline-cr4-20261012/source',str(S)) for x in args if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,'))];args[args.index('-o')+1]=str(B/'locked_bits.o');args[-1]=str(S/source);run('retained-byte-operation',args,cwd=BASE)
 (O/'relink_registered_image.py.gz').write_bytes(gzip.compress(helper.read_bytes()));(O/'image-context.json.gz').write_bytes(gzip.compress(json.dumps(dict(kernel_base=pin,overlays=overlays,recovered_members=len(index),canonical_assets_copied=False)).encode()))
 run('relink',['python3',helper,'--base',BASE,'--source',S,'--archive',B/'recovered.a','--native-set',R/'.build/rt-native-entry-20261014-01/image-final/native-list/linux/ebpfos_native_set.def',*sum([['--replacement',r] for r in replacements],[]),'--replacement','kernel/ebpfos/locked_bits.o='+str(B/'locked_bits.o'),'--output',B/'image-final','--raw',O/'link','--pahole',R/'.build/p-native-record-abi-20261014/toolchain/pahole-build/pahole'],cwd=R)
 image=B/'image-final/arch/x86/boot/bzImage';(O/'ready.json.gz').write_bytes(gzip.compress(json.dumps(dict(image=str(image),sha256=hashlib.sha256(image.read_bytes()).hexdigest())).encode()));(O/'build.rc').write_text('0\n');print('image ready',flush=True)
except BaseException:
 (O/'failure.log.gz').write_bytes(gzip.compress(traceback.format_exc().encode()));(O/'build.rc').write_text('1\n');raise
finally:(O/'build.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
