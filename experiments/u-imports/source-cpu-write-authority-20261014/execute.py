from pathlib import Path
import gzip,json,subprocess,importlib.util,sys,os
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-open-obligations-20261014';R=ROOT/'results/u-open-obligations-20261014';S=Path(__file__).resolve().parent
IMAGE=ROOT/'.build/u-nullable-trusted-forwarders-20261014/image-fixed';P=ROOT/'.build/u-native-trust-contracts-20261014'
env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux')}
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
run('words-source',['clang-18','-O1','-g','-emit-llvm','-c',S/'store_words.c','-o',B/'words-source.bc'])
run('words-lower',['opt-18','-load-pass-plugin='+str(P/'assembly.so'),'-passes=p-x86-lower,verify',B/'words-source.bc','-o',B/'words-lower.bc'])
run('words-types',['opt-18','-load-pass-plugin='+str(B/'types.so'),'-passes=ebpfos-btf-object-types,verify',B/'words-lower.bc','-o',B/'words-types.bc'])
run('words-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'words-types.bc','-o',B/'words.o'])
run('words-fields',[B/'field-tool','--input',B/'words-source.bc','--btf',IMAGE/'vmlinux','--table',B/'words.scalar','--load-table',B/'words.fields','--report',B/'words.sites'])
run('words-native-object',['clang-18','-O1','-DNATIVE','-c',S/'store_words.c','-o',B/'words-native.o'])
run('words-native-build',['clang++-18','-O2','-static','-DNATIVE',S/'execute.cpp',B/'words-native.o','-o',B/'words-native'])
inc=['-I'+str(ROOT/'kernel/tools/lib'),'-I'+str(ROOT/'kernel/tools/include/uapi')]
for name in ['field_authority','field_authority_load']:run('words-'+name,['clang-18','-O2',*inc,'-c',ROOT/'tools/componentizer/idioms'/(name+'.c'),'-o',B/(name+'.o')])
run('words-bpf-build',['clang++-18','-O2','-static',*inc,S/'execute.cpp',B/'field_authority.o',B/'field_authority_load.o','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'words-bpf'])
spec=importlib.util.spec_from_file_location('u_source_words_execute',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
for arm in ['native','bpf']:
 files=[(B/('words-'+arm),'execute')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 if arm=='bpf':files.extend([(B/'words.o','words.o'),(B/'words.fields','words.fields')]);image=IMAGE/'arch/x86/boot/bzImage';invocation='/execute /words.o /words.fields'
 else:image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage');invocation='/execute'
 commands += [invocation+' > /output/words.csv 2> /output/words.stderr','echo WORDS_RC=$?']
 result=m.guest('words-'+arm,image,'\n'.join(commands),files)
 for name,data in result.items():(R/('words-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 print(arm,'receipts',len(result),flush=True)
