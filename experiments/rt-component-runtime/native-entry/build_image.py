#!/usr/bin/env python3
"""Rebuild only the generic tracing objects and relink retained Linux objects in place."""
from pathlib import Path
import argparse
import subprocess,shlex,json,gzip,hashlib
root=Path(__file__).resolve().parents[3]
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--pahole',type=Path,required=True);a=p.parse_args()
build=a.build.resolve();build.mkdir();raw=a.out.resolve();raw.mkdir();source=build/'source';source.mkdir()
base=Path('/var/tmp/sc-native-inline-cr4-20261012/image');archive=root/'.build/wk-typed-store-20261014T092314Z/image/vmlinux.a';native=root/'.build/wk-typed-store-20261014T092314Z/image/native-list/linux/ebpfos_native_set.def'
pin=subprocess.check_output(['git','-C',str(root/'kernel'),'rev-parse','HEAD'],text=True).strip()
data=subprocess.check_output(['git','-C',str(root/'kernel'),'archive',pin,'include','arch/x86/include','kernel/bpf','kernel/ebpfos','tools/bpf/resolve_btfids','tools/lib/bpf','tools/include','scripts'])
subprocess.run(['tar','-xf','-','-C',str(source)],input=data,check=True)
paths=['include/linux/bpf.h','include/linux/bpf_verifier.h','include/uapi/linux/bpf.h','tools/include/uapi/linux/bpf.h','kernel/bpf/syscall.c','kernel/bpf/trampoline.c','kernel/bpf/btf.c','kernel/bpf/verifier.c']
for name in paths:
 data=(root/'kernel'/name).read_bytes();(source/name).write_bytes(data);(raw/(name.replace('/','_')+'.gz')).write_bytes(gzip.compress(data))
(raw/'kernel-patch.diff.gz').write_bytes(gzip.compress(subprocess.check_output(['git','-C',str(root/'kernel'),'diff','--',*paths])))
(raw/'source-context.json.gz').write_bytes(gzip.compress(json.dumps(dict(kernel_base=pin,source=str(source),base=str(base),archive=str(archive),native_set=str(native),canonical_assets_copied=False),indent=2).encode()))
for name in ['syscall','trampoline','btf','verifier']:
 args=shlex.split((base/('kernel/bpf/.'+name+'.o.cmd')).read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'))
 args=[x for x in args if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,'))]
 args=[x.replace('/var/tmp/sc-native-inline-cr4-20261012/source',str(source)).replace(str(root/'kernel'),str(source)) for x in args]
 args=[('-I'+str(base/x[2:])) if x.startswith('-I') and not Path(x[2:]).is_absolute() else x for x in args]
 args[args.index('-o')+1]=str(build/(name+'.o'));args[-1]=str(source/('kernel/bpf/'+name+'.c'))
 p=subprocess.run(args,cwd=base,capture_output=True);(raw/(name+'-build.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));print(name,p.returncode,flush=True);p.check_returncode()
helper=build/'native_set';helper.mkdir()
# Reuse the exact previously executed thin-link recipe, not the shared live tool.
old=root/'results/rt-rseq-switch-image-20261014-01'
for name in ['relink_registered_image.py','prepare_global_vars.cpp']:
 data=gzip.decompress((old/(name+'.gz')).read_bytes());(helper/name).write_bytes(data);(raw/(name+'.gz')).write_bytes(gzip.compress(data))
args=['python3',str(helper/'relink_registered_image.py'),'--base',str(base),'--source',str(source),'--archive',str(archive),'--native-set',str(native),'--replacement','kernel/bpf/syscall.o='+str(build/'syscall.o'),'--replacement','kernel/bpf/trampoline.o='+str(build/'trampoline.o'),'--replacement','btf.o='+str(build/'btf.o'),'--replacement','verifier.o='+str(build/'verifier.o'),'--output',str(build/'image'),'--raw',str(raw/'image'),'--pahole',str(a.pahole.resolve())]
(raw/'relink-command.json.gz').write_bytes(gzip.compress(json.dumps(args).encode()));subprocess.run(args,cwd=root,check=True)
(raw/'image-readback.json.gz').write_bytes(gzip.compress(json.dumps(dict(image=str(build/'image'),sha256=hashlib.sha256((build/'image/arch/x86/boot/bzImage').read_bytes()).hexdigest()),indent=2).encode()))
(raw/'build_image.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
print('built; no KVM or whole-image eBPF batch',flush=True)
