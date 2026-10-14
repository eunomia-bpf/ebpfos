from pathlib import Path
import shlex,subprocess,gzip,json
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';R=ROOT/'results/u-nullable-trusted-forwarders-20261014';BASE=Path('/var/tmp/sc-native-inline-cr4-20261012/image')
args=shlex.split((BASE/'kernel/bpf/.verifier.o.cmd').read_text().splitlines()[0].split(':=',1)[1].replace('$(pound)','#'))
args=[x for x in args if not x.startswith(('-Wp,-MMD,','-Wp,-MD,','-Wp,-MT,'))]
args=[x.replace('/var/tmp/sc-native-inline-cr4-20261012/source',str(ROOT/'kernel')) for x in args]
args=[('-I'+str(BASE/x[2:])) if x.startswith('-I') and not Path(x[2:]).is_absolute() else x for x in args]
args[args.index('-o')+1]=str(B/'verifier.o');args[-1]=str(ROOT/'kernel/kernel/bpf/verifier.c')
p=subprocess.run(args,cwd=BASE,capture_output=True);(R/'build-verifier-current-headers.gz').write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
# Use the committed generic relinker, preserving concurrent local edits.
script=subprocess.check_output(['git','show','HEAD:tools/componentizer/native_set/relink_registered_image.py']);(B/'relink.py').write_bytes(script);(R/'relink-script.py.gz').write_bytes(gzip.compress(script))
helper=B/'prepare_global_vars.cpp'
if not helper.exists():helper.symlink_to(ROOT/'tools/componentizer/native_set/prepare_global_vars.cpp')
subprocess.run(['python3',B/'relink.py','--base',BASE,'--source',ROOT/'kernel','--archive',ROOT/'.build/p-busybox-open-20261014/image/vmlinux.a','--native-set',ROOT/'.build/p-busybox-open-20261014/image/native-list/linux/ebpfos_native_set.def','--replacement','kernel-objects/verifier.o='+str(B/'verifier.o'),'--output',B/'image-fixed','--raw',R/'image-fixed','--pahole',ROOT/'.build/p-native-objects-20261013/pahole/build/pahole'],check=True)
