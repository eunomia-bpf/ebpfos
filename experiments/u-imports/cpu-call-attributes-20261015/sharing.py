from pathlib import Path
import gzip,json,re,subprocess,sys
sys.path.insert(0,str(Path(__file__).resolve().parent));from prepare import ROOT,B,R,PRE,run
flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
run('sharing-build',['clang++-18','-O0',*flags,'-std=c++17',Path(__file__).with_suffix('.cpp'),'-o',B/'sharing'])
(B/'sharing-source.bc').write_bytes(gzip.decompress((PRE/'12010-after-types.bc.gz').read_bytes()))
results=[]
for mode in ['same','different']:
 run(mode+'-source',[B/'sharing',B/'sharing-source.bc',mode,B/(mode+'-source.bc')])
 for arm in ['before','after']:
  label='sharing-'+mode+'-'+arm
  run(label+'-product',['opt-18','-load-pass-plugin='+str(B/(arm+'.so')),'-passes=ebpfos-component-subprograms,verify',B/(mode+'-source.bc'),'-o',B/(label+'-product.bc')])
  run(label+'-driver',[B/'driver','--input',B/(label+'-product.bc'),'--entry','mlock_drain_local','--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',B/(label+'.bc')])
  text=run(label+'-ir',['llvm-dis-18',B/(label+'-product.bc'),'-o','-']).stdout.decode()
  # Count the named global forwarders, not declarations or unrelated roots.
  helper_prefix='@__ebpfos_cpu_native_'
  functions=[x for x in text.splitlines()if x.startswith('define ')and helper_prefix in x];expected=2 if mode=='different'and arm=='after'else 1;assert len(functions)==expected,(mode,arm,functions)
  results.append(dict(control=mode,arm=arm,source_calls=2,compiled_forwarders=len(functions),executed=0))
  run(label+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/(label+'.bc'),'-o',B/(label+'.o')])
  for suffix in ['-product.bc','.bc']:
   p=B/(label+suffix);(R/(label+suffix+'.gz')).write_bytes(gzip.compress(p.read_bytes()));p.unlink()
(R/'sharing.json.gz').write_bytes(gzip.compress(json.dumps(results).encode()));print(results)
