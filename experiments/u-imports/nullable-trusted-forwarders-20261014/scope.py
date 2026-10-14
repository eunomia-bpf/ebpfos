from pathlib import Path
import gzip,json,sys,importlib.util
ROOT=Path('/workspaces/repository');OLD=ROOT/'.build/u-native-trust-contracts-20261014';B=ROOT/'.build/u-nullable-trusted-forwarders-20261014';R=ROOT/'results/u-nullable-trusted-forwarders-20261014'
spec=importlib.util.spec_from_file_location('u_nullable_trust_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R/'fixed-scope';m.RAW.mkdir(exist_ok=True)
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv=list(argv);argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.load(gzip.open(R/'objects.json.gz','rt'))
for chunk,start in enumerate(range(0,len(rows),10)):
 files=[(ROOT/'.build/wk-busybox-open-scope-20261014/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for x in rows[start:start+10]:
  for arm in ['before','after']:
   path=(OLD if arm=='before' else B)/str(x['id']);label=str(x['id'])+'-'+arm
   files.extend([(path/'after.o',label+'.o'),(path/'after.fields',label+'.fields')]);commands+=['echo BEGIN '+label,'/bin/busybox timeout -s 9 90 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo END '+label+' $?']
 result=m.guest('scope-'+str(chunk),B/'image-fixed/arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in result.items():((R/'fixed-scope')/('scope-'+str(chunk)+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 print('scope chunk',chunk,'receipts',len(result),flush=True)
