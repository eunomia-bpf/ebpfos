from pathlib import Path
import gzip,json,subprocess,os,sys,importlib.util
ROOT=Path('/workspaces/repository');OLD=ROOT/'.build/u-native-trust-contracts-20261014';B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';R=ROOT/'results/u-nullable-trusted-forwarders-20261014';IMAGE=B/'image-fixed';S=Path(__file__).resolve().parent
identity=json.load(gzip.open(ROOT/'results/wk-busybox-open-scope-20261014/identity.json.gz','rt'));env={**os.environ,'EBPFOS_TYPE_BTF':str(IMAGE/'vmlinux')};env.pop('EBPFOS_NATIVE_SET',None)
def run(label,args):
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);(R/(label+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
run('dput-extract',['llvm-extract-18','--func=dput','--recursive',OLD/'13315/refine.bc','-o',B/'dput-source.bc'])
run('dput-driver',['clang-18','-target','bpf','-O1','-g','-fshort-wchar','-emit-llvm','-c',S/'null_dput_entry.c','-o',B/'dput-entry.bc'])
run('dput-link',['llvm-link-18',B/'dput-source.bc',B/'dput-entry.bc','-o',B/'dput-linked.bc'])
for arm in ['before','after']:
 current=B/'dput-linked.bc'
 for stage,plugins,passes in identity['lowering_stages'][5:]:
  target=B/('dput-'+arm+'-'+stage+'.bc');run('dput-'+arm+'-'+stage,['opt-18',*['-load-pass-plugin='+str((OLD/'after.so' if arm=='before' else B/'after.so') if p=='types' else OLD/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',target]);current=target
 run('dput-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',B/('dput-'+arm+'.o')])
 run('dput-'+arm+'-authority',[ROOT/'.build/wk-busybox-open-scope-20261014/field-tool','--input',current,'--btf',IMAGE/'vmlinux','--table',B/('dput-'+arm+'.scalar'),'--load-table',B/('dput-'+arm+'.fields'),'--report',B/('dput-'+arm+'.sites')])
spec=importlib.util.spec_from_file_location('u_nullable_probe_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
files=[(ROOT/'.build/wk-busybox-open-scope-20261014/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for arm in ['before','after']:
 label='dput-'+arm;files.extend([(B/(label+'.o'),label+'.o'),(B/(label+'.fields'),label+'.fields')]);commands+=['/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo '+label+'=$?']
result=m.guest('probes',IMAGE/'arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in result.items():(R/('probes-'+name+'.gz')).write_bytes(gzip.compress(data))
print('probe receipts',len(result),flush=True)
