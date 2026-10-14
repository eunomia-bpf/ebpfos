from pathlib import Path
import gzip,json,sys,importlib.util,shlex
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-native-trust-contracts-20261014';R=ROOT/'results/u-native-trust-contracts-20261014'
spec=importlib.util.spec_from_file_location('u_trust_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
# Use the same existing guest helper with WK's measured memory size. No image
# or canonical data is copied; only the guest command's RAM allocation differs.
original=m.GuestProcess
def process(argv,*args,**kwargs):
 argv=list(argv);argv[argv.index('-m')+1]='4096';return original(argv,*args,**kwargs)
m.GuestProcess=process
rows=json.load(gzip.open(R/'objects.json.gz','rt'));assert len(rows)==29 and all(all(y['compiled'] for y in x['arms'].values()) for x in rows)
for chunk,start in enumerate(range(0,len(rows),10)):
 files=[(ROOT/'.build/wk-busybox-open-scope-20261014/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for x in rows[start:start+10]:
  d=B/str(x['id'])
  for arm in ['before','after']:
   label=str(x['id'])+'-'+arm;files.extend([(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')]);commands+=['echo BEGIN '+label,'/bin/busybox timeout -s 9 90 /loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo END '+label+' $?']
 result=m.guest('scope-'+str(chunk),ROOT/'.build/p-busybox-open-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
 for n,data in result.items():(R/('scope-'+str(chunk)+'-'+n+'.gz')).write_bytes(gzip.compress(data))
 print('chunk',chunk,'files',len(result),flush=True)
