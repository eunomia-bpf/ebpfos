"""Reject invalid source/representative callers; load only, never execute."""
from pathlib import Path
import gzip, importlib.util, json, subprocess
ROOT=Path('/workspaces/repository'); B=ROOT/'.build/u-current-ownership-20261014'; R=ROOT/'results/u-current-ownership-20261014'; P=ROOT/'.build/wk-busybox-open-scope-20261014T163005Z'
files=[(P/'loader','loader'),(B/'fixture-before.o','before.o'),(B/'fixture-before.fields','before.fields')]
commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/loader /before.o /output/before /before.fields > /output/before.load.log 2>&1']
for group,unit,caller,callee,index,fields in [
    ('original',B/'14508/after-driver.bc','__wk_load_test','has_pid_permissions',1,B/'14508/after.fields'),
    ('fixture',B/'fixture-after.bc','guarded_entry','guarded_owner',0,B/'fixture-after.fields')]:
    for bits in [0,7]:
        label=group+'-'+str(bits)
        for stage,args in [('rewrite',[ROOT/'.build/u-boundary-nullability-20261014/bad-calls',unit,caller,callee,str(index),str(bits),B/(label+'.bc')]),
                           ('object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/(label+'.bc'),'-o',B/(label+'.o')])]:
            args=list(map(str,args));p=subprocess.run(args,capture_output=True)
            (R/(label+'-'+stage+'.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=p.returncode)).encode()+b'\n'+p.stdout+p.stderr));p.check_returncode()
        files.extend([(B/(label+'.o'),label+'.o'),(fields,label+'.fields')])
        commands.append('/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
outputs=m.guest('controls',ROOT/'.build/p-trace-bindings-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('controls-'+name+'.gz')).write_bytes(gzip.compress(data))
print('load-only receipts',len(outputs))
