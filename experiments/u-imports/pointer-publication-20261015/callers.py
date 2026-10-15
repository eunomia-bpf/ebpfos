"""Nullable control and five invalid load-only callers of the original body."""
from pathlib import Path
import gzip,importlib.util,json,os,subprocess,sys
from prepare import ROOT,B,R,IMAGES,run
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
run('callers-build',['clang++-18','-O0',*flags,'-std=c++17',Path(__file__).with_suffix('.cpp'),'-o',B/'callers'],dict(os.environ))
(B/'valid.bc').write_bytes(gzip.decompress((R/'2718-after.bc.gz').read_bytes()))
modes=sys.argv[1:] or ['null','scalar','map','interior','wrong-record','untrusted']
for mode in modes:
 run('caller-'+mode+'-build',[B/'callers',B/'valid.bc',mode,B/(mode+'.bc')],dict(os.environ))
 run('caller-'+mode+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/(mode+'.bc'),'-o',B/(mode+'.o')],dict(os.environ))
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.BUILD=B/'guests';m.RAW=R
files=[(B/'binaries/loader','loader'),(B/'2718/after.fields','fields')]+[(B/(mode+'.o'),mode+'.o')for mode in modes]
commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']+['/loader /'+mode+'.o /output/'+mode+' /fields > /output/'+mode+'.load.log 2>&1'for mode in modes]
outputs=m.guest('callers-'+('-'.join(modes)),IMAGES['publication']/'arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('caller-'+name+'.gz')).write_bytes(gzip.compress(data))
for mode in modes:
 receipt=json.loads(outputs[mode+'.json']);print(mode,receipt['rc'],flush=True)
