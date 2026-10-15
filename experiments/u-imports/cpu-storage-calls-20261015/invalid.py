from pathlib import Path
import sys,gzip,json,subprocess,importlib.util,tarfile
sys.path.insert(0,str(Path(__file__).resolve().parent));from prepare import ROOT,B,R,run
if(R/'invalid-outputs.tar.gz').exists():
 with tarfile.open(R/'adapter-invalid.tar.gz','w:gz')as archive:
  for p in sorted(R.glob('invalid-*.gz')):archive.add(p,arcname=p.name);p.unlink()
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
run('invalid-build',['clang++-18','-O0',*flags,'-std=c++17',Path(__file__).with_suffix('.cpp'),'-o',B/'invalid'])
(B/'valid.bc').write_bytes(gzip.decompress((R/'12010-driver.bc.gz').read_bytes()))
modes=['null','scalar','map','interior','wrong-record']
for mode in modes:
 run('invalid-'+mode+'-build',[B/'invalid',B/'valid.bc',mode,B/(mode+'.bc')]);run('invalid-'+mode+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/(mode+'.bc'),'-o',B/(mode+'.o')])
spec=importlib.util.spec_from_file_location('guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);m.BUILD=B/'guests';m.RAW=R
files=[(B/'loader','loader'),(B/'12010/after.fields','fields')]+[(B/(x+'.o'),x+'.o')for x in modes]
commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']+['/loader /'+x+'.o /output/'+x+' /fields > /output/'+x+'.load.log 2>&1'for x in modes]
outputs=m.guest('invalid',ROOT/'.build/p-native-next-layer-bulk-20261014/image/arch/x86/boot/bzImage','\n'.join(commands),files)
for name,data in outputs.items():(R/('invalid-'+name+'.gz')).write_bytes(gzip.compress(data))
for mode in modes:
 r=json.loads(outputs[mode+'.json']);assert r['rc']!=0,(mode,r);print(mode,r['rc'])
