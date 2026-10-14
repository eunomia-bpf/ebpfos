from pathlib import Path
import gzip,json,subprocess,os
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-trust-contracts-20261014';R=ROOT/'results/u-native-trust-contracts-20261014';IMAGE=ROOT/'.build/p-busybox-open-20261014/image'
env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux'),'EBPFOS_NATIVE_SET':str(IMAGE/'native-list/linux/ebpfos_native_set.def')}
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,env=env,capture_output=True);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode();print(label,(p.stdout+p.stderr).decode()[-1500:],flush=True)
run('fixture-cc',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/trusted_forward_entry.c','-o',B/'fixture.bc'])
run('fixture-import',['opt-18','-load-pass-plugin='+str(B/'before.so'),'-passes=ebpfos-native-set,verify',B/'fixture.bc','-o',B/'fixture-native.bc'])
for arm in ['before','after']:
 run('fixture-types-'+arm,['opt-18','-load-pass-plugin='+str(B/(arm+'.so')),'-passes=ebpfos-btf-object-types,verify',B/'fixture-native.bc','-o',B/('fixture-'+arm+'.bc')])
 run('fixture-object-'+arm,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('fixture-'+arm+'.bc'),'-o',B/('fixture-'+arm+'.o')])
 run('fixture-fields-'+arm,[ROOT/'.build/wk-busybox-open-scope-20261014/field-tool','--input',B/('fixture-'+arm+'.bc'),'--btf',IMAGE/'vmlinux','--table',B/('fixture-'+arm+'.scalar'),'--load-table',B/('fixture-'+arm+'.fields'),'--report',B/('fixture-'+arm+'.sites')])

for label,flag in [('null','-DTRUSTED_INVALID_ADDRESS=0'),('scalar','-DTRUSTED_INVALID_ADDRESS=7'),('untrusted','-DTRUSTED_UNTRUSTED_CALLER')]:
 run('control-cc-'+label,['clang-18','-target','bpf','-O1','-g',flag,'-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/trusted_forward_entry.c','-o',B/(label+'.bc')])
 run('control-import-'+label,['opt-18','-load-pass-plugin='+str(B/'before.so'),'-passes=ebpfos-native-set,verify',B/(label+'.bc'),'-o',B/(label+'-native.bc')])
 run('control-types-'+label,['opt-18','-load-pass-plugin='+str(B/'after.so'),'-passes=ebpfos-btf-object-types,verify',B/(label+'-native.bc'),'-o',B/(label+'-types.bc')])
 run('control-object-'+label,['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/(label+'-types.bc'),'-o',B/(label+'.o')])
