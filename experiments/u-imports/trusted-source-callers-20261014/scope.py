from pathlib import Path
import gzip,sys,importlib.util
ROOT=Path('/workspaces/repository');B=ROOT/'.build/u-trusted-source-callers-20261014';R=ROOT/'results/u-trusted-source-callers-20261014'
spec=importlib.util.spec_from_file_location('u_source_caller_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
files=[(ROOT/'.build/wk-busybox-open-scope-20261014/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
for control in ['task','null','scalar']:
 for arm in ['before','after']:
  name=control+'-'+arm;files.extend([(B/(name+'.o'),name+'.o'),(B/(name+'.fields'),name+'.fields')]);commands+=['echo BEGIN '+name,'/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1','echo END '+name+' $?']
result=m.guest('scope',ROOT/'.build/p-busybox-open-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for n,data in result.items():(R/('scope-'+n+'.gz')).write_bytes(gzip.compress(data))
print('scope receipts',len(result),flush=True)
