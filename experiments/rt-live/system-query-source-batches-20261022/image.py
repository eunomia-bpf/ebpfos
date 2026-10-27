#!/usr/bin/env python3
"""Register the existing checked user-copy operation in a fresh L1 link."""
import argparse,gzip,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--finish-only',action='store_true');p.add_argument('--resume-machine',action='store_true');a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True)
base=Path('/var/tmp/sc-native-inline-cr4-20261012/image');fw=Path('.build/rt-credential-framework-image-20261020-01').resolve();previous=Path('.build/rt-credential-batches-20261020-01/framework-image-final').resolve()
registry=w/'registered.def';old=Path('/var/tmp/rt-credential-write-source-batches-20261022-01/registered.def').read_text();full=(fw/'source/include/linux/ebpfos_native_set.def').read_text();addition=''.join(line+'\n'for line in full.splitlines()if line.startswith(('NATIVE_FUNCTION(_copy_to_user,','NATIVE_ARG(_copy_to_user,','NATIVE_POINTEE_TAG(_copy_to_user,')));assert 'NATIVE_FUNCTION(_copy_to_user,'not in old;registry.write_text(old+'\n'+addition)
argv=['python3', str(__import__('pathlib').Path('tools/compiler.py').resolve().parents[2] / 'compiler.py'), 'native-set', 'relink-registered-image', 'native-set', 'relink-registered-image','--base',base,'--source',fw/'source','--archive',fw/'image/vmlinux.a','--initcall-archive',fw/'image/initcall-order.a','--native-set',registry,'--pahole',Path('/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole'),'--replacement',str(base/'init/version-timestamp.o')+'='+str((fw/'image/init/version-timestamp.o').resolve()),'--output',w/'image','--raw',r/'image']
def run(label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);(r/(label+'-command.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr)).encode()));print(label,q.returncode,q.stdout[-1000:],q.stderr[-1800:],flush=True);q.check_returncode()
encoded=w/'image'
if a.resume_machine:
 encoded=w/'encoded-image';i=argv.index('--replacement');del argv[i:i+2];argv[argv.index('--output')+1]=encoded;argv[argv.index('--raw')+1]=r/'encoded-image'
 argv+=['--machine-object',w/'image/vmlinux.o','--storage-source',w/'image/storage-declarations/source.bc']
if not a.finish_only:run('encoded-image'if a.resume_machine else'image',argv)
run('complete-syscall-types',[Path('.build/rt-credential-batches-20261020-01/complete-table-types').resolve(),'/workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc',encoded/'vmlinux',w/'complete.btf',w/'complete-types.json'])
(r/'complete-types.json.gz').write_bytes(gzip.compress((w/'complete-types.json').read_bytes()))
run('final-image',['python3', str(__import__('pathlib').Path('tools/compiler.py').resolve().parents[2] / 'compiler.py'), 'native-set', 'relink-registered-image', 'native-set', 'relink-registered-image','--base',base,'--source',fw/'source','--archive',w/'image/vmlinux.a','--native-set',registry,'--machine-object',w/'image/vmlinux.o','--btf-source',w/'complete.btf','--output',w/'final-image','--raw',r/'final-image'])
