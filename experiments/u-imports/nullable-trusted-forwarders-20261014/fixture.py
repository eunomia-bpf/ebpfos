from pathlib import Path
import gzip,json,subprocess,os
ROOT=Path('/workspaces/repository');OLD=ROOT/'.build/u-native-trust-contracts-20261014';B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';R=ROOT/'results/u-nullable-trusted-forwarders-20261014';IMAGE=ROOT/'.build/p-busybox-open-20261014/image'
env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux'),'EBPFOS_NATIVE_SET':str(IMAGE/'native-list/linux/ebpfos_native_set.def')}
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
for label,flags in [('fixture',[]),('scalar',['-DNULLABLE_BAD_SCALAR'])]:
 run(label+'-cc',['clang-18','-target','bpf','-O1','-g',*flags,'-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/nullable_forward_entry.c','-o',B/(label+'.bc')])
 run(label+'-import',['opt-18','-load-pass-plugin='+str(OLD/'after.so'),'-passes=ebpfos-native-set,verify',B/(label+'.bc'),'-o',B/(label+'-native.bc')])
 for arm in ['before','after']:
  plugin=OLD/'after.so' if arm=='before' else B/'after.so';current=B/(label+'-'+arm+'.bc')
  run(label+'-'+arm+'-types',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-btf-object-types,verify',B/(label+'-native.bc'),'-o',current])
  run(label+'-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',B/(label+'-'+arm+'.o')])
  run(label+'-'+arm+'-fields',[ROOT/'.build/wk-busybox-open-scope-20261014/field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',B/(label+'-'+arm+'.scalar'),'--load-table',B/(label+'-'+arm+'.fields'),'--report',B/(label+'-'+arm+'.sites')])
